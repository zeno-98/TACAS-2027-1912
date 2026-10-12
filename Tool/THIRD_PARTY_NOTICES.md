# Third-party notices

Third-party components retain their upstream licenses and attribution. Such attribution is not authorship information for this paper.

| Component | Version/source | Role |
| --- | --- | --- |
| Circom | 2.1.6, 2.1.8, 2.2.0, 2.2.2, 2.2.3; https://github.com/iden3/circom | Compiler binaries; upstream AGPL license in `dependencies/Circom_LICENSE` |
| Adapted AST builder | Circom 2.1.8 parser infrastructure | AST extraction; source in `dependencies/AstBuilder_source/` |
| Picus benchmarks | d68b74b8cf752a4bb42f33d3950509a851754980; https://github.com/chyanju/picus-benchmarks | Benchmark inputs; repository license in `../Section_5_2/Benchmarks/LICENSE` and file-level notices |
| Circomlib | Revisions embedded in benchmark sources | Circuit templates; original file-level notices retained |
| CVC5 | 1.2.0; https://github.com/cvc5/cvc5 | Finite-field and direct-SMT verification; not redistributed here |
| Z3 | 4.15.3.0; https://github.com/Z3Prover/z3 | Baseline and assembly verification; installed separately |
| Tree-sitter | tree_sitter 0.20.4, tree_sitter_languages 1.10.2 | C++ parser; installed separately |

For rebuilding compiler binaries, use the matching upstream release tags, not the current development branch. Included parser modifications and verification materials are provided for inspection and reproduction.
