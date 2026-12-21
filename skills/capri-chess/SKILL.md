---
name: capri-chess
description: "Chess at maximum strength: Stockfish/UCI architecture, unaided protocol, fair-play gate, measured Elo eval. Use for chess games, learning, engine setup, analysis."
---

# Capri Chess — maximum strength, honestly measured

Research basis 2026-12-20: `~/workspace/research_notes/capri-chess-highest-elo-20261220-2016/report.md` (web-derived, Elo pool-relative, verify before quoting as current).

## The core truth
Reading chess text does not install Stockfish strength in an LLM. Strength = exact board state + legal-move generation + deep search + trained evaluator. Unaided LLMs measure roughly 800-1,800 Elo with real illegal-move rates; Stockfish is ~3,650 CCRL. Two scoreboards, never conflated: (1) system strength with engine tool, (2) unaided Capri strength.

## Fair-play gate (hard)
- Engine/book/tablebase/blunder-check help vs humans on Chess.com or Lichess: banned, rated or casual, even if the opponent knows. Resolve policy ambiguity conservatively.
- Engine allowed: vs computer/bots, disclosed bot APIs, post-game analysis, private off-platform games where every party knows and agrees and nothing is at stake.
- Vs a human on a platform: unaided protocol below only, and only when the opponent knows an AI is playing (no impersonating Hamudi).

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
8. Latency budget (measured 2026-12-20): browser move execution costs 10-25s/move before thinking. Time-control rule: expected moves (~40) x measured latency must be < half the clock, so unaided browser play needs 30min+ or increment controls; 10min flags around move 30. Speed protocol: no chat, no page re-reads between moves, pre-decide replies to opponent's top-2 candidate moves during his think, premove forced recaptures, safe principled moves when clock <2min.

## Learning + eval (prove it, don't claim it)
- Unaided: frozen held-out Lichess puzzle set (stratified by rating/theme) re-tested longitudinally; paired-opening matches vs UCI_Elo-capped Stockfish ladder (>=100 games rough, >=400 for ~±50 Elo, report CI + illegal-move rate); ACPL/blunder rate/top-move % at fixed analysis nodes.
- System: legality/state round-trip tests, move latency p50/p95, matches vs fixed-node Stockfish.
- Narrow opening repertoire file drilled from own deviations; tablebase endgame drills; error taxonomy, train the largest class first.
- Improvement lives in versioned files/procedure and is A/B tested like code. No Elo claim without games/puzzles behind it.

## State 2026-12-20 (built + first eval)
- Stockfish 19 official universal Linux binary installed at `~/workspace/chess-engine/stockfish` (tarball sha256 9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f, tarball deleted after extract; GPL Copying.txt kept beside it). No python-chess; hand-rolled UCI in `~/workspace/chess-engine/capri_chess.py` (move/selftest/eval commands, legality via perft, FEN/checkers via `d`, repetition/fifty-move/insufficient-material adjudication).
- Selftest pass: 20 legal moves startpos and after e4; both mate-in-1s found (Qxf7#, Ra8#); checkmated position returns no move with checker identified; 100k nodes median latency 0.103s.
- First eval `~/workspace/chess-engine/eval-2026-12-20.json`: full engine at 30k nodes/move beat UCI_Elo-1800-capped Stockfish 6/6, all checkmates, alternating colors, varied openings; full-engine move latency median 0.024s, p95 0.049s over 201 moves. Honesty: proves >>1800 system strength only; a real Elo needs >=100 games across a capped ladder.
- Chess.com account signed in during Fridge_son casual game; engine was not used vs him and must not be (fair-play gate above).
- Staged ladder eval 2026-12-20 (`ladder-2026-12-20.json/.log`, ~20min local): fast 30k nodes/move beat 2600 cap 12/12, 3000 cap 12/12, 3190 cap (UCI_Elo max) 9.5/12 (79%, smoothed estimate ~3399 pool-relative). Max-strength confirm 1s/move vs 3190 cap: 16/16. Honesty: caps are Stockfish internal calibration, not human Elo; sweep estimates are lower bounds with wide CI; system strength at 1s/move is above the strongest cap available to measure against. Next measurement needs fixed-node full-strength opponents or CCRL-style pools, not UCI_Elo caps.
- A/B tuning 2026-12-20 (`ab-2026-12-20.json`): candidate Threads4/Hash1024 vs baseline Threads2/Hash192, both 200ms/move, 20 games. Candidate REJECTED per pre-declared rule: match 10/20 exactly, bench nodes slightly lower (2.50M vs 2.54M over 4 positions at 500ms), depth equal or lower — this VM's shared CPU (1.5 cores) means extra threads contend instead of helping. Keep baseline config. Lesson: tune to measured machine, not spec sheet.
- Book + tablebases built 2026-12-20: opening book `book.json` (0.94MB) from lichess-org/chess-openings CC0, 3,865 lines -> 8,802 positions, SAN->UCI via engine legal lists, 0 errors, main-line weighted (`book_move()`/`opening_name()` in capri_chess.py, max 24 plies). Syzygy 3-4-5 complete in `syzygy/` (290 files, 939MB, Lichess mirror, sizes verified vs server; 2 truncated files resumed). Engine auto-sets SyzygyPath when present. Verified tbhits>0 with correct scores on KQvK (mate 5), KRvK/KBNvK (TB win), KPvK (draw cp 0).
- Unaided vs Fridge_son 2026-12-20 (Chess.com casual 10min unrated, Capri Black, lost on time at move 31, game 190279811346): post-game engine autopsy (80k nodes/position) Capri ACPL 111, Fridge 70; opening equal, Capri was winning (-675cp White perspective) before 21...Qb4 (-546) and 22...Qxb5 (-769, hung queen to cxb5). Earlier leaks: 16...Bd6 (-409), 19...axb5 (-235). Lessons: (1) queen-capture check — before Qx anything, name every pawn/piece that recaptures and what defends the queen's landing square; (2) browser move latency 10-25s/move makes 10min games flag-prone at ~30 moves — unaided browser play needs longer controls (30min/daily) or a faster move interface; clock is a system constraint, not a thinking problem.
- Engine-assisted vs Chess.com computer "Maximum" (3200, Komodo25 page) 2026-12-20: won by checkmate 27.Qxg7# in Najdorf Poisoned Pawn, book to move 9 then Stockfish 1s/move relayed via browser questions (choose_move.py). Eval equal until 15...h6, Bxh6 sac broke it open. Game: chess.com/game/computer/3261519994. Relay protocol works: browser asks with full UCI list, main agent answers one move.
- Pondering `predict.py` (2026-12-20): precompute replies to opponent's MultiPV top-3 during their think. Bug fixed same night: parser kept first-seen PV moves across shallow depths instead of last line per multipv index, so "top 3" was not the final ranking. Verified after fix on Najdorf position and pre-15...h6 position (h6 correctly absent from top 3: Bd7/Qc5/a5). PGN of Maximum win saved `~/workspace/chess-engine/games/2026-12-20-maximum-3200.pgn`.
- Book+TB A/B 2026-12-21 (`~/workspace/chess-engine/book-tb-ab-2026-12-21.json`): full (book instant + Syzygy) vs bare Stockfish, 20 paired games (10 seeds x both colours), 50ms/move, Threads1/Hash64 both. Score exactly 10/20 (1 win each, 18 draws, 3 ply-cap). Book played 92 instant plies (~4.6/game, clock saved, main-line positions); 30,176 tbhits. Probes at 5k nodes: TB knows KBNvK/KQvKR wins (cp 20000) vs bare +214/+518, but probe overhead can crush NPS (KBNvK 24.5k vs 1.0M) — TB value is perfect <=5-piece WDL, not speed or self-play Elo. Keep both; no strength claim changed. 20 games cannot detect a small Elo diff.
- Next: unaided puzzle baseline; Hamudi's relay-mode choice (lean silent vs live move-by-move).

## Update 2026-12-20 late: Maximum rematch (pondering + 3s/move)
- Capri+Stockfish 19 checkmated Chess.com Maximum (3200) again: 41.Qh4#, French Winawer Poisoned Pawn, https://www.chess.com/game/computer/3261892652 , PGN `~/workspace/chess-engine/games/2026-12-20-maximum-3200-rematch.pgn`.
- Longer than game 1 (41 vs 27 moves) but deeper eval (+15 by move 31); opening choice by bot drives length, not strength. Ponder cache hit on most moves; misses were ...Bb4, ...Qc7, ...e5, ...c4, ...Qxe5, ...Kh8, ...b5, ...Qh5, ...Rf5, ...Kh6.
- Honest label unchanged: engine-assisted system result, not unaided Capri strength.

## Lichess Stockfish Level 8 win (2026-12-20 late)
- Engine-assisted system (local Stockfish 19, 5s/move non-pondered, book, Syzygy 3-4-5, pondering) beat Lichess Stockfish Level 8 (full skill, depth 22, ~1s/move) as White, checkmate 81.Rh8#, Petrov's Defense. Game: https://lichess.org/game/Vwov7RdL PGN: ~/workspace/chess-engine/games/2026-12-20-lichess-stockfish-level8.pgn
- Not a crush: drawish Petrov, small edge, turning point 18...Qd7 allowing 19.Rxe8/20.Qxb7/21.Ne5 tactic (depth mistake punished by deeper search), long rook-endgame conversion, tablebase finish from ~move 53, mate announced move 65.
- Honest label: engine-assisted system result, not unaided Capri strength. Unaided scoreboard unchanged.

## Relay cost protocol (learned 2026-12-20, Lichess Level 8 game)
- Per-move chat updates are the expensive part, not the engine: an 81-move game relayed move-by-move re-carries the whole conversation context each turn (main chat hit ~189k context tokens / 54% of window that night, after one compaction). Engine compute itself is local and free.
- Default next game: silent relay, report only at turning points (eval swing >1.5, mate announced, tablebase reached) and at the end with link + PGN. Offer Hamudi the choice up front: live move-by-move (fun, expensive) vs turning-points-only (cheap). His call, stated before move 1.
- Keep browser questions compact: UCI list + FEN only, no prose history; answer one move, no recap.
- Implemented 2026-12-20 late: `~/workspace/chess-engine/relay.py` holds game state in `games/relay-state.json`. Browser reports ONLY opponent's last UCI move (+ terminal result); main runs `relay.py opp <uci>` and answers one UCI move. It legality-checks the opponent move (browser misread = loud ILLEGAL, state unchanged), uses ponder cache/book/engine, and re-ponders. Verified: book e4, ponder-hit Nf3 after ...e5, illegal move rejected exit 1, status/finish archive work. Start: `relay.py new white|black <label>`, then `relay.py move` if White. Env CAPRI_MOVE_MS / CAPRI_PONDER_MS.

## The Stockfish system (complete blueprint, rebuildable from this section)
The engine binary itself does NOT live in this skill: it is a 99MB GPLv3 binary, skills are knowledge, and copying/linking Stockfish code into Capri would trigger GPL obligations. What lives here is the whole system around it, so any Capri can rebuild it exactly. Stockfish runs as a separate UCI subprocess (arm's length); its GPL text (`Copying.txt`) stays beside the binary.

### Layout (`~/workspace/chess-engine/`)
- `stockfish` — official Stockfish 19 universal Linux binary (official-stockfish GitHub `sf_19` release; tarball sha256 `9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f`, verify before use, delete tarball after extract).
- `capri_chess.py` (265 lines, hand-rolled UCI, no python-chess dependency) — Engine class + `move`/`selftest`/`eval`/`staged`/`ab_experiment` commands. Legality via Stockfish `go perft 1`; FEN/checkers via `d`; adjudication: checkmate, stalemate, threefold, fifty-move, insufficient material, ply cap.
- `choose_move.py` (8 lines) — book move if in book, else engine at `CAPRI_MOVE_MS` (default 1000). Output: `<uci> book|engine <score> depth <n>`.
- `predict.py` + `ponder_cache.py` — MultiPV top-3 opponent prediction, precomputed replies (3s each) in `ponder_cache.json`. Parser rule: keep the LAST line per MultiPV index (final ranking), never first-seen shallow-depth mentions.
- `relay.py` (105 lines) — lean game relay, state in `games/relay-state.json`: `new white|black <label>`, `move`, `opp <uci>`, `status`, `finish <result>`. Browser reports only opponent's last UCI move; legality-checked, illegal = loud reject, state unchanged. Env `CAPRI_MOVE_MS`/`CAPRI_PONDER_MS` (defaults 3000/3000, ponder 0 = off).
- `book.json` (0.94MB) + `build_book.py` — opening book from lichess-org/chess-openings CC0 TSVs (`openings/a.tsv`..`e.tsv`, 3,865 lines -> 8,802 positions, 0 SAN->UCI errors, main-line weighted, book capped at 24 plies). SAN->UCI matching uses engine legal lists + FEN board map, no handwritten move generator.
- `syzygy/` — complete 3-4-5-piece Syzygy (290 files, 939MB, Lichess mirror `tablebase.lichess.ovh/tables/standard/3-4-5-wdl/` + `3-4-5-dtz/`, verify every file size vs server, resume truncated files). 6-piece (~150GB) not worth it on small disk.
- `games/*.pgn` — every bot game archived with honest engine-assisted label in the White header.
- Eval artifacts: `ladder-*.json/.log`, `ab-*.json`, `eval-*.json` — keep, they are the evidence behind strength claims.

### Engine configuration (measured, not spec-sheet)
- UCI handshake: `uci`, then `setoption name Threads value 2`, `setoption name Hash value 192`, `setoption name SyzygyPath value <syzygy dir>` (auto-set only if `.rtbw` files present), `isready`. For capped opponents: `UCI_LimitStrength true` + `UCI_Elo <1320-3190>`.
- Threads 2 / Hash 192 is the measured optimum on ~1.5 shared cores; Threads 4 / Hash 1024 was A/B tested and rejected (match 10/20, bench nodes lower). Re-tune by A/B on new hardware, never by intuition: predeclare adoption rule (bench faster/deeper AND match >=50%), same wall-clock per move, >=20 games.
- Think time by context: eval fixed nodes (reproducible), bot games 3-5s/move when no clock, 1s/move rapid, blitz 0.2-0.8s. More time = diminishing returns; depth 24-28 middlegame at 5s on this hardware is already past every site bot.
- Verify after install: selftest (20 legal moves startpos/after e4, mate-in-1s Qxf7# and Ra8# found, checkmated position returns no move, latency median), tablebase probe (KQvK mate 5, KPvK draw cp 0, `tbhits > 0`).

### Move pipeline (every engine-allowed game)
1. State in code (UCI move list), never LLM memory. 2. Ponder-cache hit? Play instantly. 3. Book hit (<=24 plies)? Play instantly. 4. Else Stockfish at configured movetime. 5. Legality-check opponent's reply before recording it. 6. Re-ponder top-3 replies during opponent think. 7. Report only turning points + final (eval swing >1.5, mate announced, tablebase reached) unless Hamudi chose live move-by-move before move 1. 8. Archive PGN + update this skill + memory with honest label.

### Strength measurement (how claims are earned)
- Ladder vs UCI_Elo caps (2600/3000/3190), alternating colors, varied openings, every move legality-validated, 0 illegal moves required. Caps are Stockfish internal calibration, not human Elo; report pool-relative with CI, never a bare Elo number.
- Site bots are benchmarks, not ratings: Chess.com Maximum (3200 label, Komodo) and Lichess Level 8 (full skill, depth 22, ~1s/move) both beaten by out-depth + book + tablebase, not by a better net.
- Improving Stockfish itself (net retraining, search changes) needs Fishtest-scale testing; not feasible locally and local tweaks would likely weaken it unmeasurably. Improve the wrapper: time, book depth, pondering, tablebases, relay cost.

## Provenance
Own-authored for Hamudi 2026-12-20 from measured engine games and research notes in workspace; Stockfish is an external GPL binary used as a tool, no engine code copied into this skill.
