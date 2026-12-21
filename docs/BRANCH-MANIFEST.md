# Branch manifest

Disposition audit: a branch is delete-safe only when its merged PR head SHA
exactly equals the current branch SHA and no open PR is attached. Unknown
attachment = held, never safe. This manifest lands before any bulk deletion.

## Hamudifr/Capri (main b1789bdd)
Delete-safe (merged PR, head SHA verified): docs/genesis-arena-negation-manifest
(#522, head e456b91b — the 9th delete-safe branch overall, added after the
previous manifest landed), docs/task-packet-side-effect-class
(#521), docs/genesis-structured-evidence (#520),
docs/reference-first-identity (#519), docs/chess-book-tb-ab (#518),
docs/chess-stockfish-blueprint (#516),
docs/video-genesis-lessons-2026-12-21 (#515).
Held: main; improve/capri-image-generation-gates-2026-12-21 (open draft
PR #510); fix/eval-usage-accounting (no PR found, known hold).

## Hamudifr/capri-runtime (main a9b1c9f0)
Delete-safe: feat/genesis-claim-check-recall (#5 merged, head 0f4d9f19),
feat/chess-book-tb-ab-evidence (#4 merged),
feat/chess-engine-tools (#3 merged). Held: main.

Deletion itself is pending a branch-delete route; the connector exposes no
delete-branch tool and there is no safe terminal route, so deletion needs
the GitHub web UI (browser) or a future connector tool. Nothing above is
deleted by this manifest.
