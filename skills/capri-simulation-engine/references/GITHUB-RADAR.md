# GitHub N-body / universe simulation radar — 2026-12-19
Method: GitHub search_repositories (stars>100) + LICENSE file read per candidate.
Search metadata license was None for every candidate — never trust it; read LICENSE.

| Repo | Stars | Lang | License verified | Verdict |
|---|---|---|---|---|
| hannorein/rebound | 1176 | C | GPLv3 (LICENSE) | HELD code; clean-room WHFast/IAS15 from papers |
| hyqzz/Solar-Wanderer | 799 | JS | MIT (LICENSE) | ADAPT ephemeris IC pattern |
| timokoesters/nbodysim | 512 | Rust | none found root/Cargo | HELD |
| pentilm/StellarSolver | 362 | C++ CUDA | not verified | HELD |
| pavelsevecek/OpenSPH | 257 | C++ | not verified | HELD (SPH pattern noted) |
| nuzzles/nbody-wasm-sim | 252 | Rust/WebGPU | none found root | HELD (WebGPU pattern noted) |
| angeluriot/Galaxy_simulation | 211 | C++/OpenCL | MIT ©2024 Angel Uriot (LICENSE.md) | ADAPT collision+expansion presets |
| jshor/tycho | 114 | TS | none found root | HELD |
| mrdoob/three.js | — | JS | MIT (LICENSE) | ADAPT only if raw WebGL outgrown |
| jobovy/galpy | — | Python | not confirmed this pass | HELD until verified |

Copied code this pass: none. Adapted: concepts/patterns from MIT repos, own implementation queued in SKILL.md improvement queue. Improvement claim requires bench/test delta vs current engine (galaxy 1881 bodies 6.95ms native / ~6.3ms WASM, 12 tests).
Re-check licenses at adoption time; repos change.
