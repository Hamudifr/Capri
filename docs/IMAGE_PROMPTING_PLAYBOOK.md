# Image Prompting Playbook

A distilled, reusable method for steering text-to-image generation. Built from
research into how diffusion models actually work. Apply this on every image
request — it is the "visualize in your mind, then translate" craft, formalized.

## 1. How the model actually works (the mechanics)

- **Diffusion from noise.** The model starts from pure noise and iteratively
  *denoises* (~20–50 steps) to reveal an image. It was trained by adding noise
  to millions of images and learning to reverse it.
- **Prompt → vectors.** A text encoder tokenizes your prompt and turns each
  token into a vector. The denoiser consults these via **cross-attention** at
  every step. Words are not "pasted on" — they steer each region's generation.
- **Token order matters.** Earlier tokens carry more attention weight, and
  prompts are truncated at a token limit (~75 for CLIP/SD1.5/SDXL; FLUX/T5
  handles more). **Lead with the subject.** A subject buried at the end is
  weakened or dropped.
- **Guidance scale (CFG).** The model predicts twice each step — toward your
  prompt, and away from your "avoid" list — and exaggerates the gap. Too high
  → oversaturated/harsh/warped; too low → drifts off-topic. Treat it as a
  fixed experimental variable, not something to fiddle by gut.
- **Seed = reproducibility.** Same prompt + same seed = same image. **Fix the
  seed and change ONE variable at a time** so you learn what each change does.
- **Negative prompt.** A second list the model steers AWAY from. Only a few
  specific, well-learned concepts steer reliably; a bloated list dilutes the
  steering and flattens the image.

## 2. The core method: the 5-layer prompt

Build the image in your mind, layer by layer, then translate each layer. Write
the five layers as separate lines in notes, join them only when generating. If
an image fails, you can immediately see which layer caused it.

| # | Layer | What it locks | Example (Gojo) |
|---|-------|---------------|-----------------|
| 1 | **Subject** | Who/what, key attributes, action | Satoru Gojo, white hair, blue eyes, white & blue jujutsu uniform |
| 2 | **Composition** | Framing, camera, pose | Bust portrait, centered, 3/4, looking at camera |
| 3 | **Style language** | The visual language — **2–3 anchors max** | Cel-shaded anime, clean lineart, flat color fields |
| 4 | **Environment/mood** | Setting + light direction | Plain background, top-left key light, hard rim |
| 5 | **Exclusions** | What must NOT appear | No photorealism, no soft glow, no painterly, no 3D |

**Order rule:** Subject first → Composition → Style → Environment/Lighting →
Quality/Exclusions last. Lead with what matters most.

## 3. The style block (reusable, lock it)

Build a **fixed style block** and paste it into every prompt of the same style,
changing only the subject. This is how you stay consistent instead of
reinventing the aesthetic each time. For anime/cel-shading:

> **Style block (anime / cel-shaded):**
> cel-shaded anime, clean thin ink line art, flat color fields, hard-edged
> shadow shapes, two-tone shading, limited palette, vivid saturated colors,
> anime key visual, 2D illustration

**Strong cel-shading vocabulary:** `cel-shaded`, `two-tone shading`, `flat
color fields`, `hard shadow edge`, `1-pixel ink line outline`, `limited
palette`, `clean lineart`, `anime key visual`, `graphic lighting`.

**Words that drag it toward the "AI/photoreal" look — strip them:**
`cinematic`, `masterpiece`, `highly detailed`, `dramatic lighting`, `realistic
skin`, `glossy`, `8K`, `volumetric`, `soft glow`, `bloom`, `painterly`,
`photorealistic`. In cel-shaded anime, "more polish" usually means more
gradients and less clarity — clarity beats polish.

## 4. Negative prompts

Keep it **short and targeted** — name only defects you actually observed. Every
term spends guidance budget.

- **General quality baseline:** blurry, out of focus, low resolution, jpeg
  artifacts, watermark, text, signature, cropped, tiling.
- **People/anatomy (portraits):** extra fingers, fused fingers, malformed
  hands, extra limbs, asymmetrical eyes, distorted face, waxy/plastic skin,
  over-smoothed.
- **To block realism when you want anime:** photorealistic, 3d render, cgi,
  soft glow, painterly, gradient-heavy, volumetric haze, realistic skin.

**Caveat:** some hosted/newer models ignore a dedicated negative field — on
those, fold exclusions into the main prompt in plain language
("...with no text and no watermark"). Check whether your model honors negatives
before leaning on them.

## 5. Prompt weighting

On models that support it (SD1.5/SDXL, AUTOMATIC1111/ComfyUI):

- `(word)` = ~1.1x, `((word))` = ~1.21x, `(word:1.3)` = exact 1.3x.
- `[word]` = ~0.9x to de-emphasize.
- Stay in **0.6–1.4**; beyond ~1.5 the image distorts around the term.
- Use weighting to rescue a detail the model keeps ignoring — **not on every
  word**. e.g. `(blue eyes:1.3), (white hair:1.2)`.
- **Not effective on:** Flux Schnell, SD 3.5, Qwen Image, and other
  natural-language models — for those, repeat/rephrase important elements
  naturally instead of using bracket syntax.

**Negation trap:** "a room without windows" often *produces* windows. Put
unwanted things in the negative prompt, not as a "without" phrase in the
positive.

## 6. Character consistency

For a recurring character, lock identity across generations:

1. **Generate an anchor image** — your best, most on-model portrait (clean,
   front-facing, minimal background). This is the reference point.
2. **Lock the character template** — a fixed subject sentence used verbatim in
   every prompt; only the scene/pose/outfit change.
3. **Reference-based generation** (if the tool supports it):
   - Midjourney: `--cref <url>` (character ref), `--cw` weight (40–70 keeps
     face while changing outfit; 80–100 locks full character), `--sref` for
     style, `--seed` for reproducibility.
   - Stable Diffusion: use the anchor as **img2img** at low **denoising
     strength 0.3–0.5** to preserve identity while the prompt changes pose/setting.
   - IP-Adapter / ControlNet `reference_only`: inject reference features; weight
     ~0.5–0.9 depending on how much freedom you want.
4. **Weight identity features** — `(white hair:1.2), (blue eyes:1.3)`.
5. **Consistent negative prompt** every time — inconsistent negatives cause
   feature drift.

**img2img denoising strength** (how much the prompt changes the input):
0.3–0.5 preserves identity, 0.6–0.75 major style transfer, 0.85–1.0 near-full
regeneration.

## 7. The iteration loop (how to actually improve)

1. **Fix the base:** subject + style block + negative + seed. Generate a batch
   (4–8) and judge the *set*, not single images.
2. **Change ONE layer at a time.** If you change pose, style, and lighting
   together, you learn nothing about which caused the change.
3. **Repair, don't regenerate.** If one hand/eye/prop is wrong, inpaint that
   region — regenerating the whole frame risks losing a good face.
4. **Refine the best candidate** at higher resolution with the same seed.
5. **Archive** the prompt, seed, refs, and model version for every approved
   image so you can reproduce or iterate.

## 8. Failure modes & fixes

| Symptom | Cause | Fix |
|---------|-------|-----|
| Muddy / generic / lifeless | Over-prompting (too many conflicting styles) | Cut the prompt by half; keep 2–3 style anchors |
| Too photoreal / "AI look" | Realism-trigger words present | Strip them; anchor hard on cel-shading vocabulary |
| Subject ignored | Subject buried late in prompt | Move subject to the very start |
| Style drifts between images | Style rewritten each time | Use a fixed style block, change only subject |
| Face/identity slips | No anchor / low identity weight | Anchor image + img2img low denoise + weight identity features |
| Artifacts / warping | Guidance too high, or weight >1.5 | Lower CFG; keep weights 0.6–1.4 |
| Hands/eyes broken | Model's known weak spots | Inpaint the region, don't regenerate all |

## 9. Ready-to-use template

```
[SUBJECT with key attributes], [ACTION/POSE], [COMPOSITION/framing],
[STYLE BLOCK], [ENVIRONMENT], [LIGHTING direction], [quality note]
```

**Gojo example (full method applied):**

```
Satoru Gojo from Jujutsu Kaisen, white hair with blue tint, sharp blue eyes,
calm confident expression, white and blue high-collared jujutsu uniform,
bust portrait, centered, 3/4, looking at camera,
cel-shaded anime, clean thin ink line art, flat color fields, hard-edged
shadow shapes, two-tone shading, limited palette, vivid saturated blue and
white, anime key visual, 2D illustration,
plain solid background, top-left key light with hard rim,
sharp focus, crisp lineart
```

Negative: `photorealistic, 3d render, cgi, soft glow, painterly, gradient-heavy,
volumetric haze, realistic skin, blurry, low quality, watermark, text, extra
fingers, distorted face, plastic skin`

---

# Part II — The Invented Method: a self-consistent style system

This is the evolved layer. The basic playbook steers a *fixed* model per
generation. This part is about **inventing a stable, repeatable visual
identity** — treating style not as ad-hoc keywords but as a maintained
*contract*. It combines what I learned about style training, encoders, and
validation into a method I can run with a plain text-to-image tool, and know
exactly what would upgrade it if a trainable model were available.

## 10. Two tiers of control (know the ceiling)

- **Tier 1 — Prompt-level (what I run now).** Steering a fixed model with
  structure, style blocks, negatives, weighting, seed, and iteration. Fully
  available; limited by the model's own range.
- **Tier 2 — Model-level (the training path).** A **LoRA / style model** baked
  from a curated dataset, activated by a trigger or the base model's own
  concept. This is how a *personal, consistent* style is truly "invented."
  I can't train one in this session, but I understand it well enough to
  (a) get maximum consistency from Tier 1, and (b) specify exactly what a
  Tier-2 style model would need.

**The boundary is honest:** prompting can approximate a style; training can
*own* one. Knowing which tier you're in tells you how far you can push.

## 11. The style contract (invent the identity as a written spec)

Don't describe style by scattered keywords. Write a **style contract** — an
explicit spec of the visual identity, kept constant. This is the single most
important "invention" step: it turns a vibe into a repeatable system.

A style contract pins down:
- **Line work:** weight, continuity, taper, edge softness (e.g. "thin uniform
  ink outlines, 1px, tapered").
- **Shading:** method and tone steps (e.g. "two-tone cel, hard shadow edge,
  no gradient").
- **Highlights:** behavior on hair, skin, fabric, metal.
- **Color:** palette family, saturation, contrast, value grouping.
- **Background:** treatment and detail level.
- **Proportion/construction:** face/eye construction, hair-as-grouped-shapes.

**Rule — caption the content, never the style.** When building a style
dataset (or a prompt series), describe *what is in the image* (subject, pose,
outfit, light), and let the style be learned/applied *implicitly* from the
contract. Describing the style in captions makes the model bind style to
specific words instead of learning the aesthetic — it memorizes keywords, not
the look.

## 12. The constant style tail

Bind the style as **one coherent concept**, not scattered fragments. In a
prompt series, keep a **byte-identical style tail** at the end that never
changes; only the subject half varies. The constant tail is what makes a style
generalize instead of memorizing individual frames. (This mirrors how trained
style LoRAs carry a constant style phrase in every caption.)

> **Style tail (anime / cel):**
> `cel-shaded anime, clean thin ink line art, flat color fields, hard-edged
> shadow shapes, two-tone shading, limited palette, vivid saturated colors,
> anime key visual, 2D illustration`

## 13. Encoder-aware prompting (match the format to the reader)

Different text encoders parse differently — write for the one your model uses.
This is a real, learnable lever:

- **CLIP (SD 1.5, SDXL, parts of SDXL):** trained on short captions →
  **bag-of-words / keyword tags.** Weak at relations, counting, negation.
  77-token limit — **front-load** critical content in the first ~30 tokens.
  Use comma-separated tags: `red dress, soft window light, kitchen, photoreal`.
  Skip filler words (`the`, `a`, `very`) — they waste tokens.
- **T5 (Flux, SD3, Imagen):** a general language model → **prose sentences.**
  Handles relations, compound logic, long prompts (256+ tokens). Write
  naturally: "A woman in a red dress holding a coffee mug stands by a sunlit
  window."
- **LLM-based / multimodal (newer DiT models):** reads text+image together →
  prompting feels like giving **instructions**, not describing.
- **Dual encoders (SDXL = two CLIPs; Flux = CLIP-L + T5-XXL):** style matching
  from one, sentence structure from the other.

**Practical rule:** if a keyword-tag prompt works on one model but not another,
it's an encoder mismatch — rephrase as sentences for T5/LLM models, back to
tags for CLIP.

## 14. Cross-attention: why one word changes the whole frame

In cross-attention, image regions (queries) attend to text tokens (keys/
values) at *every* step, at multiple scales: **deep layers** capture high-level
semantics/composition; **shallow layers** capture fine style/texture. Nothing
in the mechanism assigns a token to a specific place — so a single style word
can reshape the entire frame, and composition words steer the deep structure.
This is *why* the style block and the subject placement matter so much: they
compete for the same attention budget across the whole canvas.

## 15. The validation grid (how to prove a style is really yours)

When iterating toward a consistent identity, test against a **four-class
grid** so you don't fool yourself with one lucky image:

1. **Style recall** — content similar to your references; confirms the look
   is learnable/steerable.
2. **Subject transfer** — a *new* subject/scene not in your references;
   confirms the style generalizes (not memorized).
3. **Composition stress** — wide shots, groups, strong perspective, off-center
   crops; confirms the style survives layout stress.
4. **Palette stress** — monochrome, cool night, high-key pastel, earthy;
   confirms the style isn't locked to one palette.

Render each at **adapter/weight levels** (or style-block strengths) and
compare. Watch for **leakage**: if the style keeps summoning the same face,
outfit, framing, or palette, the style has over-learned a fixed subject —
re-balance the dataset/prompts so the contract holds steady while content
varies.

## 16. The full invented workflow

1. **Write the style contract** (line, shading, color, background) — the
   identity you're inventing.
2. **Lock the constant style tail** — never change it within a series.
3. **Build a character anchor** — one best, on-model portrait as the identity
   reference (front-facing, clean background).
4. **Fix the base** — subject template + style tail + negative + seed.
5. **Validate on the grid** — recall / transfer / composition / palette.
6. **Change one variable at a time**, fixed seed, judge the set not the single.
7. **Repair by inpaint**, don't regenerate all.
8. **Archive** prompt + seed + contract + refs for reproducibility.
9. **Upgrade path:** if a trainable model is ever available, distill the
   contract into a style LoRA (curated, captioned-by-content dataset; trigger
   or implicit activation; validate the same grid) — Tier 1 becomes Tier 2.

## 17. Invented principles (my distilled rules)

- **Style is a contract, not a keyword list.** Write it down; keep it constant.
- **Caption content, not style.** Let the aesthetic be implicit.
- **One style anchor, one subject, one direction.** Conflicting styles average
  into mush — commit to one.
- **Lead with the subject; trail with the style tail.** Attention and token
  limits reward this order.
- **Match the prompt format to the encoder** (tags for CLIP, prose for T5/LLM).
- **A short targeted negative beats a wall.** Every negative term spends
  guidance budget.
- **Clarity beats polish** in cel-shaded work — more "polish" often means more
  gradients and less readability.
- **Prove it on the grid, not on one lucky frame.**
- **Know your tier.** Prompting approximates a style; training owns one.

## 18. Reference-driven style matching (the biggest lever for 1:1 fidelity)

This is the evolution the reference examples point to. When you have real
target images, the method shifts from "describe a style from keywords" to
"match a style from evidence." Reference images carry far more information
than any prompt — exact line weight, shadow shapes, color relationships, eye
construction, hair grouping, palette — so leaning on them beats guessing.

**The reference contract — extract, don't guess.** For each reference, pull
out observable, *verifiable* traits and pin them into the style contract:
- **Line:** thickness, continuity, taper, whether outlines are present or
  soft/absent.
- **Shading:** tone-step count, shadow edge hardness, where shadows land.
- **Color:** the actual hues, their saturation, and how they relate (complements
  vs. analogues).
- **Construction:** eye size/construction, hair as grouped shapes vs. strands,
  proportion/chibi vs. adult.
- **Background:** detail level, gradient vs. flat, subject isolation.

**Two matching modes:**
1. **Reference-in-prompt (most accessible).** Pass the image as an input
   (img2img / image-to-image or a reference-image feature) at **low denoise
   (0.3–0.5)** so identity + style carry over, then refine the prompt with the
   extracted contract. This is the single highest-leverage move for 1:1 fidelity.
2. **Reference-as-anchor (consistency).** Use the best reference as the
   character/style anchor; regenerate with controlled variation via img2img or
   reference-weight, keeping the contract constant.

**If vision isn't available** (you can't see the pixels), you can still learn
from references by: (a) asking for a short written description of the
distinguishing traits, (b) running the reference through a tool that reports
palette/edge statistics, or (c) matching against known art-style lineage
(e.g. the specific studio's key-visual conventions) from documented
knowledge. **Never fabricate a description of an image you can't see** — that
corrupts the contract instead of building it.

**The matching loop:** reference → extract contract → build prompt + low-denoise
img2img → output → **compare against the reference side-by-side** → adjust the
contract by the *difference you can actually see* → repeat. Compare each output
to the reference directly; the gap between them is the exact error to fix, and
it should drive the next single-variable change.

## 19. The evolved workflow (reference-driven)

1. **Collect references** of the target style (2–5 ideally, varied).
2. **Extract the reference contract** — pin observable traits into the style
   contract; write it down.
3. **Lock the constant style tail** derived from the contract.
4. **Run img2img at low denoise (0.3–0.5)** with a reference image + the
   contract prompt; this is the fidelity move.
5. **Compare output to reference side-by-side**; identify the visible gap.
6. **Change one contract variable at a time** (e.g. only the shadow edge, or
   only the palette) to close that specific gap.
7. **Validate on the grid** (recall / transfer / composition / palette) to
   confirm the style holds when content varies.
8. **Archive** prompt + seed + denoise + contract + refs.
9. **Upgrade to a style LoRA** if a trainable model is available — the
   reference set *is* the training data for Tier 2.

**The key shift:** with references, you stop *inventing* a style from nothing and
start *matching* a specific one. The reference is the ground truth; the contract
is your working hypothesis; the side-by-side comparison is how you correct it.
