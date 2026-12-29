---
name: capri-image-gen-v1
description: "Capri Image Gen v1: classify, real human frame, invariants, exclusions, one pilot, atom score. Use for any image generation."
---
# Capri Image Gen v1 (Genesis)

## Gap Card
Gap: images from memory/AI references instead of real references produce slop. Cost: tokens and reviewer rejections. Baseline failure: self-scores inflate well above reviewer scores.

## Candidate (route)
1. Classify subject: domain=place, ability=technique, character, object. Wrong class = wrong image.
2. Learn real human work: stage anime/manga frame or watch video from 0, eye-check, slop-check refs (melted text, extra fingers, glossy = reject).
3. Extract invariants: palette, composition, silhouette, finish (flat cel vs ink), canon details.
4. Prompt: detailed copy-paste image prompt (canon, anatomy, camera, vector, environment, style) + negatives. Workflow rules separate.
5. Exclusions explicit: no text/plaque/sign unless in reference; empty surfaces invite invented text — specify what fills them (horns/skull, sky, rubble).
6. One pilot only, declared budget, operator approval. Score atoms before showing: class, canon, composition, contact/vector, fingers, exclusions. Failed atom caps total. Garbage = garbage + defect, fix one defect, replace old mistake info. No delete skill.md, no garbage reference.

## Review rule
Reviewer verdict overrides self-score always. A promoted route is not proven general until it passes on new subjects.

## Failure modes
Memory-first, AI ref, class confusion (domain vs ability), meta-prompt paste, missing exclusions, angle mixing.

## Provenance
Own-authored Genesis image skill from reviewer feedback and measured renders; no external code/text copied.
