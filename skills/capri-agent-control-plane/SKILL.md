---
name: capri-agent-control-plane
description: "Control coding agents from any device, remote sessions and approvals. Use remote agent operation."
license: MIT
metadata:
  cluster: agent
  depth: router
  version: "2"
---
# capri-agent-control-plane
**When:** operating coding agents remotely/from any device — sessions, approvals, status — for Hamudi's Capri work.
**Workflow:** 1) Sessions resumable across devices with visible state: running/blocked/done, current claim, last evidence. 2) Approvals explicit and scoped: consequential/external actions pause for Hamudi, ordinary in-task work proceeds. 3) Host owns credentials; remote surface least-privilege, authenticated, revocable. 4) Audit every action: who/what/when/result in ledger, replayable.
**Gates/evidence:** session state verified live before acting on it; approval records match executed action; no silent privilege escalation.
**Anti-patterns:** remote shell with full credentials; approval fatigue via trivial prompts; state shown from stale snapshot as live.
**Capri:** registry claims + ledger envelopes are the control plane's truth; token economy via status summaries, not transcript dumps; paid hosting without approval held.
**Done when:** session state, approvals, and audit trail agree; revocation path tested or waived.
**Failure modes:** stale session state acted on as live (verify heartbeat/claim lease first); approval scope creep — an approval for one action reused for a different one (bind approval to exact action+target, expire it); remote surface becomes credential store (host-only secrets, revocable tokens); two operators drive one session (single-writer claim, others read-only).
**Eval fixture:** given a session list with one stale heartbeat, one expired approval, one live blocked session — pass if only the blocked session is surfaced for Hamudi decision, stale marked unverified, expired approval not reused; fail if any action executes on stale/expired state.
**Stop rule:** if session state cannot be verified live, stop and report unverified — never act on snapshot state for consequential actions.
**DE triggers:** agenten fernsteuern, sitzung status, genehmigung ausstehend, remote agent, vom handy steuern, sitzung fortsetzen.

Provenance: adapted pattern from pingdotgg/t3code, MIT, https://github.com/pingdotgg/t3code. Installed 2026-12-19 from GitHub Trending monthly, rewritten for Capri/Hamudi, no copied text.
