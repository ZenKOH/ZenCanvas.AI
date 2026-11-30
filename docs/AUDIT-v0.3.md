# v0.3 negative findings and release gates
- v0.2 original runner incompatibility: run 46326112909.
- v0.2 audit pre-fix run 46326969681: 9/11 Chromium tests passed; stale verification status reproduced, quota injection test itself errored.
- v0.2 intermediate run 46327012130: stale status test passed, quota injection still errored.
- v0.2 final run 46327233788: 18 model + 11 Chromium passed; manual Safari and real v0.1 export remain untested.
- v0.3 initial run 46327432687, head 5b56c09a174e4bc143ebe08c31c7dd4dcf243679: 27 model + 11 v2 browser + 5/6 v3 browser passed; relationship selector could not be resolved by exact accessible label, so graph/retrieval browser scenario did not finish. Preserve failure. Add explicit aria-labels before rerun.
- The real concurrent IndexedDB test produced exactly one successful writer; injected abort preserved previous record. Stale tab was rejected. Corrupted database was not overwritten.
- Synthetic scale benchmark (single run, not latency guarantee): 100 records migration 3.145 ms, indexing 2.030 ms, pre-indexed retrieval 7.715 ms; 2000 records migration 25.099 ms, indexing 16.026 ms, pre-indexed retrieval 5.889 ms, serialized size 2208834 bytes.
- Remaining gaps: manual Safari, real workspace migration, independent security audit, full Notion archive import, authenticated provenance, external agent interface, durable immutable revision history, browser rendering/storage performance. No clinical data.
