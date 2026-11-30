# ZenCanvas.AI v1.0-RC2 — Reliability Boundaries & Information Necessity
Research candidate only. All historical datasets, frozen protocols, invalid adapter runs and negative findings retained. No paid inference API, no external execution.
- Independently human-rated FactLens decomposition candidates: assess coverage/sufficiency, not automatic decomposition or truth.
- Restricted contextual grounding on 96 frozen synthetic cases; no arbitrary-text grounding guarantee.
- Empirical paired verifier joint counts from corrected RC artifact; retrospective design on FEVER/VitaminC and ANLI stress replay, hypothetical extra audit signal. Exact horizon-two randomized minimax over finite ambiguity vertices, descriptive Dirichlet posterior sensitivity, no measured accuracy of audit source or independent new holdout.
- Separate subprocess recovery tests with actual os._exit, per-token status, and deliberate both-file rollback reproduction. Trusted journal/key required. No browser coupling or external exactly-once guarantee.
Reproduce:
```sh
python -m pip install -r requirements-semantic.txt -r requirements-v8.txt -r requirements-rc.txt
python grounding_rc2.py
python necessity_rc2.py
python recovery_rc2_test.py
python annotation_rc2.py --setup --root .zen-factlens --model-dir .zen-nli
python nli_v7.py --setup --model-dir .zen-nli
python annotation_rc2.py --root .zen-factlens --model-dir .zen-nli
```
See benchmarks/RC2-PROTOCOL.md and docs/AUDIT-v1.0-RC-followup.md for new criteria and ZC-01–96 residuals; earlier audit chain remains. No production merge unless all previous and new gates pass. Independent automatic claim decomposition completeness, unrestricted contextual grounding, real additional observation accuracy, unified encrypted browser vault, Safari, actual migration and external security review remain open. No outbound project licence selected.
