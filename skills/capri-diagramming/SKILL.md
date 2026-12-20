---
name: capri-diagramming
description: "Interactive architecture diagrams and PR walkthroughs from idea, plan or codebase. Use visualizing systems."
license: Apache-2.0
metadata:
  cluster: design
  depth: router
  version: "2"
---
# capri-diagramming
**When:** explaining architecture, state, dependencies, gates, or a PR/system to Hamudi or another Capri.
**Workflow:** 1) Diagram real structure: components, edges with meaning (calls, owns, gates, data flow), state machines, blockers. 2) One-page answer first — the decision-relevant view — drill-down second. 3) Label snapshot vs live, date it, cite sources for nodes/edges. 4) Render and visually verify: no overlapping labels, direction unambiguous, legend where symbols aren't obvious.
**Gates/evidence:** every element is fact, decision, or blocker traceable to code/docs; stale diagrams invalidated, not silently edited.
**Anti-patterns:** decorative boxes-and-arrows; diagramming aspirations as current state; density that hides the answer.
**Capri:** claim/ledger link diagram id, not copies; token economy — diagram replaces long prose only when it truly compresses; Hamudi taste: specific, evidence-dense.
**Done when:** rendered diagram verified visually; a reader can answer the question from page one.
**Failure modes:** stale snapshot presented as live; edges without meaning (unlabeled arrows); density hiding the decision; rendering never visually checked (overlap/clipping shipped).
**Eval fixture:** diagram a 5-component system with one gate edge; pass = reader answers 'what blocks X?' from page one, every node traceable to a source, render inspected; fail = unlabeled edges or unverified render.
**Stop rule:** if prose bullet list answers faster, do not diagram; one revision max for layout, then simplify content.
**DE triggers:** zeichne diagramm, architektur bild, abhaengigkeiten zeigen, ablauf darstellen, system uebersicht.
Provenance: adapted pattern from tt-a1i/archify, Apache-2.0, https://github.com/tt-a1i/archify. Installed 2026-12-19 from GitHub Trending weekly, rewritten for Capri/Hamudi, no copied text.
