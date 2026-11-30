# ZenCanvas.AI v1.0-RC — Minimum Sufficient Evidential Assurance & Adversarial Generalisation

Research release candidate only. Not a production release. Prior datasets, audit records and frozen protocols remain intact. No external actions or paid AI API.

| ID | Candidate | Residual limitation |
|---|---|---|
| ZC-85 | ANLI and SufficientFacts FEVER/VitaminC external evaluation | Supplied evidence only; ANLI noncommercial research licence |
| ZC-86 | Human-labelled evidence-removal diagnostic | Not independently labelled atomic claim decomposition completeness |
| ZC-87 | Numeric token veto ablation | Not entity binding, date semantics or robust contextual grounding |
| ZC-88 | Frozen SNLI-to-new-domain transfer | No learned distribution-shift detector or valid conditional calibration guarantee |
| ZC-89 | Two model agreement/disagreement and joint false acceptance | Shared training/architecture dependencies, no independent errors assumed |
| ZC-90 | Exhaustive horizon-two pure minimax and randomized primal/dual LP over convex hull | Finite specified ambiguity set; no guarantees outside it |
| ZC-91 | Historical model misspecification replay | No real observation-model estimation |
| ZC-92 | Root abstention regret and utility-optimal policy trees | Not logical sufficiency or a general stopping certificate |
| ZC-93 | AND/OR, single-model, numeric-veto, static and no-acquisition baselines | No code deletion until evidence supports it; preserve history |
| ZC-94 | Authenticated encrypted vault and staged journal, before/after commit recovery | Pending old endpoint rollback indistinguishable from aborted commit; trusted journal required |
| ZC-95 | Separate POSIX encrypted transactional sandbox | Unified browser integration not implemented |
| ZC-96 | Frozen acceptance criteria, regression and independent aggregate reproduction | Manual Safari, real user migration, independent external review outstanding |

Reproduce:
```sh
python -m pip install -r requirements-semantic.txt -r requirements-v8.txt -r requirements-rc.txt
python nli_v7.py --setup --model-dir .zen-nli
python external_rc.py --setup --root .zen-rc --minilm .zen-nli
python external_rc.py --root .zen-rc --minilm .zen-nli
python minimax_rc.py
python rc_python_test.py
```
See benchmarks/MINIMUM-ASSURANCE-PROTOCOL.md. External models use pinned ONNX CPU weights; no training independence guarantee. ANLI CC-BY-NC-4.0 research only; SufficientFacts MIT dataset card. Results include scores/IDs, not raw external text. Source commit and file hashes recorded. All old experiments unchanged, historical RTE not fresh holdout. 
The minimax objective is worst expected utility over four specified distributions (or their convex hull); randomized policies sample once before observations. Static comparator may stop based on observations. Oracle is a bound. 
Recovery uses external trusted journal HMAC and per-vault AEAD identity, POSIX advisory lock and fsync. A pending transition permits exact old or new endpoint recovery; rollback to old after commit but before finalization cannot be distinguished from an aborted commit. This is reproduced in tests. Finalized rollback rejected if current journal retained. Journal and database rollback together, compromised key, hostile local process, power-loss filesystem guarantees and external side effects are outside scope. No browser coupling, migration or production use. No outbound project licence selected. Prior ZC-01–84 reconciliation retained; all release gates remain.
