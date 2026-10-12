# Assembly Function Verification

This directory contains the preprocessing materials for Section 5 and the error analysis in Appendix B.

Z3 is used to verify instruction-level behavior and function cases involving control flow and bit-vector operations.
CryptoLine is used for the algebraic verification of Montgomery multiplication, squaring, and conversion routines.

## Contents

- **`fr.asm`**: the assembly function library for the default prime in Circom 2.2.3.
- **`Z3/`**: instruction and function verification models.

  - **`asmCommands/`**: instruction semantics and shared utilities.
  - **`basicSlides/`**: models of reusable instruction sequences.
  - **`frFunctions/`**: function verification drivers and their branch cases.
  - **`Buggy/`**: models of assembly implementation errors.

    - **`Fr_rawSwap.py`**: the incorrect-register example discussed in Appendix B.
    - **`Fr_toInt_old.py`**: the historical script associated with the legacy `Fr_toInt` error reported in [Circom issue #121](https://github.com/iden3/circom/issues/121) for Circom 2.1.0. The current model is in `frFunctions/Fr_toInt/`.

- **`Cryptoline/`**: verification models for Montgomery arithmetic routines.

  - **`Fr_rawMMul.cl`**: multiplication of two 256-bit operands.
  - **`Fr_rawMMul1.cl`**: multiplication of a 256-bit operand and a 64-bit operand.
  - **`Fr_rawMSquare.cl`**: Montgomery squaring.
  - **`Fr_rawFromMontgomery.cl`**: conversion from Montgomery representation.

  Both multiplication models compute `a * b * R^{-1} mod p`, where `R = 2^256`.
  The `Fr_rawToMontgomery` wrapper calls `Fr_rawMMul` with `R2 = R^2 mod p`, yielding `a * R mod p`.

- **`Results.xlsx`**: recorded verification results.

  - **`fr.asm` sheet**: results for the 50 assembly functions.
  - **`buggy` sheet**: the `Fr_rawSwap` and historical `Fr_toInt_oldVersion` results.

## Requirements

- **Z3**: use the Python environment described in [Tool/README.md](../Tool/README.md).
- **CryptoLine**: use the [CHES 2022 source release](https://github.com/fmlab-iis/cryptoline/releases/tag/vches2022), tagged `vches2022` and named `cryptoline-ches2022-artifact`. CryptoLine is used for preprocessing only and is not required to run CirTV.

## Install CryptoLine

Download and extract the source archive from the release page, then enter the extracted directory. Install the OCaml prerequisites listed in its `README.md`, including OCaml, Dune, OCamlfind, Lwt, Lwt_ppx, and Zarith.

Build and install CryptoLine:

```bash
dune build
sudo dune install
cv -help
```

Install Singular following the release's instructions, or use an existing installation. Ensure that `Singular` and `cvc5` are on PATH. The commands below explicitly select CVC5 as the bit-vector backend; Singular is the default algebraic backend.

## Run the Verification Models

From this directory:

- **Z3 models**: run a function driver from its own directory, for example:

  ```bash
  cd Z3/frFunctions/Fr_add
  python Fr_add.py
  ```

  To check the Appendix B example, run from `Verify_Assembly_Functions/`:

  ```bash
  python Z3/Buggy/Fr_rawSwap.py
  ```

  To run the historical `Fr_toInt` script:

  ```bash
  python Z3/Buggy/Fr_toInt_old.py
  ```

- **CryptoLine models**: run a model with `cv`, for example:

  ```bash
  cv -v -jobs 1 -isafety -slicing \
    -qfbv_solver cvc5 -qfbv_args '--lang smt2' Cryptoline/Fr_rawMMul.cl
  ```

The model preconditions encode the required field ranges and representations. The recorded results are provided in `Results.xlsx`.
