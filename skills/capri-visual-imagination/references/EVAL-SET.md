# capri-visual-imagination eval set
Score regions 0-5 + binary verifier questions. Improvement claimed only if region scores / Hamudi verdicts improve vs seed.
1. Gojo v6→v7 (seed): hair white-mass/blue-shadow, blindfold band, anime face/jaw, crossed-finger domain hand, plain uniform, confined eye glow, body locked. Seed v6 scores (Capri inspection): hair 2, blindfold 1, face 2, hand 2, clothes 2, glow 2, body 4. v7 self-scores in gojo-3d/README-v7.md; Hamudi verdict pending = not yet improvement.
2. Reference portrait → 3D bust: rotation gate front/45/profile/back, nose protrusion, eye occlusion.
3. Hand topology crop: 5 digits, named cross/touch, joint plausibility at crop scale.
4. Blindfold state consistency: covered eyes = no glow through band; hair state matches.
5. Locked-region regression: fix hair without breaking approved body/silhouette.
6. Thumbnail silhouette read: identity masses at 168px.
Gate: >=4/6 pass critical binary questions, zero locked-region regressions.

Run 2026-12-19 proof phase: gate NOT MET (2 pass,1 partial,3 fail, locked regression yes). Mistake-focus gate is the one-defect fix; next visual task = retest.
