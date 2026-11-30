# ZenCanvas.AI v0.8 — Evidence Identifiability & Counterfactual Information Acquisition
Experimental offline research; no production or clinical use. v0.6 browser remains separate. Prior source, protocols and results retained. No paid API. No external execution tools.

| ID | Candidate | Remaining limitation |
|---|---|---|
| ZC-61 | Pinned external GLUE RTE labelled pairs | One corpus, model training overlap unknown |
| ZC-62 | Restricted clause parser with explicit unparsed-clause reporting | Arbitrary natural-language decomposition remains unimplemented |
| ZC-63 | Unstructured lexical containment, numeric and negation veto vs NLI | No robust entity binding or contextual temporal extraction |
| ZC-64 | Finite worlds with identical observations and different truth | Synthetic only |
| ZC-65 | Exact observational equivalence classes and ambiguity detection | Assumes known finite world support |
| ZC-66 | Horizon-two adaptive expected utility planning | Not scalable, deterministic observation model |
| ZC-67 | Positive, zero and negative net acquisition value | Cost and loss assumptions stipulated |
| ZC-68 | No-acquisition, forced, best fixed subset, greedy and exact adaptive comparators | No independent real-world planning validation |
| ZC-69 | Calibration thresholds and heldout Wilson intervals and risk-coverage curve | Descriptive intervals, no distribution-free guarantee |
| ZC-70 | AES-GCM encrypted evidence/grants/receipt state in SQLite | External key, whole state, no browser coupling |
| ZC-71 | Recomputed certificate, separate restricted-grammar checker and atomic single-use receipt | Shared semantic assumptions; not independently certified or truth verification |
| ZC-72 | Frozen protocol, historical replay, external and local regression jobs | Manual Safari, actual migration, independent security review open |

Reproduce:
```sh
python -m pip install -r requirements-semantic.txt -r requirements-v8.txt
python nli_v7.py --setup --model-dir .zen-nli
python external_v8.py --setup --model-dir .zen-nli --dataset-dir .zen-rte
python external_v8.py --model-dir .zen-nli --dataset-dir .zen-rte
python planning_v8.py
python v8_python_test.py
```
External dataset source: https://huggingface.co/datasets/nyu-mll/glue (RTE). See benchmarks/IDENTIFIABILITY-PROTOCOL.md for fixed acceptance gates. No raw external text in output. Planning uses a uniform finite prior and exact expected utility; logical identification is separate from Bayesian decisions. Negative net value refers to cost exceeding benefit, not negative intrinsic value of optional free information. No superiority presumed.

Encrypted store accepts a 32-byte random external key; operator must securely retain it. AES-GCM authenticates generation and all evidence/grant/receipt content; whole-database rollback, key theft, local code, memory leakage, and browser integration remain outside scope. No external action. Do not commit private evidence or keys. See audit chain for ZC-01–60 residual limitations. All release gates remain in force. No outbound project licence selected.

See docs/RESULTS-v0.8.md for executed gates and preserved negative findings.
