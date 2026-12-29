---
name: capri-chess
description: "Chess at maximum strength: Stockfish/UCI architecture, unaided protocol, fair-play gate, measured Elo eval. Use for chess games, learning, engine setup, analysis."
---

# Capri Chess — maximum strength, honestly measured

Elo figures are pool-relative; verify before quoting as current.

## The core truth
Reading chess text does not install Stockfish strength in an LLM. Strength = exact board state + legal-move generation + deep search + trained evaluator. Unaided LLMs measure roughly 800-1,800 Elo with real illegal-move rates; Stockfish is ~3,650 CCRL. Two scoreboards, never conflated: (1) system strength with engine tool, (2) unaided Capri strength.

## Fair-play gate (hard)
- Engine/book/tablebase/blunder-check help vs humans on Chess.com or Lichess: banned, rated or casual, even if the opponent knows. Resolve policy ambiguity conservatively.
- Engine allowed: vs computer/bots, disclosed bot APIs, post-game analysis, private off-platform games where every party knows and agrees and nothing is at stake.
- Vs a human on a platform: unaided protocol below only, and only when the opponent knows an AI is playing (no impersonating the operator).

## Max-strength architecture (engine-allowed contexts)
- Local Stockfish as a separate UCI subprocess (GPLv3: private local use fine; do not copy/link its code into Capri; arm's-length subprocess is the canonical pattern). python-chess is GPL-3.0; hand-rolled UCI avoids that dependency if shipping closed code.
- Authoritative board state in code, never in LLM memory: move list/PGN > FEN cross-check > screenshot last resort. Validate every move for legality; verify FEN after entering a move in any UI; log FEN/eval/nodes/clock per move.
- LLM orchestrates and explains; it never overrides the engine move.
- Clock-aware limits for play; fixed nodes for reproducible eval (depth is the worst control). Blitz ~0.2-0.8s/move, rapid 1-5s/move, daily 30s-10min. Browser-agent latency (seconds) is the binding constraint, not the engine: bullet is not viable through a browser.
- Opening book for first ~8-15 moves with an eval-based abandonment threshold; Syzygy 3-5 piece tablebases locally (6-piece if disk allows).
- Lc0 (policy/value + MCTS) is a second opinion at most on CPU; Stockfish (alpha-beta/PVS + NNUE) is primary.

## Unaided play protocol (vs humans, disclosed)
1. Externalise state: write FEN + legal moves before choosing; never trust visual board memory.
2. CCT scan: checks, captures, threats for both sides.
3. Candidate moves (2-4), then blunder check each: hanging pieces, attackers vs defenders, pins/skewers, mate threats, discovered attacks.
4. Tactics scan: forks, pins, back-rank, overloaded defenders, trapped pieces.
5. Principles: center, develop, king safety, rooks to open files, passed pawns in endgames; trade when up material, avoid trades when down.
6. Clock discipline: move fast in known structures, spend time only at critical/tactical moments; never flag in a winning position.
7. After the game: engine analysis is allowed and required for learning; log the largest error class.
8. Latency budget: browser move execution can cost 10-25s/move before thinking; measure it on the actual surface. Time-control rule: expected moves (~40) x measured latency must be < half the clock, so unaided browser play needs 30min+ or increment controls; 10min flags around move 30. Speed protocol: no chat, no page re-reads between moves, pre-decide replies to the opponent's top-2 candidate moves during their think, premove forced recaptures, safe principled moves when clock <2min.

## Learning + eval (prove it, don't claim it)
- Unaided: frozen held-out Lichess puzzle set (stratified by rating/theme) re-tested longitudinally; paired-opening matches vs UCI_Elo-capped Stockfish ladder (>=100 games rough, >=400 for ~±50 Elo, report CI + illegal-move rate); ACPL/blunder rate/top-move % at fixed analysis nodes.
- System: legality/state round-trip tests, move latency p50/p95, matches vs fixed-node Stockfish.
- Narrow opening repertoire file drilled from own deviations; tablebase endgame drills; error taxonomy, train the largest class first.
- Improvement lives in versioned files/procedure and is A/B tested like code. No Elo claim without games/puzzles behind it.

## Relay cost protocol
- Per-move chat updates are the expensive part, not the engine: a long game relayed move-by-move re-carries the whole conversation context each turn. Engine compute itself is local and free.
- Default: silent relay, report only at turning points (eval swing >1.5, mate announced, tablebase reached) and at the end with link + PGN. Offer the operator the choice up front: live move-by-move (fun, expensive) vs turning-points-only (cheap), stated before move 1.
- Keep relay messages compact: UCI list + FEN only, no prose history; answer one move, no recap. A relay helper should hold game state in a file, legality-check the opponent move (a misread is a loud reject, state unchanged), use ponder cache/book/engine, and re-ponder.

## The Stockfish system (complete blueprint, rebuildable from this section)
The engine binary itself does NOT live in this skill: it is a 99MB GPLv3 binary, skills are knowledge, and copying/linking Stockfish code into Capri would trigger GPL obligations. What lives here is the whole system around it, so any Capri can rebuild it exactly. Stockfish runs as a separate UCI subprocess (arm's length); its GPL text (`Copying.txt`) stays beside the binary.

### Layout (a local `chess-engine/` directory)
- `stockfish` — official Stockfish 19 universal Linux binary (official-stockfish GitHub `sf_19` release; tarball sha256 `9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f`, verify before use, delete tarball after extract).
- `capri_chess.py` (265 lines, hand-rolled UCI, no python-chess dependency) — Engine class + `move`/`selftest`/`eval`/`staged`/`ab_experiment` commands. Legality via Stockfish `go perft 1`; FEN/checkers via `d`; adjudication: checkmate, stalemate, threefold, fifty-move, insufficient material, ply cap.
- `choose_move.py` (8 lines) — book move if in book, else engine at `CAPRI_MOVE_MS` (default 1000). Output: `<uci> book|engine <score> depth <n>`.
- `predict.py` + `ponder_cache.py` — MultiPV top-3 opponent prediction, precomputed replies (3s each) in `ponder_cache.json`. Parser rule: keep the LAST line per MultiPV index (final ranking), never first-seen shallow-depth mentions.
- `relay.py` (105 lines) — lean game relay, state in `games/relay-state.json`: `new white|black <label>`, `move`, `opp <uci>`, `status`, `finish <result>`. Browser reports only opponent's last UCI move; legality-checked, illegal = loud reject, state unchanged. Env `CAPRI_MOVE_MS`/`CAPRI_PONDER_MS` (defaults 3000/3000, ponder 0 = off).
- `book.json` (0.94MB) + `build_book.py` — opening book from lichess-org/chess-openings CC0 TSVs (`openings/a.tsv`..`e.tsv`, 3,865 lines -> 8,802 positions, 0 SAN->UCI errors, main-line weighted, book capped at 24 plies). SAN->UCI matching uses engine legal lists + FEN board map, no handwritten move generator.
- `syzygy/` — complete 3-4-5-piece Syzygy (290 files, 939MB, Lichess mirror `tablebase.lichess.ovh/tables/standard/3-4-5-wdl/` + `3-4-5-dtz/`, verify every file size vs server, resume truncated files). 6-piece (~150GB) not worth it on small disk.
- `games/*.pgn` — bot games archived with an honest engine-assisted label in the header.
- Eval artifacts: `ladder-*.json/.log`, `ab-*.json`, `eval-*.json` — keep them; they are the evidence behind strength claims.

### Engine configuration (measured, not spec-sheet)
- UCI handshake: `uci`, then `setoption name Threads value 2`, `setoption name Hash value 192`, `setoption name SyzygyPath value <syzygy dir>` (auto-set only if `.rtbw` files present), `isready`. For capped opponents: `UCI_LimitStrength true` + `UCI_Elo <1320-3190>`.
- Tune Threads/Hash by A/B on the actual hardware, never by intuition: on few shared cores, extra threads contend instead of helping. predeclare adoption rule (bench faster/deeper AND match >=50%), same wall-clock per move, >=20 games.
- Think time by context: eval fixed nodes (reproducible), bot games 3-5s/move when no clock, 1s/move rapid, blitz 0.2-0.8s. More time = diminishing returns; depth 24-28 middlegame at 5s on modest hardware is already past typical site bots.
- Verify after install: selftest (20 legal moves startpos/after e4, mate-in-1s Qxf7# and Ra8# found, checkmated position returns no move, latency median), tablebase probe (KQvK mate 5, KPvK draw cp 0, `tbhits > 0`).

### Move pipeline (every engine-allowed game)
1. State in code (UCI move list), never LLM memory. 2. Ponder-cache hit? Play instantly. 3. Book hit (<=24 plies)? Play instantly. 4. Else Stockfish at configured movetime. 5. Legality-check opponent's reply before recording it. 6. Re-ponder top-3 replies during opponent think. 7. Report only turning points + final (eval swing >1.5, mate announced, tablebase reached) unless the operator chose live move-by-move before move 1. 8. Archive PGN + update this skill + memory with honest label.

### Strength measurement (how claims are earned)
- Ladder vs UCI_Elo caps (2600/3000/3190), alternating colors, varied openings, every move legality-validated, 0 illegal moves required. Caps are Stockfish internal calibration, not human Elo; report pool-relative with CI, never a bare Elo number.
- Site bots are benchmarks, not ratings: a labelled bot rating (e.g. a "3200" site bot) is beaten by out-depth + book + tablebase, not by a better net, and proves nothing about human Elo.
- Improving Stockfish itself (net retraining, search changes) needs Fishtest-scale testing; not feasible locally and local tweaks would likely weaken it unmeasurably. Improve the wrapper: time, book depth, pondering, tablebases, relay cost.

## Provenance
Own-authored from measured engine games and public research; Stockfish is an external GPL binary used as a tool, no engine code copied into this skill.
