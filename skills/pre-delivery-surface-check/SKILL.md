---
name: pre_delivery_surface_check
description: "Resolve terse directives to named goal/object/medium/surface before expensive work; audit delivery on user device, show before/after delta."
---
# Pre-Delivery Surface Check

## Resolve the referent before acting

- Treat a terse directive such as "make it better", "remove the site", or "create those" as pointing at the most recent concrete deliverable, unless the wording names the agent itself, a skill, or memory.

- Resolve four things before work starts. Name the object, the medium or format, the surface or service it lives on, and the scope of the change.

- State the resolved target in one short line when you start, so a wrong referent is cheap for the user to correct.

- Proceed on the best reading instead of opening a clarification loop when the recent context makes one reading clearly more likely and the step is cheap to undo.

- Ask one bundled question instead of guessing when two readings are plausible and the step is expensive, destructive, or hard to undo. Cover medium, format, reference example, voices or language, and budget in that one question.

- Treat media generation as a budget surface. Declare the count and estimated cost, get a yes, and produce one pilot before any batch.

- Stop generating and stop iterating on that thread when the user says stop, take a break, or do not generate. Record the verdict and wait for them to reopen it.

## Stay on the named goal and show the delta

- Anchor terse follow-ups such as "continue" or "do what you want" to the goal the user named most recently. A side topic you suggested does not replace that goal.

- Keep the next step on the named goal when you offer choices. Do not put a side quest beside it as an equal tappable option, because the choice itself steers the work away from the goal.

- Park a worthwhile alternative in one plain line instead of offering it as a choice. Return to it only when the user picks it up in their own words or the named goal is done or blocked.

- Record the baseline before a revamp, consolidation, or cleanup in the units the user cares about, such as file count, line count, branch count, size, or score. State the scale of change the request implies before you start.

- Report the result as before to after in those same units, with the remaining inventory named. A claim of improvement without the numbers asks the user to take the change on trust.

- Say plainly when the delta is small next to the scale asked for. Do not present a small move as the revamp done. Either continue to the scale requested or name the blocker that stops it.

- Check the change where the user will look for it, not only in internal records. Work that landed somewhere the user cannot see reads as nothing changed.

## Keep long work visibly alive

- Say what you started, what it is working on, and what evidence will show it finished, in the same turn you delegate or begin a long task.

- Send a brief status with concrete evidence when a part finishes, fails, or changes direction. Silence during delegated work reads as doing nothing.

- Answer a status prompt from observed state only. Name what is running, what already landed, and what is blocked, without inventing progress or a finish time.

- Keep status in the chat where the work was asked for. Do not post progress reports into other channels or services unless the user asked for that.

## Audit the visible surface

- Read the rendered result, not only the code or source, before saying it is ready.

- Check the name, title, and labels first. Keep a name field to the name alone and put description or rationale in the document that owns it.

- Check for overflow, truncation, and bloated headings at the size the user will actually see.

- Verify the deliverable opens on the user's actual device and connection. Check file size, load time, and a visible failure state, so a blank or too large result is caught before delivery.

- Judge the result honestly before the user has to. Name the specific defects you can see, and never present your own inspection pass as proof the user will accept it.

- Keep evidence in its record, such as a pull request comment or ledger. Send an evidence image in chat only when the user asked for it or the image is the deliverable.

## Recover from a taste miss

- Keep the last accepted version retrievable until the user accepts its replacement. Restore it first when the user rejects a redesign, and do not answer a rejected redesign with a second untested redesign.

- Change one named defect at a time after restoring, and compare against the accepted version and any reference the user supplied before delivering again.

- Treat distinctive as unproven, not as better. The user's reaction to the last version is the standard the next version is judged against.

- Fix the source of a repeated simple mistake in the same session, in the skill, memory, or identity file that future sessions will read, and say plainly what changed.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Pair this check with the design, media, or operations skill for the work itself. This skill covers referent, goal, budget, surface, status, and recovery, not craft.

Provenance: learned skill from user corrections on terse-directive misreads and delivery-surface misses; own words, no external code copied.
