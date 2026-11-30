# ZenCanvas.AI v0.7 — Evidence Sufficiency & Missing-Information Intelligence

Experimental research candidate. v0.6 browser interface retained at /v6.html via python3 serve_local.py --port 8000. No new browser editor. No production or confidential clinical use. v0.7 modules operate offline on explicit synthetic or operator-selected records. No external action tools. Prior release gates unchanged.

| ID | Candidate | Remaining limitation |
|---|---|---|
| ZC-49 | Explicit human-authored atomic requirements (entity, metric, period, value, unit, polarity) | No reliable automatic claim decomposition |
| ZC-50 | Missing / contradicted / conflict / supported per requirement | Restricted grammar, no arbitrary-text completeness |
| ZC-51 | Pinned cross-encoder NLI ONNX CPU model, calibrated comparator | No general entailment guarantee |
| ZC-52 | Exact context and decimal value checks with polarity | No unit conversion, date arithmetic, multi-hop reasoning |
| ZC-53 | 40 calibration / 80 heldout cases, disjoint entities and documents | Synthetic, templated grammar, no independently labelled external corpus |
| ZC-54 | Frozen NLI threshold grid; risk and coverage; separate exploratory v0.6 breakpoint analysis | Small sample, no confidence guarantee |
| ZC-55 | Budgeted catalogue-guided simulated acquisition vs first-in-pool | No real external evidence acquisition or source authentication |
| ZC-56 | Structured certificate binds requirements, exact spans, corpus digest and generation | Not proof of truth, limited grammar |
| ZC-57 | SQLite certificate revalidation and one-shot receipt in same transaction as evidence version | Separate plaintext sandbox, not atomically coupled to encrypted browser database |
| ZC-58 | Scoped current certificate retrieval, inherited encrypted-file reader | No live encrypted browser bridge; sandbox itself plaintext |
| ZC-59 | Versioned certificate/scope API for local sandbox | No live ZenOS/Zenesis integration or client conformance |
| ZC-60 | Prespecified acceptance gates, historical replay, concurrent replace/consume tests | External independent audit, Safari and actual workspace migration outstanding |

## Reproduce
Install requirements-semantic.txt in an isolated Python environment. Setup downloads the Apache-2.0 cross-encoder/nli-MiniLM2-L6-H768 pinned at 9aa22b250d25a10ac39ab4a6b2bc28213507cb0c. Inference uses ONNX Runtime CPU and no paid API. Model manifest hashes are local integrity checks, not independent supply-chain authentication.
```sh
python nli_v7.py --setup --model-dir .zen-nli
python benchmark_sufficiency.py --model-dir .zen-nli --output sufficiency-results.json
python v7_python_test.py
```
See benchmarks/SUFFICIENCY-PROTOCOL.md for frozen acceptance criteria. CI executes historical v0.5/v0.6 protocols unchanged and exploratory threshold analysis separately. Natural-only ablation strips structured records, demonstrating the grammar dependence. The result is a synthetic diagnostic, not a claim of scientific novelty or clinical safety.

## Threat model
Certificate sandbox stores selected evidence in private plaintext SQLite; operator controls issuance and replacement, agent is not allowed to issue or modify evidence. Retrieval scope and receipt consumption recheck generation/corpus inside a transaction. No general external execution, no filesystem sandbox, no resistance to arbitrary local code or database rollback. Full browser encryption and live MCP coupling remain open. Do not commit keys, private inputs, or databases. No outbound project licence selected.

See docs/AUDIT-v0.6.md and docs/AUDIT-v0.6-followup.md for ZC-01–48 reconciliation and historical limitations. All prior manual gates remain unmet; do not merge.
