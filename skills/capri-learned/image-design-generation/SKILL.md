---
name: image-design-generation
description: Use for image creation, image imagination, and design tasks — 3D renders, scenes/concept art, product shots, logos/brand marks, illustrations, and restyles. Generates from a text brief and iterates on feedback. Learned by doing across multiple domains; encodes prompt-craft rules and the no-vision verification constraint.
---

# image-design-generation

Use for any task to create, iterate on, or design images from a text brief —
3D renders, scenes/concept art, product shots, logos/brand marks, illustrations,
or restyles of an existing image. Covers image creation, image imagination, and
design direction.

## Hard constraint (learned by doing)

**I have no vision.** I can generate images but cannot visually inspect my own
output. Quality verification is therefore EXTERNAL: generate → get the user's
reaction → adjust the brief toward what they want. Never claim a render "looks
good" — only claim the prompt was faithfully executed. Report honestly what was
produced and what I cannot see.

## Workflow

1. **Classify the design domain** from the request, because it changes the
   prompt priorities:
   - *3D / product render* → shape, material, lighting, surface, background,
     render style (octane/ray-traced), camera angle, reflections.
   - *Scene / concept art* → subject, setting, atmosphere, lighting (volumetric,
     god rays, mood), color grade, composition, scale.
   - *Logo / brand mark* → emblem concept, style (flat vector, minimalist),
     palette, symmetry, what it should imply, background.
   - *Illustration* → subject, style, palette, composition, mood.
2. **Write a structured prompt** that names the subject, style, lighting,
   palette/color grading, composition, and technical qualifier (render style or
   medium). Specificity beats vagueness — fill each slot.
3. **Generate** with `generate_image`. For a first pass where the user is unsure
   of the direction, use `offer_options` to present 2 distinct candidates and let
   the user pick rather than guessing one direction.
4. **Iterate on feedback** — never regenerate blindly. Map the user's reaction
   to a specific prompt slot and change that slot: "too dark" → raise key light /
   open exposure; "composition off" → adjust camera/framing; "palette wrong" →
   name the target colors. One targeted change per iteration.
5. **Restyle/combine existing images** by passing their workspace paths in
   `images` (omit for text-to-image). For a chosen direction, pass the selected
   path to refine it ("make it darker").
6. **Verify externally and report honestly.** State that I produced the image and
   could not inspect it, and ask what to adjust. Do not fabricate a quality
   judgment.

## Prompt craft rules

- One standalone image per call. Never ask for a grid/collage/side-by-side inside
  one prompt — use `offer_options` for choices.
- Lead with the subject and style; append technical qualifiers last.
- Name concrete things (materials, light sources, colors) rather than abstract
  adjectives alone.
- Keep text out of images unless explicitly asked — generated text often glitches.
- For exact dimensions/measurements/CAD-precision, this skill is NOT the tool —
  flag that and suggest a precision tool instead of pretending to deliver it.
