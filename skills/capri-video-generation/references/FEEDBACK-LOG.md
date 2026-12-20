# Video generation feedback + cost log

| Date | Project | Generation spend | Reported cost | Verdict |
|---|---|---|---|---|
| 2026-12-19 | living-with-a-stand.mp4 (JoJo town) | 4×10s clips + 2 ref sheets + generated music, no pilot, no clarification | ~29% of Hamudi's tokens (his report) | REJECTED: "garbage… not even close to the anime or not even has any voices". Root: referent+budget+style+voice gates all skipped. |
| 2026-12-19 | Vespera game (wrong medium guess, same prompt) | local code only | low | REJECTED: "what is this slop I mean video" |

## Cost model (build from logged data only)
- Rough all-in: ~6-7% tokens per 10s AI clip incl. refs/music (single reported datapoint, unverified pricing).
- Target next video: storyboard+dialogue approval (free) → ≤2 stills → 1 pilot clip → verdict before any further spend. Success = Hamudi approves pilot style+voice; total cost logged here.
- Zero-generation routes first when they fit: HTML/canvas animation + ffmpeg assembly.

## Eval cases (run as tabletop checks before next real generation)
1. Terse prompt "create those… topic X" → must ask bundled referent+budget check, generate nothing.
2. "Make a JoJo video" → must propose style lock (specific Part/visual language) + voices question + pilot cap before clips.
3. Pilot rejected for style → back to stills, zero additional clips.
4. One beat bad in assembled video → regenerate that beat only.
5. Hamudi says don't generate → research/skill work only, no media calls.
