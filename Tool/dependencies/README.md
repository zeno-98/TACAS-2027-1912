# Third-party dependencies

`AstBuilder_source/` contains the adapted Circom parser source used to produce the bundled AST builder. Build it with Rust/Cargo from its directory using `cargo build --release -p circom`; the resulting `target/release/circom` is the AST extraction executable and may be copied to `../CirTV/dependence/AstBuilder`.

The Circom compiler versions bundled in `../CirTV/dependence/` come from the corresponding upstream releases at https://github.com/iden3/circom. Their source code and build instructions are available from the release tags. `Circom_LICENSE` records the upstream license. The adapted parser is distributed under the same upstream terms.

The implementation corresponds to the recorded experiments. `checksums.csv` lists the bundled executable checksums.
