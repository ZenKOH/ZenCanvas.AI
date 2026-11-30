# ZenCanvas.AI v0.9 — Robust Evidential Reasoning & Model-Uncertainty Assurance
Experimental offline research. All previous release gates remain. No clinical or production use; no external action tools, no paid API.
| ID | Candidate | Residual limitation |
|---|---|---|
| ZC-73 | Published RTE replay and SNLI validation subset | Only two corpora; model training overlap possible |
| ZC-74 | Inherited restricted parser and unparsed clause reporting | Independent completeness labels and unrestricted decomposition not implemented |
| ZC-75 | Numeric/negation veto and restricted contextual verifier | No general entity/temporal grounding |
| ZC-76 | MiniLM versus pinned DeBERTa-v3-small ONNX | Larger candidate not presumed better |
| ZC-77 | Within-corpus and cross-corpus threshold transfer | Limited shifts; no guaranteed calibration |
| ZC-78 | Wilson upper bound calibration and heldout risk/coverage intervals | Descriptive, not selection-adjusted or independent training guarantee |
| ZC-79 | Joint-distribution uncertainty mixture, exact finite inference | Known finite models, not estimated from real data |
| ZC-80 | Exhaustive fixed-order adaptive stopping and exact adaptive planner | Three actions, oracle comparator not deployable |
| ZC-81 | Dependent, inverted, degraded, unseen and prior-shift models | Synthetic distributions |
| ZC-82 | Utility-dependent stopping and abstention | Not logical sufficiency, stipulated costs and losses |
| ZC-83 | Reproduced v8 rollback and substitution, external exact checkpoint check | External custody; no atomic cross-file commit, checkpoint bootstrap trust |
| ZC-84 | Frozen gates and historical replay | Manual Safari, real export migration, independent review open |

```sh
python -m pip install -r requirements-semantic.txt -r requirements-v8.txt
python nli_v7.py --setup --model-dir .zen-nli
python external_v9.py --setup --root .zen-v9 --minilm .zen-nli
python external_v9.py --root .zen-v9 --minilm .zen-nli
python planning_v9.py
python v9_python_test.py
```
See benchmarks/ROBUST-PROTOCOL.md. No raw external text in outputs. DeBERTa Apache-2.0, full CPU ONNX; model cards name SNLI training, so validation is external to ZenCanvas but not guaranteed independent of training. The planner knows the joint distribution it assumes; mixture is Bayesian average, not minimax. True model oracle is only a reference. 
Anchored receipt checks exact externally retained ciphertext digest/generation inside the database transaction. It does NOT change v8 encryption or prohibit unanchored v8 API usage; an operator must enforce the new interface. Identity is external metadata, not authenticated inside v8 ciphertext. The trusted operator must not regenerate anchors after suspected tampering; successful consume returns a new anchor for independent retention. Crash before anchor update denies future operation, not automatically recoverable. Rollback of both files, key theft and arbitrary local code remain outside scope. No automatic migration/browser integration. Prior audit chain reconciles ZC-01–72; unresolved requirements not waived. No outbound licence selected.
