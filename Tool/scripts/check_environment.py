"""Check the parser and the native finite-field solver configuration."""
import platform
from pathlib import Path
import cvc5
from cvc5 import Kind
from tree_sitter_languages import get_parser


def main():
    root = Path(__file__).resolve().parents[1]
    print('Platform:', platform.system(), platform.machine())
    solver = cvc5.Solver()
    solver.setLogic('QF_FF')
    field = solver.mkFiniteFieldSort('17')
    x = solver.mkConst(field, 'x')
    one = solver.mkFiniteFieldElem('1', field)
    solver.assertFormula(solver.mkTerm(Kind.EQUAL, x, one))
    if not solver.checkSat().isSat():
        raise RuntimeError('Finite-field query did not succeed')
    parser = get_parser('cpp')
    if parser.parse(b'int main() { return 0; }').root_node.has_error:
        raise RuntimeError('C++ parser check failed')
    for name in ['AstBuilder','circom2.1.6','circom2.1.8','circom2.2.0','circom2.2.2','circom2.2.3']:
        if not (root/'CirTV/dependence'/name).is_file():
            raise RuntimeError('Missing executable: '+name)
    print('CVC5:',solver.getVersion())
    print('Finite-field solver and C++ parser: OK')


if __name__ == '__main__':
    main()
