"""Isolated SMT queries: a native solver failure cannot kill the proof scheduler."""

import multiprocessing
import time

import cvc5


def isolated_query(term_manager, premises, goal, budget_s=2, background=()):

    context = multiprocessing.get_context("fork")
    receive, send = context.Pipe(duplex=False)

    def worker():
        receive.close()
        try:
            solver = cvc5.Solver(term_manager)
            solver.setLogic("ALL")
            solver.setOption("mbqi", "true")
            if budget_s is not None:
                solver.setOption("tlimit-per", str(max(1, int(budget_s * 900))))
            for formula in background:
                solver.assertFormula(formula)
            for formula in premises:
                solver.assertFormula(formula)
            solver.assertFormula(term_manager.mkTerm(cvc5.Kind.NOT, goal))
            result = solver.checkSat()
            if result.isUnsat():
                message = {"status": "UNSAT"}
            elif result.isSat():
                message = {"status": "SAT"}
            else:
                explanation = result.getUnknownExplanation()
                message = {
                    "status": "TIMEOUT"
                    if explanation == cvc5.UnknownExplanation.TIMEOUT
                    else "UNKNOWN",
                    "reason": str(explanation),
                }
            send.send(message)
        except Exception as error:
            send.send({"status": "ERROR", "error": repr(error)})
        finally:
            send.close()

    start = time.monotonic()
    process = context.Process(target=worker)
    process.start()
    send.close()
    process.join(budget_s)
    if process.is_alive():
        process.kill()
        process.join()
        message = {"status": "TIMEOUT", "reason": "External per-query wall limit"}
    elif process.exitcode != 0:
        message = {"status": "SOLVER_PROCESS_ERROR", "returncode": process.exitcode}
    else:
        try:
            message = (
                receive.recv()
                if receive.poll()
                else {"status": "ERROR", "error": "No solver response"}
            )
        except EOFError:
            message = {"status": "ERROR", "error": "Empty solver response"}
    receive.close()
    message["seconds"] = time.monotonic() - start
    return message


