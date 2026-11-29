# ZenCanvas.AI v0.2 — Collaborative Block Editor and Spatial Knowledge Engine

Independent AFFiNE-inspired, experimental single-user local-first workspace. No AFFiNE source code or assets are incorporated. The release title describes the product direction: actual concurrent multi-user collaboration is **not implemented**.

## Run locally

```sh
git clone -b feat/v0.2-spatial-block-editor https://github.com/ZenKOH/ZenCanvas.AI.git
cd ZenCanvas.AI
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000 using the same browser profile and origin as v0.1 if migrating existing data. No runtime dependencies or API keys.

## Features

- Retains v0.1 documents, search, record links/backlinks, task board, evidence/decision registers, canvas cards and connections.
- Line-based block editing (paragraphs, two heading levels, bullets, quotes, tasks and indented code), move/delete/add blocks, checked tasks, raw Markdown mode and read-only preview with a limited Markdown subset (including simple emphasis and fenced code).
- Preview renders user-supplied text with DOM text nodes; raw HTML and embedded media are not interpreted.
- Canvas zoom 25–200%, fit/reset, blank-space drag panning, scroll navigation, cursor-anchored modifier-wheel zoom, scale-correct card dragging and keyboard movement.
- Workspace-wide undo/redo in the current browser session, bounded to 20 snapshots and 1.5 million serialized characters per stack. A new edit after undo clears redo.
- Named, persistent full-workspace checkpoints, retained on restore, with explicit removal. Up to 20 checkpoints and 1.5 million serialized characters total; capacity rejects new checkpoints instead of silently pruning. Checkpoints are not an audit trail.
- v1 migration and v2 backup validation; v1 storage remains unchanged. v2 uses a new key and stores the original v1 workspace schema inside a v2 envelope with checkpoints. Export before migrating, and keep the original v1 backup. v2 edits do not flow back into v1.
- Cross-tab conflict detection pauses writing when external changes are detected; it is not a CRDT or atomic compare-and-swap across simultaneous browser tabs.

## Test commands

```sh
npm run check
python3 -m pip install playwright==1.51.0
python3 -m playwright install chromium
# With the local server running in another terminal:
python3 browser_test.py
```

GitHub Actions runs syntax checks, the 10 original and 8 added model cases, and 6 Chromium scenarios on PRs. The browser suite must be executed before release. During implementation, the exact fetched model/test source ran in a V8-compatible assertion harness (18/18); this is not a substitute for native Node or real browser CI. Check the PR for actual CI results.

## Limitations

No encrypted storage, authentication, multi-user editing, full CommonMark parser, arbitrary rich inline styling UI, immutable audit history or agent integration. Markdown formatting beyond the supported subset remains accessible in source mode; preview is not full CommonMark. Browser localStorage quota and origin restrictions apply. No automatic revision checkpoint per edit; undo/redo is session-only. Export before closing if saving is paused or fails. Do not store clinical, sensitive or irreplaceable data in this prototype. The GitHub repository is public; keep backups and credentials outside it. No outbound license has been selected.

## Next release gate

Pass native Node and browser CI, manually verify macOS/Safari and migration against a disposable copy of a real v0.1 export, review storage and concurrent-write failure modes, then consider merging. True multi-user editing and durable transactional storage require a separate architecture and acceptance criteria.
