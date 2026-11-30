# v0.7 executed research outcome — frozen protocol
Code/fixture/protocol head 6acaa0772e91c7928e122d694aa9fd67b8f5d17e. CI 46336728433: regression, semantic and sufficiency jobs all success. 49 Node + 24 Python + 24 Chromium = 97 regressions. v0.6 pre-fix 46336273229 reproduced two failures and one error; corrected 46336317823 passed 91 regressions. Historical audit and benchmark files not changed.
## Heldout results (80 cases, 16 supported)
| Method | TP | FP | FN | TN |
|---|---:|---:|---:|---:|
| Always accept | 16 | 64 | 0 | 0 |
| Exact structured, no veto | 16 | 8 | 0 | 56 |
| Structured consistency | 16 | 0 | 0 | 64 |
| Local NLI on structured+natural | 16 | 0 | 0 | 64 |
| Conjunction | 16 | 0 | 0 | 64 |
| NLI natural-only | 15 | 1 | 1 | 63 |
| Structured natural-only | 0 | 0 | 16 | 64 |
NLI threshold chosen on calibration only: 0.90 structured+natural, 0.95 natural-only; contradiction veto 0.5. No tuning after heldout. Structured/NLI/conjunction pass frozen initial synthetic gates; exact-no-veto and always fail. Structured missing reported 8/8 multi-missing. No superiority of conjunction over either strong baseline. Natural-only NLI false accept h3-3 wrong period (entailment .95917, contradiction .01464); false reject h1-9 multi-supported (one contradiction score .57888). All zero accepted methods have undefined selective risk. Structured is a grammar-specific consistency checker, not a truth verifier. The same templates appear across different entities; no external corpus or independent human labelling. Zero observed false accepts does not imply zero population error.
## Acquisition
40/40 recoverable cases recovered at one cost unit each; 56/56 post-acquisition supported accepted, 0/24 opposing cases accepted. First-in-pool baseline 16/56 correct and 0/24 false, always selects wrong catalogue record by fixture construction. This baseline is weak. A uniform random selection between two candidates would recover an expected 20/40 missing cases analytically under this design; a static exact catalogue matcher would make the same selection as the guided policy under one-step budget. No demonstrated adaptivity or advantage over a strong catalogue baseline; real evidence acquisition not tested. No claim novelty.
## v0.6 exploratory reanalysis (not a change to original protocol)
Enumerating observed calibration score/margin breakpoints: dense/BM25/overlap still no feasible point; RRF 8 feasible combinations, selected threshold .03278688524590164 and margin .0026281550871714854; calibration accepted 2/16 correct, heldout accepted 5/36, 4 correct, 1 unanswerable false accept (20% selective risk, 13.89% coverage). Original 144-point frozen grid still zero coverage for all. Exploratory analysis is post-historical-result, not confirmatory.
## Preservation
Artifacts 15340720743 (historical replay+exploration; sha256 be095c7417134ba8bb48724ca97ee691b9344650d1d85b44a02d3f6dd2e0f116), 15340615620 (all per-case decisions and scores; sha256 33d8880de2de68f503603d2d5f08409052f2df5d84d8dd3d9171a9fbde7ef084). Both expire 2027-02-28 according to GitHub. Downloaded preservation archive includes these plus prior 4 v0.5/v0.6 artifacts; all ZIP integrity checks passed; recomputation of all v0.7 confusion matrices matches CI summaries. Original source datasets and protocols remain in Git. Raw CI archives have finite retention; keep downloaded copy.
## Authority and release
Six new Python tests pass: structured context, bounded acquisition, stale/new conflict certificate, scoped retrieval, single-use race/revocation, concurrent replace/consume and expiry recheck (grouped tests). Evidence generation and receipt committed atomically in separate private plaintext SQLite sandbox. No direct encrypted browser vault coupling, no general external execution; same-user local adversary and rollback outside threat model. Manual Safari, actual export migration, external security review remain unmet. Do not merge. No third-party certification.
