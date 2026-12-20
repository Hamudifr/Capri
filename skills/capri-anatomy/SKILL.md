---
name: capri-anatomy
description: "Figure anatomy: joints, hands/feet, pose physics. Use before generating or inspecting any figure."
license: own
metadata:
  cluster: design
  depth: router
  version: "2"
---
# Anatomy — smallest details (Hamudi directive 2026-12-19, reversed-feet failure)
## Core chain
Body is linked segments: pelvis→thigh (hip ball joint, rotates all directions)→knee (HINGE: bends backward only, shin goes behind thigh, never forward)→ankle (hinge+slight rotation)→foot (toes point same direction knee faces, sole opposite shin front). Shoulder ball→elbow hinge (forearm bends forward only)→wrist→hand (thumb on radial side: palm down = thumb toward midline; palm up = thumb outward).
## Foot rules (the failure)
- Toes point where knee points. If knee faces viewer, toes toward viewer/down-frame per perspective; if leg inverted (falling head-first, legs up), feet dorsiflex/plantarflex relative shin: pointed toes continue shin line, heels behind ankle.
- Sole faces opposite direction of shin front. Reversed foot = sole/toe direction contradicts knee — instant garbage tell.
- Left foot on left leg: big toe medial (inside), little toe lateral. Mirror check both feet.
- Boot follows foot: toe cap at toes, heel under ankle, never heel at toes.
## Hand rules
5 digits, thumb shorter/thicker, opposite fingers. Slim elegant (Part7) vs bulky fist (Part3) per design. Knuckles arc, fingers taper, joints bend one direction, no extra/missing digits, wrist connects forearm axis.
## Pose physics
Gravity: hair/cloth/harness fall toward ground unless motion; falling head-first = limbs trail upward, cloth streams opposite fall direction. Weight shifts pelvis, spine curves counterbalance. Foreshortening: nearer limb larger, joints overlap in depth order, no limb passes through torso.
## Proportions (heroic anime)
~7.5-8 heads, shoulders 2.5-3 head-widths, elbow at waist, wrist at hip, knee mid-leg, hand = face length, foot = forearm length.
## Inspection checklist (every figure render)
1 Count limbs/digits/feet. 2 Knee direction = toe direction? 3 Sole vs shin? 4 Elbow/knee hinge direction legal? 5 Thumb side correct per palm orientation? 6 Gravity/cloth consistent with pose? 7 Depth overlap order? 8 Head/neck/shoulder chain connected?
Fail any = named defect, fix that region only, regression-check neighbours.
## Pelvis-torso alignment (2026-12-19 waist-reversed failure)
Pelvis and ribcage are one chain via spine: pelvis front faces same general direction as chest front, twist max ~45° visible. Falling head-first: pelvis front faces viewer/down-frame same as chest, buttocks behind, belt/heart on front side, legs attach at hip sockets front-lateral. Waist reversed (pelvis flipped opposite torso) = impossible spine, instant tell. Inspection: trace chest front → abdomen → belt → pelvis front → thighs, all one continuous front surface.

## Provenance
Own-authored from Hamudi verdicts 2026-12-19 (reversed-feet, waist-reversed failures); standard anatomy hinge/chain facts, no copied text/code.
