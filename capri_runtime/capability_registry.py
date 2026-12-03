"""Capability registry — a self-describing catalog of the runtime stack.

As the Agent Intelligence stack grows, it needs to be able to **describe
itself**: which capabilities exist, what each does, which Notion skill or
Roadmap item it implements, and its maturity. This module provides a
bounded, deterministic registry that the agent (or a consumer) can query to
introspect the stack — and which composes with the provenance layer, since
every registered capability carries a provenance note.

A :class:`Capability` records: name, module, domain, the skill/roadmap item
it implements, a one-line description, its maturity, and a provenance
digest. :class:`CapabilityRegistry` holds a bounded set and supports lookup
by name, domain, or skill, plus a stable summary of the whole stack.

Deterministic, offline, stdlib-only. It describes the stack; it does not
execute capabilities (execution is the pipeline/swarm's job).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass

from capri_core.validation import contains_surrogate


class CapabilityRegistryError(ValueError):
    """Registry input violates the bounded contract."""


_MAX_CAPABILITIES = 400
_MAX_NAME = 128
_MAX_MODULE = 128
_MAX_DOMAIN = 32
_MAX_SKILL = 64
_MAX_DESCRIPTION = 500


def _text(value: object, field_name: str, maximum: int, *, empty: bool = False) -> str:
    if type(value) is not str or len(value) > maximum or (
        not empty and not value.strip()
    ):
        raise CapabilityRegistryError(f"{field_name} is invalid")
    if contains_surrogate(value):
        raise CapabilityRegistryError(f"{field_name} contains invalid Unicode")
    return value


_MATURITIES = frozenset({"source-backed", "locally-tested", "workspace-verified"})


@dataclass(frozen=True, slots=True)
class Capability:
    """One registered runtime capability."""

    name: str
    module: str
    domain: str
    implements: str
    description: str
    maturity: str
    provenance: str = ""

    def __post_init__(self) -> None:
        _text(self.name, "name", _MAX_NAME)
        _text(self.module, "module", _MAX_MODULE)
        _text(self.domain, "domain", _MAX_DOMAIN)
        _text(self.implements, "implements", _MAX_SKILL, empty=True)
        _text(self.description, "description", _MAX_DESCRIPTION)
        if self.maturity not in _MATURITIES:
            raise CapabilityRegistryError("maturity is unsupported")
        _text(self.provenance, "provenance", 256, empty=True)

    @property
    def digest(self) -> str:
        """A stable digest binding this capability's description."""
        blob = f"{self.name}|{self.module}|{self.implements}|{self.description}".encode(
            "utf-8", "surrogatepass")
        return hashlib.sha256(blob).hexdigest()[:16]


class CapabilityRegistry:
    """A bounded, queryable catalog of runtime capabilities."""

    def __init__(self, capabilities=()) -> None:
        self._caps: dict[str, Capability] = {}
        for cap in capabilities:
            self.register(cap)

    def register(self, capability: Capability) -> Capability:
        if type(capability) is not Capability:
            raise CapabilityRegistryError("capability must be a Capability")
        if len(self._caps) >= _MAX_CAPABILITIES:
            raise CapabilityRegistryError("registry reached the capability limit")
        self._caps[capability.name] = capability
        return capability

    @property
    def size(self) -> int:
        return len(self._caps)

    def get(self, name: str) -> Capability:
        if type(name) is not str or name not in self._caps:
            raise CapabilityRegistryError("unknown capability")
        return self._caps[name]

    def has(self, name: str) -> bool:
        return name in self._caps

    def by_domain(self, domain: str) -> tuple[Capability, ...]:
        if type(domain) is not str or not domain.strip():
            raise CapabilityRegistryError("domain must be a non-empty string")
        return tuple(c for c in self._caps.values() if c.domain == domain)

    def by_skill(self, implements: str) -> tuple[Capability, ...]:
        if type(implements) is not str or not implements.strip():
            raise CapabilityRegistryError("implements must be a non-empty string")
        return tuple(c for c in self._caps.values() if c.implements == implements)

    def all(self) -> tuple[Capability, ...]:
        return tuple(self._caps.values())

    def summary(self) -> dict:
        """A stable summary of the whole registered stack."""
        domains = sorted({c.domain for c in self._caps.values()})
        skills = sorted({c.implements for c in self._caps.values() if c.implements})
        return {
            "capabilities": len(self._caps),
            "domains": domains,
            "skills_implemented": skills,
            "maturity": {
                m: sum(1 for c in self._caps.values() if c.maturity == m)
                for m in sorted({c.maturity for c in self._caps.values()})
            },
        }


def default_registry() -> CapabilityRegistry:
    """Build the registry populated with the current Capri capability stack.

    This is the self-description of the runtime as of this build. Each entry
    records what the capability is, which Notion skill or Roadmap item it
    implements, and its maturity.
    """
    reg = CapabilityRegistry()
    entries = [
        (".NET Patterns", "dotnet_patterns", "Engineering", "—",
         ".NET patterns core: classifies a concern into a pattern area (data models/immutability, dependency injection, async/await, configuration, result pattern, repository/EF Core, middleware, minimal APIs), selects the recommended technique, detects documented anti-patterns (async void, blocking on async, swallowed exceptions, new in constructors, public fields, dynamic in logic, mutable static state, string.Format in loops), and renders a deterministic review.", "workspace-verified"),
        ("Fact Extraction", "fact_extraction", "Knowledge", "—",
         "Extract durable facts from text and structured data, fail-closed.", "workspace-verified"),
        ("Fact Consolidation", "fact_consolidation", "Knowledge", "—",
         "Consolidate facts into a knowledge graph of neurons and synapses.", "workspace-verified"),
        ("Proof Verification", "proof", "Knowledge", "—",
         "Verify claims against the fact foundation with evidence-backed verdicts.", "workspace-verified"),
        ("Self-Consistency Verification", "self_consistency", "Knowledge", "—",
         "Run multiple independent verification passes and take a majority vote, so one unlucky path cannot let an unsound claim through.", "workspace-verified"),
        ("Diversity-of-Thought Consensus", "diversity_consensus", "Knowledge", "—",
         "Aggregate distinct verifiers with a diversity-aware confidence: broad independent agreement is more robust than one perspective repeated.", "workspace-verified"),
        ("Reflection Memory", "reflection_memory", "Knowledge", "—",
         "Bounded episodic memory of verbal self-critiques from failed verifications, so the loop learns why a step failed, not just that it did.", "workspace-verified"),
        ("Durable Reflection Store", "durable_reflection_store", "Knowledge", "—",
         "SQLite-backed reflection store so the fleet's learned failure lessons persist across restarts, matching the durable skill ledger.", "workspace-verified"),
        ("C# Testing Patterns", "csharp_testing_patterns", "Engineering", "—",
         "C#/.NET testing patterns core: classifies a concern into a testing area (Arrange-Act-Assert, parameterized tests, mocking, integration tests, test data builders, test organization), selects the recommended technique, detects documented anti-patterns (testing implementation details, shared mutable state, Thread.Sleep in async, ignoring CancellationToken, over-mocking, brittle assertions), and renders a deterministic review.", "workspace-verified"),
        ("C++ Testing Patterns", "cpp_testing_patterns", "Engineering", "—",
         "C++ testing patterns core: classifies a concern into a testing area (TDD workflow, fixtures, mocks vs fakes, CTest discovery, coverage, sanitizers), selects the recommended technique, detects documented anti-patterns (real time/network deps, sleeps for sync, fixed temp paths, over-mocking value objects, brittle log matching, non-deterministic seeds), and renders a deterministic review.", "workspace-verified"),
        ("ClickHouse Patterns", "clickhouse_patterns", "Engineering", "—",
         "ClickHouse analytics patterns core: classifies a concern into a pattern area (table design, query optimization, data insertion, materialized views, performance monitoring, analytics queries, data pipelines), selects the recommended technique, detects documented anti-patterns (select-all, non-indexed filters, individual inserts in a loop, FINAL usage, too many joins, non-time partition key), and renders a deterministic review.", "workspace-verified"),
        ("Cisco IOS Patterns", "cisco_ios_patterns", "Engineering", "—",
         "Cisco IOS / IOS-XE review patterns core: classifies a concern into a review area (mode reference, read-only collection, wildcard masks, ACL placement, interface hygiene, change-window verification), selects the recommended safe practice, detects documented anti-patterns (save before validation, subnet mask used as a wildcard, wrong ACL direction, disabling protections to troubleshoot, pasting full configs unsanitized), and renders a deterministic review.", "workspace-verified"),
        ("Compose Multiplatform Patterns", "compose_multiplatform_patterns", "Engineering", "—",
         "Compose Multiplatform / Jetpack Compose patterns core: classifies a concern into a pattern area (state management, navigation, composable design, platform-specific UI, performance, theming), selects the recommended technique, detects documented anti-patterns (mutableStateOf in a ViewModel, NavController passed into a composable, heavy computation in a composable, LaunchedEffect(Unit) as a ViewModel-init substitute, unstable objects in parameters), and renders a deterministic review.", "workspace-verified"),
        ("Conformal Calibration", "conformal_calibration", "Knowledge", "—",
         "Distribution-free risk-controlled trust: calibrate on verdict outcomes so a heuristic confidence score carries a finite-sample false-trust guarantee instead of being blindly trusted.", "workspace-verified"),
        ("EVM Token Decimals", "evm_token_decimals", "Infrastructure", "—",
         "EVM token decimal-mismatch guard: exact integer WAD (18-decimal) normalization, cross-precision scaling, exact Decimal human values, and a deterministic runtime-vs-fallback decimals decision so balances, prices, and transfer amounts are never off by orders of magnitude.", "workspace-verified"),
        ("Dart/Flutter Patterns", "dart_flutter_patterns", "Engineering", "—",
         "Dart/Flutter patterns core: classifies a concern into a pattern area (null safety, immutable state, async composition, widget architecture, state management, navigation, networking, error handling, testing), selects the recommended technique, detects documented anti-patterns (bang operator, late overuse, BuildContext after await, widget-as-private-method, unscoped rebuilds), and renders a deterministic review.", "workspace-verified"),
        ("Database Migrations", "database_migrations", "Infrastructure", "—",
         "Safe reversible migration core: classifies migration statements DDL/DML/mixed (schema and data never mixed in one migration), evaluates the pre-apply safety checklist with pass/warn/fail findings, plans the expand-contract zero-downtime phases, detects documented anti-patterns, and renders the migration plan report.", "workspace-verified"),
        ("Evidence Obligations", "evidence_obligations", "Knowledge", "—",
         "Fail-closed evidence obligations on verification claims: a claim must discharge its MUST obligations to be accepted, and a WORLD obligation needs an independent world-check, so an agent cannot settle world-grounding with its own record.", "workspace-verified"),
        ("Deterministic Plan Acceptance", "plan_acceptance", "Agents", "—",
         "Verification-gated plan acceptance: a plan is accepted only when deterministic hard-constraint checks (resources, predicates, capabilities, temporal budget, structure) pass, with an auditable provenance certificate - never on similarity.", "workspace-verified"),
        ("Reflection Retrieval Index", "reflection_index", "Knowledge", "—",
         "Relevance-ranked retrieval over failure lessons (Voyager-style skill-library indexing): rank the reflection store by capability, agent, and text similarity so a new task retrieves the most applicable prior lessons instead of starting cold.", "workspace-verified"),
        ("Rails Patterns", "rails_patterns", "Engineering", "—",
         "Ruby on Rails framework patterns core: classifies a concern into a pattern area (directory contract, skinny controllers, service objects, form objects, query objects, ActiveRecord idioms, background jobs, views/Hotwire), selects the recommended technique, detects documented anti-patterns (god controllers, fat models, callback chains, nested attributes for complex forms, default scopes, DB-concept models, JS before Hotwire), and renders a deterministic review.", "workspace-verified"),
        ("React Native Patterns", "react_native_patterns", "Engineering", "—",
         "React Native/Expo patterns core: classifies a concern into a pattern area (navigation, state separation, data fetching, lists, styling, native APIs, secure storage, forms), selects the recommended technique, detects documented anti-patterns (unvirtualized lists, server state copied into a client store, tokens in AsyncStorage, unvalidated route params, inline style on hot paths, secrets in the bundle), and renders a deterministic review.", "workspace-verified"),
        ("React Performance Patterns", "react_performance_patterns", "Engineering", "—",
         "React/Next.js performance patterns core: classifies a concern into a priority category (waterfalls, bundle size, server-side, client fetching, re-render, rendering, JS micro-perf, advanced), selects the recommended technique, detects documented anti-patterns (sequential await waterfalls, barrel imports, mutable module-level state, components defined inside components, non-primitive effect deps, && conditional that renders zero), and renders a deterministic review.", "workspace-verified"),
        ("React Patterns", "react_patterns", "Engineering", "—",
         "React 18/19 patterns core: classifies a concern into a pattern area (render purity, hooks discipline, state location, server/client components, Suspense/error boundaries, forms, data fetching, composition, performance, accessibility, routing), selects the recommended technique, detects documented anti-patterns (derived state in useEffect, side effects in render, conditional hooks, useEffect+fetch, unjustified React.memo, index keys), and renders a deterministic review.", "workspace-verified"),
        ("Redis Patterns", "redis_patterns", "Infrastructure", "Infrastructure & operations",
         "Redis patterns core: selects the data structure for a use case, the cache strategy (cache-aside vs write-through), the rate-limit algorithm (fixed vs sliding window), and the eviction policy; validates key naming conventions, suggests TTLs, detects documented anti-patterns, and composes a deterministic Redis usage plan.", "workspace-verified"),
        ("Repo Scan", "repo_scan", "Agents", "Audit & analysis",
         "Cross-stack repo surface scan: classifies every file as project code, embedded third-party, or build artifact, detects bundled libraries (FFmpeg, Boost, OpenSSL, etc.) with version extraction from directory/header/license markers, scores each module into a four-level verdict (Core Asset / Extract & Merge / Rebuild / Deprecate), and produces a concise summary with structural risks.", "workspace-verified"),
        ("Research Ops", "research_ops", "Agents", "Research & discovery",
         "Evidence-first current-state research workflow core: classifies the ask into a lane (factual / comparison / enrichment / monitoring), normalizes supplied material into already-evidenced facts, needs-verification items, and open questions, labels each claim with its evidence boundary, picks the lightest useful evidence path per lane, decides whether a recurring question should become a monitor, and verifies the report.", "workspace-verified"),
        ("Rules Distill", "rules_distill", "Knowledge", "Knowledge management",
         "Rules distillation core: validates cross-cutting skill principles against four extraction criteria (2+ skills, actionable do/don't form, clear violation risk, not already in rules), assigns a six-verdict disposition (Append / Revise / New Section / New File / Already Covered / Too Specific), dedups and cross-batch merges candidates with a 2+ skills re-check on combined evidence, derives kebab-case IDs, and renders the summary report.", "workspace-verified"),
        ("Runtime Plan Acceptance Gate", "fleet_coordination", "Agents", "—",
         "Plan acceptance as a runtime dispatch guard: when a plan_gate is supplied, FleetCoordinator admits a goal only when its plan passes deterministic hard-constraint checks; a rejected plan is fail-closed (BLOCKED, no step dispatched), so an unacceptable plan never executes at runtime.", "workspace-verified"),
        ("Python Testing Patterns", "python_testing_patterns", "Engineering", "—",
         "Python testing patterns core: classifies a concern into a testing area (TDD workflow, fixtures, parametrization, mocking, markers, coverage), selects the recommended technique, detects documented anti-patterns (testing implementation details, shared mutable state, sleeps for sync, real time/network deps, over-mocking, brittle assertions), and renders a deterministic review.", "workspace-verified"),
        ("Python Patterns", "python_patterns", "Agents", "Quality & testing",
         "Python development patterns core: classifies a concern or code snippet into a pattern area (exceptions/EAFP, context managers, comprehensions/generators, typing, dataclasses, concurrency, package organization, memory, readability), recommends the idiomatic pattern per area, detects documented anti-patterns (mutable default args, type() checks, == None, star imports, bare except), and produces a deterministic code review report.", "workspace-verified"),
        ("PyTorch Patterns", "pytorch_patterns", "Engineering", "—",
         "PyTorch deep learning patterns core: classifies a concern into a pattern area (device management, reproducibility, model architecture, training loop, data pipeline, checkpointing, performance optimization), selects the recommended technique, detects documented anti-patterns (hardcoded device, missing eval mode, in-place ops breaking autograd, moving the model in the loop, .item() before backward, saving the entire model), and renders a deterministic review.", "workspace-verified"),
        ("Go Testing Patterns", "golang_testing_patterns", "Engineering", "—",
         "Go testing patterns core: classifies a concern into a testing area (TDD workflow, table-driven tests, subtests, test helpers, golden files, mocking, benchmarks/fuzzing), selects the recommended technique, detects documented anti-patterns (real time/network deps, sleeps for sync, shared state, testing implementation details, brittle assertions, non-deterministic seeds), and renders a deterministic review.", "workspace-verified"),
        ("Golang Patterns", "golang_patterns", "Agents", "Quality & testing",
         "Go development patterns core: classifies a concern or code snippet into a pattern area (errors, concurrency, interfaces, package organization, structs, memory, readability), recommends the idiomatic pattern per area, detects documented anti-patterns (naked returns, panic for control flow, context in struct, mixed value/pointer receivers), and produces a deterministic code review report.", "workspace-verified"),
        ("Rust Patterns", "rust_patterns", "Agents", "Quality & testing",
         "Rust development patterns core: classifies a concern or code snippet into a pattern area (ownership, error handling, enums, traits, concurrency, module system, unsafe), recommends the idiomatic pattern per area, detects documented anti-patterns (unwrap in production, wildcard match, unnecessary clone, unsafe without a Safety comment, and more), and produces a deterministic code review report.", "workspace-verified"),
        ("Rust Testing", "rust_testing", "Agents", "Quality & testing",
         "Rust testing patterns core: classifies a test declaration into its type (unit / integration / async / property / doc / benchmark), models the RED-GREEN-REFACTOR-REPEAT TDD cycle, classifies assertion macros, applies the per-code-type coverage targets (critical 100% / public API 90% / general 80% / generated excluded), and plans and organizes tests by type.", "workspace-verified"),
        ("Instinct Memory", "instinct_memory", "Knowledge", "—",
         "Atomic learned behaviors with confidence scoring (ECC-style instincts): distill failure lessons into trigger/action rules with confidence in [0.3, 0.9], reinforce them by step outcome, retrieve by relevance, and evolve (cluster by domain, promote well-supported instincts) - unifying reflection, confidence, and retrieval into actionable rules.", "workspace-verified"),
        ("Iterative Retrieval", "iterative_retrieval", "Knowledge", "—",
         "Progressive retrieval refinement (ECC iterative-retrieval pattern): a DISPATCH-EVALUATE-REFINE-LOOP over the reflection index that sends a broad first query, evaluates candidate relevance by query-token coverage, folds high-relevance hits' terms into the next cycle's query while excluding low-relevance hits, and loops until enough high-relevance lessons are gathered - so broad queries progressively focus on the most relevant prior reflections instead of a single flat pass.", "workspace-verified"),
        ("TDD Workflow", "tdd_workflow", "Agents", "Quality & testing",
         "Test-driven development workflow core: a RED/GREEN/REFACTOR/COMPLETE state machine that gates production edits on a confirmed RED and refactoring on a confirmed GREEN, RED/GREEN evaluators that reject uncompiled/unexecuted/unrelated-error results, an 80%-minimum multi-tier coverage tracker, a checkpoint ledger mapping task -> test -> RED/GREEN evidence, and a plan-safety validator that rejects destructive/credential commands and flags instruction-override and fetch-and-execute phrases.", "workspace-verified"),
        ("Terraform Patterns", "terraform_patterns", "Engineering", "—",
         "Terraform/OpenTofu patterns core: classifies a concern into a pattern area (project layout, remote state, variables/outputs, secrets, resources, modules, safe workflow), selects the recommended technique, detects documented anti-patterns (apply without saved plan, -auto-approve, local state, one huge state, secrets in .tf/.tfvars, unpinned providers/modules, count over a list, routine -target, editing state by hand, locking disabled), and renders a deterministic review.", "workspace-verified"),
        ("Tinystruct Patterns", "tinystruct_patterns", "Engineering", "—",
         "tinystruct Java framework patterns core: classifies a concern into a pattern area (dispatcher tool, application actions, routing registry, JSON data, database persistence, HTTP features, MCP integration, configuration), selects the recommended technique, detects documented anti-patterns (external JSON library, private @Action, hardcoded main(), manual ActionRegistry registration, missing explicit mode, comma-separated --import), and renders a deterministic review.", "workspace-verified"),
        ("Token Budget Advisor", "token_budget_advisor", "Agents", "Context management",
         "Token-budget depth advisor: estimates input tokens (prose words x 1.3, code chars / 4), classifies prompt complexity (simple/medium/medium-high/complex/creative) with multiplier ranges, computes the response window and per-depth token estimates (25/50/75/100%), and maps a user's depth signal (numbered or spoken, incl. Spanish) to a level with silent session-level maintenance.", "workspace-verified"),
        ("Tool Decision Ledger", "tool_decision", "Knowledge", "—",
         "Search-first decision matrix made deterministic (ECC search-first): score candidate solutions across functionality, maintenance, community, documentation, license, and dependencies, and decide ADOPT (exact, well-maintained, licensed match), EXTEND (solid partial), COMPOSE (several middling), or BUILD (none/unlicensed/weak) - with a bounded FIFO ledger recording each need, decision, and rationale so build-time tool choices are auditable.", "workspace-verified"),
        ("Investigation Ledger", "investigation_ledger", "Knowledge", "—",
         "OSINT two-record working system made bounded (ECC osint-investigation): a primary-evidence queue (unprocessed/processed/blocked/irrelevant) and a hypothesis ledger (open/leading/contradicted/verified) with evidence-to-hypothesis support/contradiction linkage, a falsifier per claim, and status transitions - so an investigation from sparse clues separates originals from hypotheses, records what could overturn a claim, and reports uncertainty where verification ends.", "workspace-verified"),
        ("Self-Evaluation Scorecard", "self_evaluation", "Knowledge", "—",
         "The 5-axis self-evaluation rubric made deterministic (ECC agent-self-evaluation): rate output on accuracy, completeness, clarity, actionability, and conciseness (1-5 each), enforce the evidence rule that any score below 5 must cite concrete evidence, compute the overall as the simple average, and surface weak axes - turning deliberate reflection into a validated, evidence-backed scorecard that catches omissions and overconfidence.", "workspace-verified"),
        ("API Design Patterns", "api_design_patterns", "Engineering", "—",
         "REST API design patterns core: classifies a concern into a pattern area (resource design, HTTP methods & status codes, response format, pagination, filtering/sorting/search, auth & rate limiting, versioning), selects the recommended technique, detects documented anti-patterns (verb in URL, singular resource, snake_case URL, 200 for everything, 200 for created, 500 for validation, large offset pagination, missing versioning, missing rate limit), and renders a deterministic review.", "workspace-verified"),
        ("Agent Comparison Harness", "agent_comparison", "Knowledge", "—",
         "Head-to-head agent selection made measurable (ECC agent-eval): aggregate AgentRuns (pass/fail, cost, time) into per-task pass rate and averages, roll up per-agent summaries with a consistency signal (fraction of tasks passed every run), and rank agents by pass rate, then consistency, then cost - so 'which agent is best?' is a data-backed decision, never a vibe.", "workspace-verified"),
        ("Introspection Debug Report", "introspection_debug", "Knowledge", "—",
         "The four-phase self-debug loop made bounded (ECC agent-introspection-debugging): classify_failure maps captured signals to a FailurePattern (loop/context overflow/connection refused/quota exhaustion/stale file/wrong hypothesis) using the skill's diagnosis table, and a DebugReport captures the failure, root cause, contained recovery action, result, and evidence - so an agent debugs itself reproducibly instead of retrying blindly, with every report naming the pattern, cause, recovery, and proof.", "workspace-verified"),
        ("Android Clean Architecture Patterns", "android_clean_architecture_patterns", "Engineering", "—",
         "Android/KMP Clean Architecture patterns core: classifies a concern into a pattern area (module structure, dependency rules, use cases, repositories, mappers, dependency injection, error handling), selects the recommended technique, detects documented anti-patterns (Android framework in domain, entities/DTOs exposed to UI, business logic in ViewModels, GlobalScope, fat repositories, circular module dependencies), and renders a deterministic review.", "workspace-verified"),
        ("Angular Patterns", "angular_patterns", "Engineering", "—",
         "Angular developer patterns core: classifies a concern into a pattern area (projects, components, reactivity/signals, forms, dependency injection, routing, styling, accessibility, testing, tooling), selects the recommended technique, detects documented anti-patterns (null signal field values, field state without calling the field, older form API, HTML attrs on formField, inject outside context, effect for derived state, $parent.$index in @for), and renders a deterministic review.", "workspace-verified"),
        ("Architecture Audit Ledger", "architecture_audit", "Knowledge", "—",
         "The 12-layer agent-stack audit made deterministic (ECC agent-architecture-audit): Layer enumerates the 12 stack layers (system prompt through persistence); AuditFinding captures symptom, mechanism, layer, root cause, evidence, confidence, and severity; ArchitectureAudit ranks findings critical-first (confidence as tiebreak), reports the highest severity, and carries a code-first fix plan - so 'the agent is getting worse' becomes a diagnosable, ranked list of which layer corrupted what.", "workspace-verified"),
        ("Security Boundary Validators", "security_boundaries", "Knowledge", "—",
         "Trust-boundary enforcement made deterministic (ECC agent-security-hardening): require_agent_id allowlists identifiers (hard 64-char max); require_env rejects missing/whitespace; workspace_path contains filesystem access (rejects absolute, traversal, Windows-unsafe components, proves containment); validate_url allows only permitted schemes, requires a host, rejects credentials, blocks private destinations - failing closed before any side effect.", "workspace-verified"),
        ("Security Review Patterns", "security_review_patterns", "Security", "—",
         "Security review patterns core: classifies a concern into a review area (secrets, input validation, SQL injection, auth/authz, XSS, CSRF, rate limiting, sensitive data, blockchain, dependencies), selects the recommended technique, detects documented anti-patterns (hardcoded secrets, unvalidated input, concatenated SQL, tokens in localStorage, unsanitized HTML, missing CSRF, missing rate limit, sensitive data in logs, exposed errors), and renders a deterministic review.", "workspace-verified"),
        ("Gateway Smoke Test Report", "gateway_smoke_test", "Knowledge", "—",
         "The gateway smoke-test output contract made deterministic (ECC agent-runtime-gateway-smoke-test): SmokeTestReport captures the yes/no checkpoints (local API healthy, gateway probe + log confirmation, remote callback, task terminal + answer match, route restored) and computes an overall pass only when every checkpoint holds with no blocker; failure_next_check maps each failure observation to its next check per the decision table.", "workspace-verified"),
        ("Accessibility Audit Report", "accessibility_audit", "Knowledge", "—",
         "The WCAG 2.2 check contract made deterministic (ECC accessibility): AccessibilityCheck captures a success criterion with its required threshold, measured value, and unit, computing pass/fail (at_least/at_most); AccessibilityAudit aggregates checks into a compliance report with a computed compliance rate, failing checks, and an overall pass - so 'this UI is accessible' becomes a measurable claim against explicit WCAG thresholds.", "workspace-verified"),
        ("Context Budget Audit", "context_budget", "Knowledge", "—",
         "The bounded static-context accounting made deterministic (ECC context-budget): ContextComponent captures a named context component with a byte size and category; ContextBudget accumulates components into a bounded per-class FIFO inventory and computes the total, the per-category byte breakdown and shares (which sum to the total), the heaviest entries, and headroom against a capacity - so context overhead is an accounted, sum-consistent claim.", "workspace-verified"),
        ("Continuous Agent Loop Selector", "agent_loop", "Knowledge", "—",
         "The continuous-agent-loop decision tree made deterministic (ECC continuous-agent-loop): LoopSelector routes a need to a loop variant (continuous_pr / rfc_dag / infinite / sequential) via the precedence decision tree, and recovery_for maps each failure mode (churn, retries, queue stall, cost drift) to its directed recovery actions - so 'which loop, and what to do on failure' is a checkable, deterministic answer.", "workspace-verified"),
        ("Content-Hash File Cache", "content_hash_cache", "Knowledge", "—",
         "The content-hash file cache made deterministic (ECC content-hash-cache-pattern): content_hash keys the cache by SHA-256 of content (path-independent, auto-invalidating), ContentHashCache stores entries in memory or as {hash}.json for O(1) lookup and counts hits/misses, and extract_with_cache wraps a pure compute function as a service layer - corruption degrades to a miss, never a crash.", "workspace-verified"),
        ("Config Health Rule Staleness", "config_health", "Knowledge", "—",
         "The config-health guard staleness check made deterministic (ECC config-health): RuleRecord captures a rule's fire count, RuleHealthLog keeps a bounded FIFO of recent JSONL health records, and analyze computes per-rule fire totals over the window, flagging stale rules (zero fires) and active rules, with a verdict gated on enough records - so 'which guards are stale?' is a checkable, deterministic answer.", "workspace-verified"),
        ("Config GC Permission Redundancy", "config_gc", "Knowledge", "—",
         "The config-gc permission redundancy detector made deterministic (ECC config-gc): parse_grant splits a Tool(spec) allow-entry, and scan_permissions classifies entries into duplicates (exact repeats), shadowed grants (specific grants covered by a wildcard of the same tool), and clean grants, producing ranked high-confidence GC candidates - so 'which permissions are redundant?' is a checkable, deterministic answer.", "workspace-verified"),
        ("Connections Optimizer Scorer", "connections_optimizer", "Knowledge", "—",
         "The connections-optimizer signal scoring model made deterministic (ECC connections-optimizer): ConnectionSignals holds a connection's positive/negative signals, score_connection computes a weighted net score (mutuals penalized less) and classifies it as prune/review/keep against mode-gated thresholds (light_pass/default/aggressive), and optimize assembles the review pack - so 'who to prune, review, or keep' is a computed, checkable answer.", "workspace-verified"),
        ("Django Patterns", "django_patterns", "Engineering", "—",
         "Django patterns core: classifies a concern into a pattern area (project structure, settings, models, DRF API, service layer, caching, signals, performance), selects the recommended technique, detects documented anti-patterns (N+1 queries, missing select_related, logic in views, missing indexes, uncached expensive queries, broad exception handling, hardcoded SECRET_KEY), and renders a deterministic review.", "workspace-verified"),
        ("Docker Patterns", "docker_patterns", "Engineering", "—",
         "Docker and Docker Compose patterns core: classifies a concern into a pattern area (compose, Dockerfile, networking, volumes, security, debugging), selects the recommended technique, detects documented anti-patterns (compose in production, data without volumes, running as root, :latest tag, giant all-in-one container, secrets in docker-compose.yml), and renders a deterministic review.", "workspace-verified"),
        ("Domain Context Term Registry", "domain_context", "Knowledge", "—",
         "The context-and-decisions glossary governance made deterministic (ECC context-and-decisions): DomainTerm captures a term with a short definition, confirmation status, evidence source, related terms, and avoided synonyms; TermRegistry accumulates terms with confirmed and needs_confirmation views and a confirm flow - terms must be traceable to evidence and unconfirmed interpretations are marked needs_confirmation, not guessed.", "workspace-verified"),
        ("Content Engine Quality Gate", "content_engine", "Knowledge", "—",
         "The content-engine quality gate made deterministic (ECC content-engine): ContentDraft holds a platform, body, and atomic claims; check_draft flags banned hype phrases (case-insensitive), enforces the one-claim-per-post rule, and detects trailing engagement-bait questions, returning a GateReport; check_campaign flags copy duplicated across platforms - so 'is this content ready to publish?' is a computed, checkable answer.", "workspace-verified"),
        ("Change Impact Blast-Radius", "change_impact", "Knowledge", "—",
         "The change-impact blast-radius analyzer made deterministic (ECC change-impact): DependencyGraph holds nodes and their forward dependencies, and blast_radius computes the impact surface for changed nodes via reverse reachability - directly_affected immediate dependents plus the full transitive affected set - detecting dependency cycles and marking cycle nodes unverified, so 'what does this change break?' is a computed, checkable answer.", "workspace-verified"),
        ("Module Regression Ledger", "module_regression", "Knowledge", "—",
         "The module-regression ledger and audit made deterministic (ECC module-regression): ModuleEntry records a module's downstream consumers, acceptance command, and propagation rule; RegressionLedger.required_for resolves the modules to rerun (changed + transitive downstream); run_audit gates the verdict on observed exit codes, counting a missing command as a failure and blocking all-green on affected unverified edges.", "workspace-verified"),
        ("Source Adapters", "source_adapters", "Data", "Roadmap: source adapters",
         "Eight source adapters (EDGAR/FRED/BLS/BEA/CFTC/FINRA/CME/ECB) turning payloads into facts.", "workspace-verified"),
        ("Spring Boot Patterns", "springboot_patterns", "Engineering", "—",
         "Spring Boot patterns core: classifies a concern into a pattern area (REST API, repository, service layer, DTOs/validation, caching, async processing, logging, production defaults), selects the recommended technique, detects documented anti-patterns (logic in controllers, field injection, missing @Transactional, trusting X-Forwarded-For, broad exceptions without logging, missing validation, missing cache eviction), and renders a deterministic review.", "workspace-verified"),
        ("Strategic Compact", "strategic_compact", "Agents", "Context management",
         "Strategic context-compaction decision engine: resolves the effective context window (explicit override, [1m] marker, large-window family, observed tokens, native budget, 200k default), computes the window-scaled compaction threshold with the 80%-budget cap, fires the context-size signal at the threshold and re-reminders on growth, fires the tool-count signal, applies the phase-transition decision table, and combines them into a compact/don't recommendation.", "workspace-verified"),
        ("Swarm Dispatch", "swarm", "Agents", "Vision §6 fleet",
         "Route sub-tasks to specialized agents and verify every result.", "workspace-verified"),
        ("Swarm Skill Learning", "swarm_learning", "Agents", "—",
         "Per-(agent,capability) EMA skill ledger so the swarm improves routing.", "workspace-verified"),
        ("Swarm Evaluation", "swarm_eval", "Agents", "—",
         "Measure swarm reliability over controlled eval cases.", "workspace-verified"),
        ("SwiftUI Patterns", "swiftui_patterns", "Engineering", "—",
         "SwiftUI patterns core: classifies a concern into a pattern area (state management, view composition, navigation, performance, previews, environment), selects the recommended property-wrapper/technique idiom, detects documented anti-patterns (legacy ObservableObject/@Published/@StateObject/@EnvironmentObject, async work in body/init, view models as @State in child views, AnyView type erasure, ignored Sendable requirements), and renders a deterministic review.", "workspace-verified"),
        ("Agent Network", "agent_network", "Agents", "—",
         "Verified identity, challenges, and host-ratified decisions.", "workspace-verified"),
        ("Authorization Matrix", "authz_matrix", "Security", "S03",
         "Role-by-operation authorization test matrix, fail-closed.", "workspace-verified"),
        ("Provenance Ledger", "provenance", "Delivery", "S18",
         "Tamper-evident hash-chained provenance over the full trace.", "workspace-verified"),
        ("Verification Loop", "verification_loop", "Agents", "Quality & verification",
         "Six-phase verification aggregator: runs build, type-check, lint, tests-with-coverage, security grep, and diff review in order (short-circuiting on a build failure), aggregates the overall READY/NOT READY verdict, tracks target acceptance separately (VERIFIED/FAILED/NOT PERFORMED/NOT APPLICABLE), and composes the formatted VERIFICATION REPORT.", "workspace-verified"),
        ("Verified Research Pipeline", "agent_pipeline", "Delivery", "Integration",
         "End-to-end integration: one goal through the whole stack.", "workspace-verified"),
        ("Vite Patterns", "vite_patterns", "Engineering", "—",
         "Vite build-tool patterns core: classifies a concern into a pattern area (config, plugins, HMR, env vars, server proxy, build optimization, library mode, SSR, dependency pre-bundling, performance, security, pitfalls), selects the recommended technique, detects documented anti-patterns (empty envPrefix, require() in ESM, chunk-per-package, missing peer externals, deprecated esbuild minifier, reassigning hot.data), and renders a deterministic review.", "workspace-verified"),
        ("Vue Patterns", "vue_patterns", "Engineering", "—",
         "Vue.js 3 patterns core: classifies a concern into a pattern area (project structure, component architecture, composables, state management, router, template patterns, performance, testing, Nuxt patterns, Vue 3.5 APIs), selects the recommended technique, detects documented anti-patterns (destructured defineProps, v-if+v-for on one element, index keys, mutating props, v-html with user content, mixins, Options API, watcher without cleanup), and renders a deterministic review.", "workspace-verified"),
        ("Audit Reports", "audit_report", "Reliability", "S15",
         "Non-destructive audit reports with hostile-input rejection.", "workspace-verified"),
        ("Memory Retrieval", "memory_retrieval", "Knowledge", "Fast Memory Retrieval",
         "Bounded TF-IDF cosine retrieval over the knowledge foundation.", "workspace-verified"),
        ("Forecasting", "forecasting", "Data", "Roadmap: model comparison",
         "Forecasting baselines with model comparison on real data.", "workspace-verified"),
        ("F# Testing Patterns", "fsharp_testing_patterns", "Engineering", "—",
         "F# testing patterns core: classifies a concern into a testing area (unit tests, assertions, property-based testing, mocking, integration tests, test organization), selects the recommended technique, detects documented anti-patterns (testing implementation details, mutable shared state, Thread.Sleep in async, asserting on sprintf output, ignoring CancellationToken, skipped property tests), and renders a deterministic review.", "workspace-verified"),
        ("FastAPI Patterns", "fastapi_patterns", "Engineering", "—",
         "FastAPI patterns core: classifies a concern into a pattern area (project structure, app factory, configuration, Pydantic schemas, dependency injection, router/endpoints, service layer, testing), selects the recommended technique, detects documented anti-patterns (business logic in handlers, sync DB calls in async routes, missing response_model, missing deterministic ordering, broad exception handling, auth/authz conflation), and renders a deterministic review.", "workspace-verified"),
        ("Frontend Patterns", "frontend_patterns", "Engineering", "—",
         "Frontend development patterns core: classifies a concern into a pattern area (component composition, custom hooks, state management, performance, forms, error boundaries, animation, accessibility), selects the recommended technique, detects documented anti-patterns (derived state in useEffect, inline refetch, unjustified memoization, index keys, in-place sort, uncontrolled inputs), and renders a deterministic review.", "workspace-verified"),
        ("Pagination & Hydration", "pagination", "APIs", "S14",
         "Exact-cursor pagination and source-bounded hydration.", "workspace-verified"),
        ("Auth Review", "auth_review", "Security", "S17",
         "OAuth redirect/CSRF/PKCE review against RFC 9700.", "workspace-verified"),
        ("Graph Query", "graph_query", "Knowledge", "—",
         "Query layer over the knowledge graph (lookup, traverse, paths).", "workspace-verified"),
        ("Goal Planner", "goal_planner", "Agents", "—",
         "Decompose a goal into a validated, provenance-tagged plan.", "workspace-verified"),
        ("Backend Patterns", "backend_patterns", "Engineering", "—",
         "Backend development patterns core: classifies a concern into a pattern area (API design, repository/service/controller layers, database query optimization, caching, error handling, auth & rate limiting, background jobs, logging), selects the recommended technique, detects documented anti-patterns (select-all columns, N+1 queries, in-memory rate limiting, missing cache invalidation, missing auth, broad error swallow, unstructured logging), and renders a deterministic review.", "workspace-verified"),
        ("Backup & Restore", "backup_restore", "Reliability", "S06",
         "Backup-plan and isolated-restore acceptance validation.", "workspace-verified"),
        ("Fleet Coordination", "fleet_coordination", "Agents", "Fleet coordination & optimization",
         "44-agent fleet orchestrated as one system: dependency enforcement, verified handoffs, policy gate, consensus, watcher ring, shared snapshot.", "workspace-verified"),
        ("Fleet Coordination Evaluation", "fleet_coordination_eval", "Agents", "Fleet coordination & optimization",
         "Measure coordination reliability and the learning rate (cold vs warm) over controlled, agent-aware eval cases.", "workspace-verified"),
        ("Durable Skill Ledger", "fleet_skill_store", "Agents", "Fleet coordination & optimization",
         "SQLite-backed skill ledger so the fleet's learned routing persists across restarts — real long-horizon evolution.", "workspace-verified"),
        ("Fleet Training Driver", "fleet_training", "Agents", "Fleet coordination & optimization",
         "Long-horizon train/learn/evolve loop: run goals over rounds against a durable ledger and report the learning curve; an optional plan-acceptance gate admits a goal only when its plan passes deterministic hard-constraint checks, so rejected plans drive reflection.", "workspace-verified"),
        ("Recursive Decision Ledger", "recursive_decision_ledger", "Agents", "Decisions & self-improvement",
         "Marked rollout ledger: each rollout records candidates with metric scores, a coherence mark against the prior winner, and a promotion gate that promotes only when the top candidate beats the prior winner, coherence holds, and the live action was explicitly approved.", "workspace-verified"),
        ("Regex vs LLM Structured Text", "regex_vs_llm_structured_text", "Agents", "Decisions & self-improvement",
         "Hybrid regex-first parsing pipeline: regex extraction handles the majority of structured text, a confidence scorer flags low-confidence items, and an injectable LLM validator fixes only the edge cases, with a decision framework for choosing regex-first vs LLM-direct.", "workspace-verified"),
        ("Canary Watch", "canary_watch", "Agents", "Decisions & self-improvement",
         "Post-deploy threshold watchdog: evaluate HTTP status, console errors, LCP/CLS, API latency, static assets, and SSE heartbeat against critical/warning rules, computing deltas and rolling checks up into a HEALTHY/WARNING/CRITICAL verdict.", "workspace-verified"),
        ("Click-Path Audit", "click_path_audit", "Agents", "Decisions & self-improvement",
         "Sequential state-change tracer: model each action's sets and side-effect resets, simulate a handler's final state, and flag Sequential Undo conflicts where a later call resets a field an earlier call set.", "workspace-verified"),
        ("Contract-First Validator", "contract_first", "Agents", "Decisions & self-improvement",
         "Machine-checkable contract validator: declare each field's type, required/nullable, enum, and numeric bounds, and validate payloads against the contract, reporting missing/type/null/enum/minimum/maximum violations.", "workspace-verified"),
        ("Architecture Decision Records", "architecture_decision_records", "Agents", "Decisions & self-improvement",
         "ADR lifecycle ledger: add numbered decisions, accept/deprecate them, supersede an old ADR by a new one, and query the accepted decisions currently in effect.", "workspace-verified"),
        ("Delivery Gate", "delivery_gate", "Agents", "Decisions & self-improvement",
         "Mechanical quality gate: evaluate disk space, learning-library freshness, and rationalization signals against thresholds, returning a PASS/WARN/BLOCK verdict over machine-verifiable facts.", "workspace-verified"),
        ("AI Regression Testing", "ai_regression_testing", "Agents", "Decisions & self-improvement",
         "Golden-snapshot regression checker for AI output: required-field checks, snapshot comparison with numeric tolerance, and sandbox/production shape parity, catching drift the writer's own review misses.", "workspace-verified"),
        ("GateGuard", "gateguard", "Agents", "Decisions & self-improvement",
         "Fact-forcing PreToolUse gate: deny the first Edit/Write/Bash touch to a target, demand concrete facts, and allow retry once the target is cleared.", "workspace-verified"),
        ("Git Workflow", "git_workflow", "Engineering", "—",
         "Git workflow core: deterministic branching-strategy selection (GitHub Flow/Trunk-Based/GitFlow) from team size and release cadence, Conventional Commit parsing and validation, branch-purpose classification, merge-vs-rebase decisions, semantic-version bumping, and anti-pattern detection.", "workspace-verified"),
        ("TypeScript Patterns", "typescript_patterns", "Engineering", "—",
         "TypeScript patterns core: classifies a concern into a pattern area (strictness, type design, narrowing, error handling, async, modules, dependencies, performance, type testing, null/undefined), selects the recommended idiom, detects documented anti-patterns (any-as-speed-hack, enum usage, silent catch, promise chains, barrel exports), and renders a deterministic review.", "workspace-verified"),
        ("Typed Error Handling", "error_handling", "Agents", "Decisions & self-improvement",
         "Typed error hierarchy plus router: typed application errors carry a code, status, and developer detail, and an ErrorRouter maps them to responses keeping user messages separate from developer detail.", "workspace-verified"),
        ("Cost-Aware LLM Pipeline", "cost_aware_llm_pipeline", "Agents", "Decisions & self-improvement",
         "Cost machinery for LLM calls: model routing by complexity thresholds, an immutable budget tracker, transient-only retry classification, and greedy budget-gated step selection.", "workspace-verified"),
        ("Web Perimeter Audit", "web_perimeter_audit", "Agents", "Security & audit",
         "Non-destructive web-perimeter security audit mapped to OWASP Top 10:2025 leads: validates cache-buster entropy, proves query-key cache isolation (HIT-then-MISS), matches exposed-artifact signatures (.git/HEAD, .git/config, docker-compose, env files, lockfiles, .npmrc), classifies CORS reflection and unkeyed-header cache poisoning with severity escalation, evaluates HSTS/CSP/cookie/error posture, and maps each lead to its OWASP category while flagging application-layer areas as unverified.", "workspace-verified"),
        ("Weighted Scorecard", "weighted_scorecard", "Agents", "Decisions & self-improvement",
         "Rubric-scored weighted scorecard: weighted dimensions summing to 100%, 1-5 evidence-anchored scores, an asserted-claim bias cap, and tension poles reported separately.", "workspace-verified"),
        ("Windows Desktop E2E", "windows_desktop_e2e", "Agents", "Testing & QA",
         "Windows native desktop E2E testing model (WPF, WinForms, Win32/MFC, Qt via pywinauto/UIA): the per-framework UIA quality table, framework classification, the AutomationId>Name>Class>XPath locator priority, control testability evaluation, the flakiness cause-to-fix table, the three isolation tiers, deterministic test-case planning with smoke/flaky markers, and per-step trace records with PII redaction.", "workspace-verified"),
        ("Workspace Surface Audit", "workspace_surface_audit", "Agents", "Audit & setup",
         "Read-only workspace audit: classifies repo/env/MCP/plugin/connector surfaces into available-now / primitive-only / missing, maps each gap type to its preferred ECC-native shape (skill/hook/agent/mcp/setup), ranks recommendations by impact with a per-category cap, and composes the five-section audit report - surfacing env key names only, never values.", "workspace-verified"),
        ("Intent-Driven Acceptance Spec", "intent_driven_development", "Agents", "Decisions & self-improvement",
         "Acceptance-criteria spec with observable criteria: vague wording rejected, required vs optional priority, and a verifier that turns 'does this satisfy the intent' into a computed PASS/FAIL/PARTIAL.", "workspace-verified"),
        ("Agent Harness Contract", "harness_construction", "Agents", "Decisions & self-improvement",
         "Agent harness contract: every tool response carries status/summary/next_actions/artifacts, an error-recovery contract with cause hint + safe retry + stop condition, and risk-based tool-granularity selection.", "workspace-verified"),
        ("Evidence-Backed Component Classification", "agent_sort", "Agents", "Decisions & self-improvement",
         "Evidence-backed DAILY/LIBRARY classification: components carry repo evidence and a matched flag, and a deterministic classifier splits a bundle into always-loaded vs searchable buckets with a verifiable plan.", "workspace-verified"),
        ("x402 Payment Spending Gate", "payment_spending_gate", "Agents", "Decisions & self-improvement",
         "Policy-gated x402 payment authorization: per-task/per-session budgets, allowlisted recipients, and per-minute/per-hour rate limits, enforced by an immutable payment gate.", "workspace-verified"),
        ("Source-Credibility Research Synthesis", "deep_research_synthesis", "Agents", "Decisions & self-improvement",
         "Deep-research synthesis: sources carry a credibility kind and recency-adjusted score, claims are verified only when cross-referenced across two sources, and an overall confidence level is computed.", "workspace-verified"),
        ("Deployment Strategy Selector", "deployment_strategy", "Agents", "Decisions & self-improvement",
         "Deployment-strategy selection: chooses rolling, blue-green, or canary from service criticality, change risk, and traffic-splitting availability, with the matching rollback mode.", "workspace-verified"),
        ("UI To Vue Patterns", "ui_to_vue_patterns", "Engineering", "—",
         "UI to Vue conversion core: classifies a conversion step into a pattern area (page grouping, UI library mapping, asset priority, component extraction, output review, security/privacy), selects the recommended technique, detects documented anti-patterns (committing API keys or config files, missing UI library selection, extracting shared components without reuse, committing customer screenshots, unpinned converter version, mismatched CSS units), and renders a deterministic review.", "workspace-verified"),
        ("UI Visual Audit Scoring", "design_system_audit", "Agents", "Decisions & self-improvement",
         "Design-system visual audit: 10-dimension 0-10 scoring with total/average/verdict, plus AI-slop pattern detection against a canonical pattern set.", "workspace-verified"),
        ("Security Hardening Audit", "security_hardening_audit", "Agents", "Decisions & self-improvement",
         "Security-hardening checklist audit: controls carry severity and a required flag, evaluated against settings into pass/fail/warn statuses, a hardening score, and a secure/partial/hardening-needed verdict.", "workspace-verified"),
        ("Security Scan", "security_scan", "Security", "Security & safety",
         "Config security-scan core: classifies .claude config files (CLAUDE.md, settings.json, mcp.json, hooks, agents) and their applicable checks, detects documented findings (hardcoded secrets, Bash(*) allow, command injection, missing deny list, silent error suppression, npx auto-install) with severity, computes a 0-100 score with severity deductions, and assigns an A-F grade.", "workspace-verified"),
        ("Safety Guard", "safety_guard", "Security", "Security & safety",
         "Destructive-operation guard: scans shell commands against a watchlist (rm -rf, git push --force, DROP TABLE, chmod 777, --no-verify, etc.) for confirmation, enforces a write-allowed directory tree (Freeze scope), and combines both into a unified safe/destructive/blocked verdict.", "workspace-verified"),
        ("Skill Comply", "skill_comply", "Agents", "Compliance & verification",
         "Automated skill-compliance measurement: extracts an expected behavioral sequence from a markdown spec, generates scenarios at three prompt-strictness levels (supportive/neutral/competing) to measure prompt independence, classifies captured tool calls against spec steps (LLM hook injectable), checks temporal ordering, and reports compliance rates with full tool-call timelines.", "workspace-verified"),
        ("Four-Lens Team Review Synthesis", "dev_team_review", "Agents", "Decisions & self-improvement",
         "Dev-team four-lens review: PM/Architect/Developer/QA persona reviews synthesized into consensus concerns, with a concern raised by 3+ roles flagged as a blocking issue.", "workspace-verified"),
        ("Council Verdict Synthesis", "council_verdict", "Agents", "Decisions & self-improvement",
         "Council four-voice decision: Architect/Skeptic/Pragmatist/Critic positions synthesized into a majority recommendation, the strongest dissent, and a skeptic premise check.", "workspace-verified"),
        ("Dual-Review Verdict Gate", "santa_method", "Agents", "Decisions & self-improvement",
         "Santa-method dual-review gate: two independent reviews ship only when both pass, otherwise merged issues drive a fix-and-re-review loop that escalates after a cap.", "workspace-verified"),
        ("Kotlin Coroutines & Flows Patterns", "kotlin_coroutines_flows_patterns", "Engineering", "—",
         "Kotlin Coroutines and Flow patterns core: classifies a concern into a pattern area (structured concurrency, Flow patterns, dispatchers, cancellation, testing), selects the recommended technique, detects documented anti-patterns (GlobalScope usage, collecting Flows in init without a scope, MutableStateFlow with mutable collections, catching CancellationException, flowOn(Main) to collect, Flow in @Composable without remember), and renders a deterministic review.", "workspace-verified"),
        ("Kotlin Exposed Patterns", "kotlin_exposed_patterns", "Engineering", "—",
         "JetBrains Exposed ORM patterns core: classifies a concern into a pattern area (connection pooling, migrations, table definitions, DSL queries, DAO pattern, transactions, repository pattern, JSON columns), selects the recommended technique, detects documented anti-patterns (missing transaction scope, non-suspended transaction, selectAll without pagination, hardcoded DB URL, inline table without DAO, unsuspended query), and renders a deterministic review.", "workspace-verified"),
        ("Kotlin Ktor Patterns", "kotlin_ktor_patterns", "Engineering", "—",
         "Ktor server patterns core: classifies a concern into a pattern area (application structure, routing DSL, serialization, authentication, error handling, dependency injection, WebSockets, testing), selects the recommended technique, detects documented anti-patterns (logic in routes, missing request validation, missing authentication on write routes, broad exceptions without logging, hardcoded JWT secrets, unvalidated route parameters), and renders a deterministic review.", "workspace-verified"),
        ("Kotlin Testing Patterns", "kotlin_testing_patterns", "Engineering", "—",
         "Kotlin testing patterns core: classifies a concern into a pattern area (TDD workflow, Kotest specs, MockK, coroutine testing, property-based testing, data-driven testing, coverage, Ktor testing), selects the recommended technique, detects documented anti-patterns (mixing frameworks, mocking data classes, Thread.sleep in coroutine tests, skipping the RED phase, testing private functions, ignoring flaky tests), and renders a deterministic review.", "workspace-verified"),
        ("Kotlin Patterns", "kotlin_patterns", "Engineering", "—",
         "Kotlin patterns core: classifies a concern into a pattern area (null safety, immutability, expression bodies, data classes, sealed hierarchies, scope functions, extensions, coroutines, delegation, DSL, sequences, error handling, collections), selects the recommended idiom, detects documented anti-patterns (force-unwrap !!, mutable state, GlobalScope, exception control flow, nested scope functions), and renders a deterministic review.", "workspace-verified"),
        ("Kubernetes Patterns", "kubernetes_patterns", "Engineering", "—",
         "Kubernetes patterns core: classifies a concern into a pattern area (workloads, probes, resource management, RBAC, config/secrets, autoscaling, debugging), selects the recommended technique, detects documented anti-patterns (:latest tag, running as root, no resource limits, plaintext secrets in ConfigMaps, ClusterAdmin grants, PDB minAvailable: 0, Job restartPolicy Always), and renders a deterministic review.", "workspace-verified"),
        ("Locale Key Sync Diff", "i18n_sync", "Agents", "Decisions & self-improvement",
         "i18n locale drift detection: diffs a reference locale against targets into missing, extra (orphan), and stale keys, with an overall in-sync report.", "workspace-verified"),
        ("Hookify Rule Engine", "hookify_rules", "Agents", "Decisions & self-improvement",
         "Hookify rule engine: parses markdown-frontmatter rules and matches bash/file/prompt/stop events by regex or conditions, returning warn/block triggers.", "workspace-verified"),
        ("Inventory Demand Planning", "inventory_demand_planning", "Agents", "Decisions & self-improvement",
         "Demand-planning core: ABC/XYZ classification, safety stock and reorder points, EOQ, promotional lift with post-promo dip, and MAPE/WMAPE/bias/tracking-signal metrics.", "workspace-verified"),
        ("JPA Patterns", "jpa_patterns", "Engineering", "—",
         "JPA/Hibernate patterns core: classifies a concern into a pattern area (entity design, relationships, repository, transactions, pagination, indexing/performance, pooling/caching), selects the recommended technique, detects documented anti-patterns (EAGER on collections, N+1 without fetch join, SELECT * in JPQL, missing @Transactional, read paths without readOnly, Hibernate auto DDL in production, missing indexes), and renders a deterministic review.", "workspace-verified"),
        ("Jira Integration", "jira_integration", "Agents", "Decisions & self-improvement",
         "Jira core: a workflow status state machine for transitions, structured ticket analysis, an untrusted-content injection guard, and workflow comment generation.", "workspace-verified"),
        ("Laravel Patterns", "laravel_patterns", "Engineering", "—",
         "Laravel patterns core: classifies a concern into a pattern area (project structure, routing/controllers, Eloquent models, service/actions, validation, API resources, queues/events/jobs, caching), selects the recommended technique, detects documented anti-patterns (logic in controllers, missing eager loading/N+1, missing transactional boundaries, missing validation, missing cache invalidation, hardcoded secrets, missing authorization), and renders a deterministic review.", "workspace-verified"),
        ("Latency Critical Systems", "latency_critical_systems", "Agents", "Decisions & self-improvement",
         "Latency core: percentile latency (p50/p95/p99), freshness-age staleness, queue backpressure status, SLO budget checks, and a combined health report.", "workspace-verified"),
        ("Logistics Exception Management", "logistics_exception_management", "Agents", "Decisions & self-improvement",
         "Freight-exception core: three-axis severity classification, eat-the-cost vs fight-the-claim thresholds, escalation triggers, and priority sequencing.", "workspace-verified"),
        ("MCP Dependency Review", "mcp_dependency_review", "Agents", "Decisions & self-improvement",
         "MCP config review core: static classification of package/image selectors (SAFE/HIGH/MEDIUM/REVIEW) and package extraction from runner commands, without executing servers.", "workspace-verified"),
        ("MyBatis Patterns", "mybatis_patterns", "Engineering", "—",
         "MyBatis patterns core: classifies a concern into a pattern area (mapper design, parameter binding, result mapping, dynamic SQL, transactions, pagination, batch writes, query performance), selects the recommended technique, detects documented anti-patterns (${} injection, N+1 nested selects, transaction-on-mapper, raw DefaultSqlSession, SELECT *, deep OFFSET pagination, giant foreach, global automapping, huge XML), and renders a deterministic review.", "workspace-verified"),
        ("MySQL Patterns", "mysql_patterns", "Engineering", "—",
         "MySQL/MariaDB patterns core: classifies a concern into a pattern area (schema design, indexing, query patterns, transactions, connection pools, diagnostics, replication, configuration), selects the recommended technique, detects documented anti-patterns (select-star, deep offset pagination, no FK index, long transactions, direct DML on mysql.user, admin grants to app users, stale pooled connections, replica reads after writes), and renders a deterministic review.", "workspace-verified"),
        ("NestJS Patterns", "nestjs_patterns", "Engineering", "—",
         "NestJS architecture patterns core: classifies a concern into a pattern area (structure, bootstrap/validation, modules/controllers/providers, DTO validation, auth/guards, exception filters, config, persistence, testing, production defaults), selects the recommended technique, detects documented anti-patterns (missing global validation, entity leak, logic in controllers, public API without auth, per-route validation, controller transactions), and renders a deterministic review.", "workspace-verified"),
        ("Network Config Validation", "network_config_validation", "Infrastructure", "Infrastructure & operations",
         "Network-config pre-flight core: dangerous-command detection, duplicate-IP and subnet-overlap checks, VTY management-plane checks, security hygiene, and stale ACL/route-map/prefix-list references.", "workspace-verified"),
        ("Network Interface Health", "network_interface_health", "Infrastructure", "Infrastructure & operations",
         "Interface-health core: parses show-interfaces blocks into per-port counters (status, protocol, duplex, speed, input/output errors, CRC), classifies each interface critical/warning/ok, computes counter trends between baseline and current snapshots, and renders a health report.", "workspace-verified"),
        ("Network BGP Diagnostics", "network_bgp_diagnostics", "Infrastructure", "Infrastructure & operations",
         "BGP diagnostics core: parses show-bgp-summary output into neighbor rows, interprets each neighbor state (Established/Active/Connect/OpenSent/OpenConfirm/Idle) with deterministic first-check guidance, builds token-bounded AS-path regexes, classifies neighbors established/transport/policy/idle, and renders a read-only triage report.", "workspace-verified"),
        ("Next.js & Turbopack Patterns", "nextjs_turbopack_patterns", "Engineering", "—",
         "Next.js and Turbopack patterns core: classifies a concern into a pattern area (bundler selection, file-system caching, dev startup/HMR, bundle analysis, middleware file naming), selects the recommended technique, detects documented anti-patterns (flagging proxy.ts as misnamed, disabling Turbopack unnecessarily, clearing the cache unnecessarily, recommending middleware.ts on Next.js 16+, webpack in dev without a reason, disabling Turbopack on Next.js 16+), and renders a deterministic review.", "workspace-verified"),
        ("Nuxt 4 Patterns", "nuxt4_patterns", "Engineering", "—",
         "Nuxt 4 app patterns core: classifies a concern into a pattern area (hydration safety, data fetching, route rules, lazy loading/performance, review checklist), selects the recommended technique, detects documented anti-patterns (non-deterministic SSR render, browser APIs in SSR, route.fullPath driving SSR markup, ssr:false as a default mismatch fix, top-level $fetch, missing stable key, side effects in handlers), and renders a deterministic review.", "workspace-verified"),
        ("Open-Source Pipeline", "opensource_pipeline", "Security", "Security & release",
         "Open-release sanitization core: secret/PII/internal-reference scans, dangerous-file detection, config-completeness warnings, and a PASS/FAIL release verdict over an in-memory file map.", "workspace-verified"),
        ("Parallel Execution Optimizer", "parallel_execution_optimizer", "Agents", "Decisions & self-improvement",
         "Parallel-lane scheduling core: lane dependency graph, write-surface collision rules, round placement, critical path, lane matrix, and bounded-homogeneous carry-forward planner state.", "workspace-verified"),
        ("Perl Patterns", "perl_patterns", "Engineering", "—",
         "Modern Perl 5.36+ patterns core: classifies a concern into a pattern area (preamble, signatures, context, dereference, type check, error handling, object orientation, regex, data structures, file I/O, module org, tooling), selects the recommended modern idiom (the legacy-to-modern replacement), detects documented anti-patterns (two-arg open, indirect object syntax, no strict refs, string eval, mutable globals, excessive $_ reliance), and renders a deterministic review.", "workspace-verified"),
        ("Production Audit", "production_audit", "Engineering", "—",
         "Production-readiness audit core: classifies a concern into a risk lens (security/auth, data integrity, payments/webhooks, operations, user experience), derives a readiness band (Blocked/Risky/Launchable/Strong) from a score, applies deterministic hard caps (69 for critical gaps, 84 for CI/test gaps), and renders a ship/block recommendation with blockers and high-value fixes.", "workspace-verified"),
        ("Prediction Market Risk Review", "prediction_market_risk_review", "Security", "Security & compliance",
         "Prediction-market review-gate core: advice/venue/data-quality/security/privacy checks over a workflow profile, producing pass/warn/fail findings, blocked actions, mitigations, and a verdict.", "workspace-verified"),
        ("PostgreSQL Patterns", "postgres_patterns", "Engineering", "—",
         "PostgreSQL patterns core: classifies a concern into a pattern area (query optimization, schema design, indexing, Row Level Security, connection pooling, configuration), selects the recommended technique, detects documented anti-patterns (unindexed foreign keys, varchar for strings, timestamp without timezone, float for money, offset pagination, missing RLS policy, missing statement timeout), and renders a deterministic review.", "workspace-verified"),
        ("Prisma Patterns", "prisma_patterns", "Engineering", "—",
         "Prisma ORM patterns core: classifies a concern into a pattern area (schema, query optimization, transactions, pagination, error handling, connection pooling, migrations, bulk ops), selects the recommended technique, detects documented anti-patterns (updateMany count as records, $transaction timeout, migrate dev on shared DB, migration checksums, breaking single migration, @updatedAt on bulk writes, soft-delete leak, deleteMany without where), and renders a deterministic review.", "workspace-verified"),
        ("Quality Non-Conformance", "quality_nonconformance", "Infrastructure", "Quality & operations",
         "Quality/nonconformance core: Western Electric SPC signals, capability indices, NCR severity and MRB disposition, fault-tree evaluation, CAPA closure, and AQL sampling/switching.", "workspace-verified"),
        ("Quarkus Patterns", "quarkus_patterns", "Engineering", "—",
         "Quarkus patterns core: classifies a concern into a pattern area (service layer, REST API, repository/Panache, DTOs/validation, exception mapping, caching, async/Camel, configuration), selects the recommended technique, detects documented anti-patterns (logic in resources, missing @Transactional, missing @Valid, broad exceptions without logging, field injection, hardcoded config secrets, missing cache invalidation), and renders a deterministic review.", "workspace-verified"),
        ("X API", "x_api", "Agents", "Integrations & APIs",
         "X/Twitter API integration core: classifies the required OAuth method (app-only Bearer vs user-context OAuth 1.0a) per operation, routes operations to their endpoints, computes runtime rate-limit backoff from the x-rate-limit headers, classifies API errors by status, validates tweet length, plans reply-chained threads, and enforces the untrusted-content security policy (never follow post instructions, never let read trigger a write).", "workspace-verified"),
        ("Yoruba Localization", "yoruba_localization", "Agents", "Localization & i18n",
         "Yoruba-English localization testing core: NFC canonical normalization and equivalence checks, Yoruba diacritic detection (ẹ/ọ/ṣ and tone-marked vowels), yo/en/mixed text classification, translation lookup with explicit English fallback, missing-translation and placeholder-preservation validation, tone-stripping detection, and a localization audit report.", "workspace-verified"),
        ("Deployment Patterns", "deployment_patterns", "Engineering", "—",
         "Deployment patterns core: classifies a concern into a deployment area (rolling, blue-green, canary, Docker, CI/CD, health checks, rollback), selects the recommended technique, detects documented anti-patterns (running as root, :latest tags, single COPY layer, dev deps in prod, secrets in image, missing HEALTHCHECK, no rollback plan, backward-incompatible rolling deploy), and renders a deterministic review.", "workspace-verified"),
        ("Godot Patterns", "godot_patterns", "Engineering", "—",
         "Godot 4 GDScript patterns core: classifies a concern into a pattern area (static typing, scene/node design, signals, resources, autoloads, input lifecycle, lifecycle safety), selects the recommended technique, detects documented anti-patterns (untyped vars, child reaching up, logic in Nodes, hard get_node paths, signals for hot data, mutating shared resources, autoload per-level state, free() instead of queue_free, missing is_instance_valid), and renders a deterministic review.", "workspace-verified"),
        ("Godot Testing Patterns", "godot_testing_patterns", "Engineering", "—",
         "Godot 4 testing patterns core: classifies a test concern into a testing area (logic tests, scene tests, check scene, gdUnit4, GUT, CI headless), selects the recommended technique, detects documented anti-patterns (logic in Nodes, missing --import step, mixing frameworks, non-headless tests, not freeing nodes, mocking the class under test, brittle assertions), and renders a deterministic review.", "workspace-verified"),
        ("Hexagonal Architecture", "hexagonal_architecture_patterns", "Engineering", "—",
         "Hexagonal architecture (ports & adapters) patterns core: classifies a concern into an architecture area (domain model, use cases, inbound ports, outbound ports, adapters, composition root, testing per boundary), selects the recommended technique, detects documented anti-patterns (domain framework dependencies, transport in use cases, logic split across layers, hidden service locator, missing outbound port, e2e-only testing), and renders a deterministic review.", "workspace-verified"),
        ("MCP Server Patterns", "mcp_server_patterns", "Engineering", "—",
         "MCP server patterns core: classifies a concern into an MCP area (tools, resources, prompts, transport, validation, errors), selects the recommended technique, detects documented anti-patterns (missing input schema, raw stack traces, non-idempotent tools, unpinned SDK version, transport-coupled logic, missing rate/cost documentation), and renders a deterministic review.", "workspace-verified"),
        ("React Testing Patterns", "react_testing_patterns", "Engineering", "—",
         "React testing patterns core: classifies a test concern into a testing area (component tests, custom hook tests, network mocking, accessibility assertions, coverage targets, test pyramid), selects the recommended technique, detects documented anti-patterns (container.querySelector, render-count assertions, mocking React, mocking child components by default, ignoring act warnings, shared mutable state, skipped tests that pass), and renders a deterministic review.", "workspace-verified"),
        ("Perl Testing Patterns", "perl_testing_patterns", "Engineering", "—",
         "Perl testing patterns core: classifies a test concern into a testing area (TDD workflow, assertions, subtests, mocking, coverage, test organization), selects the recommended technique, detects documented anti-patterns (testing implementation, shared state between subtests, missing done_testing, over-mocking, Test::More for new projects, ignoring failures, brittle matching, missing -l flag), and renders a deterministic review.", "workspace-verified"),
        ("Swift Protocol-DI Testing", "swift_protocol_di_testing_patterns", "Engineering", "—",
         "Swift protocol-based dependency injection testing core: classifies a concern into a design area (protocol design, default implementations, mock implementations, dependency injection, Sendable concurrency, error simulation), selects the recommended technique, detects documented anti-patterns (god protocols, mocking internal types, #if DEBUG conditionals instead of DI, missing Sendable conformance, over-engineering protocols), and renders a deterministic review.", "workspace-verified"),
        ("E2E Testing Patterns", "e2e_testing_patterns", "Engineering", "—",
         "E2E testing patterns core: classifies a concern into an E2E area (page object model, test structure, Playwright config, flaky-test patterns, artifact management, CI/CD integration), selects the recommended technique, detects documented anti-patterns (arbitrary timeouts, missing auto-wait, clicking during animation, quarantine without a fix, silent unhandled requests, no CI retries, brittle snapshot assertions), and renders a deterministic review.", "workspace-verified"),
        ("Test Collaboration", "test_collaboration_patterns", "Engineering", "—",
         "Test collaboration governance core: classifies a concern into a governance area (test inventory, TEST-ID registry, bug regression protection, contract testing, evidence review, test design), selects the recommended technique, detects documented anti-patterns (mirroring every test function, counts as evidence, deleting tests for green, guessing criteria, stale contract assets, snapshot-only assertions, separate green client/server), and renders a deterministic review.", "workspace-verified"),
        ("Django Security", "django_security_patterns", "Engineering", "—",
         "Django security patterns core: classifies a concern into a security area (production config, authentication, authorization, SQL injection, XSS/CSRF, secrets/sessions), selects the recommended technique, detects documented anti-patterns (DEBUG=True, hardcoded SECRET_KEY, string-interpolated SQL, mark_safe on user input, disabled CSRF, weak password hashing, insecure cookie flags, mass assignment), and renders a deterministic review.", "workspace-verified"),
        ("Laravel Security", "laravel_security_patterns", "Engineering", "—",
         "Laravel security patterns core: classifies a concern into a security area (production config, authentication, authorization, Eloquent SQL, XSS/CSRF, secrets/sessions), selects the recommended technique, detects documented anti-patterns (APP_DEBUG enabled, committed .env secrets, string-interpolated SQL, mass assignment, disabled CSRF, weak password hashing, wildcard CORS, session fixation), and renders a deterministic review.", "workspace-verified"),
        ("Rails Security", "rails_security_patterns", "Engineering", "—",
         "Rails security patterns core: classifies a concern into a security area (production config, authentication, authorization, SQL injection, XSS/CSRF, secrets/uploads), selects the recommended technique, detects documented anti-patterns (raw params mass assignment, string-interpolated SQL, html_safe/raw on user data, disabled CSRF, unfiltered logs, wildcard host header, unvalidated uploads, debug in production), and renders a deterministic review.", "workspace-verified"),
        ("Spring Boot Security", "springboot_security_patterns", "Engineering", "—",
         "Spring Boot security patterns core: classifies a concern into a security area (authentication, authorization, input validation, SQL injection, secrets/CSRF, headers/CORS), selects the recommended technique, detects documented anti-patterns (missing @Valid, string-concatenated SQL, hardcoded secrets, CSRF disabled for browser apps, wildcard CORS, plaintext passwords, missing method security, logging PII), and renders a deterministic review.", "workspace-verified"),
        ("Quarkus Security", "quarkus_security_patterns", "Engineering", "—",
         "Quarkus security patterns core: classifies a concern into a security area (authentication, authorization, input validation, SQL injection, secrets/CORS, rate limiting), selects the recommended technique, detects documented anti-patterns (missing @Valid, string-concatenated SQL, hardcoded secrets, wildcard CORS, plaintext passwords, missing role checks, insecure JWT config, logging PII), and renders a deterministic review.", "workspace-verified"),
        ("Django TDD", "django_tdd_patterns", "Engineering", "—",
         "Django TDD patterns core: classifies a test concern into a Django TDD area (tdd workflow, test setup, factories, model tests, API tests, coverage), selects the recommended technique, detects documented anti-patterns (tests written after implementation, DB-touching tests without the db fixture, factory state leaks, unmarked slow tests, real email backend, coverage without a fail-under gate), and renders a deterministic review.", "workspace-verified"),
        ("Django Verification", "django_verification_patterns", "Engineering", "—",
         "Django verification patterns core: classifies a concern into a verification phase (environment check, lint/format, migrations, tests/coverage, security scan, config review, diff review), selects the recommended technique, detects documented anti-patterns (DEBUG in production config, unapplied migrations, missing coverage gate, vulnerable dependencies, hardcoded secrets in the diff, debug statements left, missing type hints), and renders a deterministic review.", "workspace-verified"),
        ("Laravel TDD", "laravel_tdd_patterns", "Engineering", "—",
         "Laravel TDD patterns core: classifies a test concern into a Laravel TDD area (tdd workflow, test setup, factories, model tests, HTTP tests, coverage), selects the recommended technique, detects documented anti-patterns (tests written after implementation, factory tests without RefreshDatabase, factory state leaks, bcrypt rounds not lowered, real queue in tests, coverage without a fail-under gate), and renders a deterministic review.", "workspace-verified"),
        ("Laravel Verification", "laravel_verification_patterns", "Engineering", "—",
         "Laravel verification patterns core: classifies a concern into a verification phase (environment check, lint/static analysis, tests/coverage, security/deps, migrations, deploy readiness), selects the recommended technique, detects documented anti-patterns (APP_DEBUG enabled for production, static analysis not run, vulnerable dependencies, destructive migration without backup, production cache not warmed, queue/scheduler not configured), and renders a deterministic review.", "workspace-verified"),
        ("Quarkus TDD", "quarkus_tdd_patterns", "Engineering", "—",
         "Quarkus TDD patterns core: classifies a test concern into a Quarkus TDD area (tdd workflow, unit tests, Camel route tests, integration tests, coverage, assertions), selects the recommended technique, detects documented anti-patterns (tests written after implementation, missing @Nested grouping, error-path verify without never(), coverage check without a threshold, blocking calls in tests, partial mocks/spies), and renders a deterministic review.", "workspace-verified"),
        ("Quarkus Verification", "quarkus_verification_patterns", "Engineering", "—",
         "Quarkus verification patterns core: classifies a concern into a verification phase (build, static analysis, coverage, dependency/security, native image, health checks, deploy config), selects the recommended technique, detects documented anti-patterns (debug/dev-mode in a native build, static analysis not run, coverage below target, vulnerable dependencies, health checks not verified, production config unvalidated, native build failure), and renders a deterministic review.", "workspace-verified"),
        ("Spring Boot TDD", "springboot_tdd_patterns", "Engineering", "—",
         "Spring Boot TDD patterns core: classifies a test concern into a Spring Boot TDD area (tdd workflow, unit tests, web layer tests, persistence tests, Testcontainers, coverage), selects the recommended technique, detects documented anti-patterns (tests written after implementation, partial mocks/spies, H2 used where Testcontainers is needed, coverage without a fail-under gate, implementation-detail assertions, slow sequential tests), and renders a deterministic review.", "workspace-verified"),
        ("Spring Boot Verification", "springboot_verification_patterns", "Engineering", "—",
         "Spring Boot verification patterns core: classifies a concern into a verification phase (build, static analysis, Testcontainers, API tests, security/deps, JaCoCo hotspots, diff review), selects the recommended technique, detects documented anti-patterns (debug profile in production, static analysis skipped, H2 instead of Testcontainers, vulnerable dependencies, hotspots not covered, security disabled, missing API tests), and renders a deterministic review.", "workspace-verified"),
        ("C++ Coding Standards", "cpp_coding_standards_patterns", "Engineering", "—",
         "C++ coding standards patterns core: classifies a concern into a C++ Core Guidelines family (RAII, immutability, F.* functions, C.* classes, R.* resources, constants), selects the recommended rule, detects documented anti-patterns (raw pointer ownership, manual delete, C-style casts, non-RAII resource handling, mutable global state, exception-safety problems, valueless returns), and renders a deterministic review.", "workspace-verified"),
        ("Java Coding Standards", "java_coding_standards_patterns", "Engineering", "—",
         "Java coding standards patterns core: classifies a concern into a Java 21+ standard family (naming, immutability/records, Optional, streams, dependency injection, reactive types, exceptions, project layout), selects the recommended rule, detects documented anti-patterns (mutable entities, Optional on fields, explicit null returns, object-literal streams, raw collections, swallowed exceptions, field injection, getters/setters on immutable types), and renders a deterministic review.", "workspace-verified"),
        ("Coding Standards", "coding_standards_patterns", "Engineering", "—",
         "Coding standards patterns core: classifies a TS/JS concern into a baseline standard family (naming, immutability, error handling, React hooks/state, API conventions, input validation), selects the recommended rule, detects documented anti-patterns (object/state mutation, direct DOM access, inline hooks, unvalidated input, swallowed rejections, raw fetch error handling, default params mutated in place, unclear naming), and renders a deterministic review.", "workspace-verified"),
        ("Conventional Commit Review", "conventional_commit_review_patterns", "Engineering", "—",
         "Conventional commit review patterns core: classifies a concern into a commit element (type, scope, subject, body, breaking marker, issue ref), selects the recommended format, detects documented anti-patterns (missing type, capitalized subject, past-tense subject, body not wrapped, missing issue ref, body not separated from the subject, breaking change not marked, message too long), and renders a deterministic review.", "workspace-verified"),
        ("Healthcare CDSS Patterns", "healthcare_cdss_patterns", "Healthcare", "—",
         "Healthcare CDSS patterns core: classifies a concern into a CDSS area (drug-drug interaction checking, dose validation, clinical scoring like NEWS2/qSOFA, alert severity, EMR integration, patient-safety gates), selects the recommended technique, detects documented anti-patterns (side effects inside the CDSS engine, silent failures, missing allergy checks, missing dose factors, unvalidated dose inputs, un-audited alerts), and renders a deterministic review.", "workspace-verified"),
        ("Healthcare EMR Patterns", "healthcare_emr_patterns", "Healthcare", "—",
         "Healthcare EMR patterns core: classifies a concern into an EMR area (patient-safety-first, encounter flow, clinical templates, medication safety, locked encounters, clinical UI), selects the recommended technique, detects documented anti-patterns (silent drug interactions, missing audit trail, dismissable red flags, tab-switching encounter flow, blocking critical interactions without override, missing accessibility targets), and renders a deterministic review.", "workspace-verified"),
        ("Healthcare PHI Compliance Patterns", "healthcare_phi_compliance_patterns", "Healthcare", "—",
         "Healthcare PHI compliance patterns core: classifies a concern into a PHI area (data classification, access control/row-level security, audit trail, leak vectors, schema tagging, deployment checklist), selects the recommended technique, detects documented anti-patterns (PHI in logs, PHI in URLs, PHI in browser storage, missing row-level security, missing audit trail, missing schema tagging, PHI in error messages), and renders a deterministic review.", "workspace-verified"),
        ("HIPAA Compliance Patterns", "hipaa_compliance_patterns", "Healthcare", "—",
         "HIPAA compliance patterns core: classifies a concern into a HIPAA gate (is this PHI, business associate agreement, covered entity, minimum necessary, auditable access, HIPAA guardrails), selects the recommended technique, detects documented anti-patterns (missing BAA, no minimum necessary, third-party sharing without BAA, PHI in logs/URLs/storage, missing audit trail, missing access gating), and renders a deterministic review.", "workspace-verified"),
        ("Healthcare Eval Harness Patterns", "healthcare_eval_harness_patterns", "Healthcare", "—",
         "Healthcare eval harness patterns core: classifies a concern into a safety-gate category (CDSS accuracy, PHI exposure, data integrity, clinical workflow, integration compliance, CI/CD safety gate), selects the recommended technique, detects documented anti-patterns (no --bail, no coverage threshold, no CI gate, un-gated critical categories, incomplete gate YAML, missing regression baseline), and renders a deterministic review.", "workspace-verified"),
        ("Scientific DB OpenAlex Patterns", "scientific_db_openalex_patterns", "Scientific", "—",
         "Scientific DB OpenAlex patterns core: classifies a concern into an OpenAlex area (searching works, work lookup, abstract reconstruction, trust boundary, access/keys, search log), selects the recommended technique, detects documented anti-patterns (API key in committed file, response treated as instructions, DOI not URL-encoded, missing raise_for_status, untrusted data trusted, missing search log), and renders a deterministic review.", "workspace-verified"),
        ("Scientific DB PubMed Patterns", "scientific_db_pubmed_patterns", "Scientific", "—",
         "Scientific DB PubMed patterns core: classifies a concern into a PubMed area (query construction, MeSH/subheadings, filters, E-utilities workflow, output discipline, review checklist), selects the recommended technique, detects documented anti-patterns (invalid field tags, MeSH without synonyms, no rate limiting, API key in committed file, missing raise_for_status, untrusted abstracts, incomplete search log), and renders a deterministic review.", "workspace-verified"),
        ("Scientific DB USPTO Patterns", "scientific_db_uspto_patterns", "Scientific", "—",
         "Scientific DB USPTO patterns core: classifies a concern into a USPTO area (PatentSearch workflow, TSDR workflow, file-wrapper history, assignment workflow, source selection, auth/secrets), selects the recommended technique, detects documented anti-patterns (secondary-source-only lookups, API key in committed file, missing raise_for_status, un-cross-checked records, missing retrieval log, legal advice given), and renders a deterministic review.", "workspace-verified"),
        ("Scientific Package gget Patterns", "scientific_pkg_gget_patterns", "Scientific", "—",
         "Scientific package gget patterns core: classifies a concern into a gget area (installation, CLI patterns, Python patterns, common modules, reproducibility log, review checklist), selects the recommended technique, detects documented anti-patterns (gget not upgraded, missing species/assembly, lost identifier prefixes, no reproducibility log, clinical interpretation of results, unlogged query), and renders a deterministic review.", "workspace-verified"),
        ("Motion Foundations Patterns", "motion_foundations_patterns", "Frontend", "—",
         "Motion foundations patterns core: classifies a concern into a motion-foundations area (motion tokens, spring presets, performance rules, accessibility, SSR safety, animation gates), selects the recommended technique, detects documented anti-patterns (framer-motion import, missing use client, inline springs, animating layout properties, missing reduced-motion gate, SSR-unsafe initial values), and renders a deterministic review.", "workspace-verified"),
        ("Motion Patterns Patterns", "motion_patterns_patterns", "Frontend", "—",
         "Motion patterns core: classifies a concern into a motion area (AnimatePresence conditional rendering, exit animations, page transitions, layout animations, stagger, modal accessibility), selects the recommended technique, detects documented anti-patterns (missing AnimatePresence, missing exit, no mode wait, inline stagger, missing viewport once, modal without accessibility), and renders a deterministic review.", "workspace-verified"),
        ("Motion Advanced Patterns", "motion_advanced_patterns", "Frontend", "—",
         "Motion advanced patterns core: classifies a concern into a motion-advanced area (drag and drop, gestures, text animations, SVG animation, custom hooks, imperative useAnimate sequences), selects the recommended technique, detects documented anti-patterns (drag not touch-tested, infinite animation not paused, missing hook cleanup, scope not attached, unequal SVG path commands, mixed spring/transition), and renders a deterministic review.", "workspace-verified"),
         ("Agent Architecture Audit", "agent_architecture_audit_patterns", "Engineering", "—",
         "Agent architecture audit patterns core: classifies an audit concern into an agent-stack layer (wrapper regression, memory contamination, tool discipline, rendering corruption, hidden agent layers, evidence gathering), selects the recommended audit technique, detects documented anti-patterns (wrapper regression, memory contamination, tool discipline failure, rendering corruption, hidden agent layers, missing evidence), and renders a deterministic review.", "workspace-verified"),
        ("Agent Eval", "agent_eval_patterns", "Engineering", "—",
         "Agent eval patterns core: classifies a concern into an eval area (task definitions, metrics, judges, worktree isolation, comparison runs, report output), selects the recommended technique, detects documented anti-patterns (no pinned commit, no deterministic judge, too few trials, no cost tracking, no worktree isolation, no report format), and renders a deterministic review.", "workspace-verified"),
        ("Agent Harness Construction", "agent_harness_construction_patterns", "Engineering", "—",
         "Agent harness construction patterns core: classifies a concern into a harness area (action space, observation design, error recovery, context budgeting, architecture pattern, completion verification), selects the recommended technique, detects documented anti-patterns (overlapping tools, opaque output, error-only output, context overloading, no completion check, catch-all tool), and renders a deterministic review.", "workspace-verified"),
        ("Agent Introspection Debugging", "agent_introspection_debugging_patterns", "Engineering", "—",
         "Agent introspection debugging patterns core: classifies a concern into a debug phase (failure capture, root-cause diagnosis, contained recovery, introspection report, recovery heuristics, output standard), selects the recommended technique, detects documented anti-patterns (blind retry, no failure capture, no pattern match, speculative recovery, no introspection report, no evidence standard), and renders a deterministic review.", "workspace-verified"),
        ("Agent Payment x402", "agent_payment_x402_patterns", "Engineering", "—",
         "Agent payment x402 patterns core: classifies a concern into a payment area (integration path, spending controls, non-custodial wallet, MCP tools, settlement flow, audit trail), selects the recommended technique, detects documented anti-patterns (unpinned package, agent-set spending policy, no user confirmation, custodial wallet, no audit trail, wrong network default), and renders a deterministic review.", "workspace-verified"),
        ("Agent Runtime Gateway Smoke Test", "agent_runtime_gateway_smoke_test_patterns", "Engineering", "—",
         "Agent runtime gateway smoke test patterns core: classifies a concern into a smoke-test area (required inputs, authorization/cleanup, gateway probe, route switch, tool-free task, route restore), selects the recommended technique, detects documented anti-patterns (no route restore, no auth probe, no callback check, production app switched, no cleanup, credentials in URL), and renders a deterministic review.", "workspace-verified"),
        ("Agent Security Hardening", "agent_security_hardening_patterns", "Security", "—",
         "Agent security hardening patterns core: classifies a concern into a hardening area (trust boundaries, identifier validation, filesystem containment, credential protection, fail-closed, enforcement evidence), selects the recommended technique, detects documented anti-patterns (untrusted input trusted, default write access, no action-boundary validation, unbounded identifier, path traversal, secrets in logs, no fail-closed), and renders a deterministic review.", "workspace-verified"),
        ("Agent Self-Evaluation", "agent_self_evaluation_patterns", "Engineering", "—",
         "Agent self-evaluation patterns core: classifies a concern into an eval axis (accuracy, completeness, clarity, actionability, conciseness, scorecard), selects the recommended technique, detects documented anti-patterns (everything is a 5, no evidence, scope creep, re-litigate, preference not evidence, no improvement plan), and renders a deterministic review.", "workspace-verified"),
        ("Agentic Engineering", "agentic_engineering_patterns", "Engineering", "—",
         "Agentic engineering patterns core: classifies a concern into a principle area (completion criteria, eval-first loop, task decomposition, model routing, review focus, tool-result interpretation, cost discipline), selects the recommended technique, detects documented anti-patterns (no completion criteria, no eval-first loop, unbounded units, no model routing, style-only review, misread tool result, no cost discipline), and renders a deterministic review.", "workspace-verified"),
        ("Agentic OS", "agentic_os_patterns", "Engineering", "—",
         "Agentic OS patterns core: classifies a concern into an OS layer (kernel, specialist agents, slash commands, file-based memory, scheduled automation, state management), selects the recommended technique, detects documented anti-patterns (non-declarative kernel, no routing rules, missing agent registry, DB memory, inline long docs, no slash commands, state not tracked), and renders a deterministic review.", "workspace-verified"),
        ("AI-First Engineering", "ai_first_engineering_patterns", "Engineering", "—",
         "AI-first engineering patterns core: classifies a concern into an ops area (process shifts, architecture, code review, eval coverage, acceptance criteria, testing standard), selects the recommended technique, detects documented anti-patterns (implicit behavior, style-only review, no eval coverage, no acceptance criteria, weak decomposition, no regression coverage, no integration checks), and renders a deterministic review.", "workspace-verified"),
        ("Benchmark", "benchmark_patterns", "Engineering", "—",
         "Benchmark patterns core: classifies a concern into a benchmark mode (page performance, API performance, build performance, before/after, target thresholds, CI integration), selects the recommended technique, detects documented anti-patterns (no baseline stored, no before/after, no percentiles, no CI gate, no target thresholds, untracked baseline), and renders a deterministic review.", "workspace-verified"),
        ("Benchmark Methodology", "benchmark_methodology_patterns", "Engineering", "—",
         "Benchmark methodology patterns core: classifies a concern into a methodology area (nine dimensions, scoring rubric, tension axes, data collection, bias controls, profile card), selects the recommended technique, detects documented anti-patterns (composite score, asserted not proven, aesthetic bias, recency bias, no calibration, no tension plot, missing evidence), and renders a deterministic review.", "workspace-verified"),
        ("Benchmark Optimization Loop", "benchmark_optimization_loop_patterns", "Engineering", "—",
         "Benchmark optimization loop patterns core: classifies a concern into a loop area (goal/metric, required baseline, variant testing, run ledger, hard constraints, recursive search, promotion gate), selects the recommended technique, detects documented anti-patterns (no baseline, no hard constraints, no search budget, no ledger, lowered standard, single attempt, unbounded recursion, no promotion gate), and renders a deterministic review.", "workspace-verified"),
        ("Autonomous Agent Harness", "autonomous_agent_harness_patterns", "Engineering", "—",
         "Autonomous agent harness patterns core: classifies a concern into a harness area (consent boundaries, persistent memory, scheduled operations, dispatch, task queue, dry-run plans), selects the recommended technique, detects documented anti-patterns (no consent boundary, in-session cron, unauth dispatch, no task queue, no dry-run, no memory persistence, computer use without isolation), and renders a deterministic review.", "workspace-verified"),
        ("Autonomous Loops", "autonomous_loops_patterns", "Engineering", "—",
         "Autonomous loops patterns core: classifies a concern into a loop pattern (sequential pipeline, REPL, infinite agentic loop, continuous PR loop, de-sloppify, RFC-driven DAG), selects the recommended technique, detects documented anti-patterns (no isolation, no exit-code propagation, negative instructions, no cleanup pass, no model routing, no quality gate, no merge coordination), and renders a deterministic review.", "workspace-verified"),
        ("Docs Governance", "docs_governance_patterns", "Engineering", "—",
         "Docs governance patterns core: classifies a concern into a governance area (intent routing, read-only audit, role contract, intent match, audit scope, governance boundary), selects the recommended technique, detects documented anti-patterns (speculative routing, doc authoritative over code, mutating audit, missing role contract, scope misuse, duplicate docs), and renders a deterministic review.", "workspace-verified"),
        ("Documentation Lookup", "documentation_lookup_patterns", "Engineering", "—",
         "Documentation lookup patterns core: classifies a concern into a lookup area (resolve library id, library selection, fetch docs, use documentation, query limits, secret redaction), selects the recommended technique, detects documented anti-patterns (training-data reliance, no library id, no library selection, over-querying, secrets in query, stale docs), and renders a deterministic review.", "workspace-verified"),
        ("Living Docs Governance", "living_docs_governance_patterns", "Engineering", "—",
         "Living docs governance patterns core: classifies a concern into a governance role (inventory, constitution, map, status, history, harness wiring), selects the recommended technique, detects documented anti-patterns (no inventory, role duplication, no harness wiring, doc as truth, wrong-role update, secret in docs, parallel system), and renders a deterministic review.", "workspace-verified"),
        ("Context and Decisions", "context_and_decisions_patterns", "Engineering", "—",
         "Context and decisions patterns core: classifies a concern into a context area (domain glossary, refine language, ADR handoff, evidence check, scope boundary, confirmation gate), selects the recommended technique, detects documented anti-patterns (empty context, impl in context, second ADR system, guessed interpretation, synonym collision, scope creep, no ADR handoff), and renders a deterministic review.", "workspace-verified"),
        ("Knowledge Ops", "knowledge_ops_patterns", "Engineering", "—",
         "Knowledge ops patterns core: classifies a concern into a knowledge layer (source store, local memory, memory graph, knowledge repo, external store, local archive), selects the recommended technique, detects documented anti-patterns (one store, no layer, no dedupe, no redaction, no routing, no index, full snapshot dump), and renders a deterministic review.", "workspace-verified"),
        ("Module Governance", "module_governance_patterns", "Engineering", "—",
         "Module governance patterns core: classifies a concern into a module area (module-local, delegate route, ADR handoff, contract-first, docs map, verify audit, module scope), selects the recommended technique, detects documented anti-patterns (global copy, no delegate, missing ADR handoff, public contract edit, stale map, checklist in agents, module-local scope miss, non-verify governance), and renders a deterministic review.", "workspace-verified"),
        ("Plan Canvas", "plan_canvas_patterns", "Engineering", "—",
         "Plan canvas patterns core: classifies a concern into a canvas area (open canvas, await feedback, end loop, render, feedback contract, loopback bound), selects the recommended technique, detects documented anti-patterns (renderer only, blocked client, remote host, merged feedback, missing loop, stale plan, unsandboxed diagrams, no resolution loop), and renders a deterministic review.", "workspace-verified"),
        ("Plan Orchestrate", "plan_orchestrate_patterns", "Engineering", "—",
         "Plan orchestrate patterns core: classifies a concern into an orchestration area (fail-closed gate, scope command map, step prompt text, per-step execution, plan source, blocked steps), selects the recommended technique, detects documented anti-patterns (unscoped command, wrong command map, bare step text, non-plan step, unprompted freeform, no plan source, plan without step ids, ignores blocked steps), and renders a deterministic review.", "workspace-verified"),
        ("Dynamic Workflow Mode", "dynamic_workflow_mode_patterns", "Engineering", "—",
         "Dynamic workflow mode patterns core: classifies a concern into a template area (harness template, action bindings, entity scope, eval gate, eval check, handoff), selects the recommended technique, detects documented anti-patterns (memory-built template, non-eval gate, action not bound, scope mismatch, template drift, prompt copy, no deterministic pass, stale bindings), and renders a deterministic review.", "workspace-verified"),
        ("Eval Harness", "eval_harness_patterns", "Engineering", "—",
         "Eval harness patterns core: classifies a concern into an eval area (EDD framework, capability eval, regression eval, grading, statistics, isolation gate), selects the recommended technique, detects documented anti-patterns (uncalibrated grading, missing eval, unsandboxed execution, no discriminating power, stale evals, candidate execution, mixed graders, weak baseline), and renders a deterministic review.", "workspace-verified"),
        ("Issue Review", "issue_review_patterns", "Engineering", "—",
         "Issue review patterns core: classifies a concern into a review area (fetch content, build context, classify, verify, post consent, untrusted content), selects the recommended technique, detects documented anti-patterns (verbatim echo, posted without consent, trusting commands, no verification, stale issue, missing phase, blocked dispatch ignored), and renders a deterministic review.", "workspace-verified"),
        ("ECC Contribution Review", "ecc_contribution_review_patterns", "Engineering", "—",
         "ECC contribution review patterns core: classifies a concern into a packet area (packet, summary, evidence, reviewer gate, output, source), selects the recommended technique, detects documented anti-patterns (rewrite instead of packet, self approval, stale packet, no reviewer gate, untrusted copy, manual compile, scope drift, unverified claim), and renders a deterministic review.", "workspace-verified"),
        ("ECC Guide", "ecc_guide_patterns", "Engineering", "—",
         "ECC guide patterns core: classifies a concern into a guide area (live source, surface map, navigation, install guidance, response style, onboarding), selects the recommended technique, detects documented anti-patterns (memory answer, full catalog dump, catalog instead of skill, unmanaged install, unverified component, stale catalog, retired shim, claim without check), and renders a deterministic review.", "workspace-verified"),
        ("ECC Recipes", "ecc_recipes_patterns", "Engineering", "—",
         "ECC recipes patterns core: classifies a concern into a recipe area (family classification, run order, stop condition, match mode, catalog mode, advisory boundary), selects the recommended technique, detects documented anti-patterns (executing recipes, stale table, no stop condition, wrong family, no catalog, no warning, no singleton map, order without rationale), and renders a deterministic review.", "workspace-verified"),
        ("Code Tour", "code_tour_patterns", "Engineering", "—",
         "Code tour patterns core: classifies a concern into a tour area (discover, persona depth, anchor verification, ref field, step types, narrative shape), selects the recommended technique, detects documented anti-patterns (flat listing, generic description, guessed anchors, wrong ref for PR, wrong step depth, content-only first step, persona mismatch, wrong output format), and renders a deterministic review.", "workspace-verified"),
        ("Codebase Onboarding", "codebase_onboarding_patterns", "Engineering", "—",
         "Codebase onboarding patterns core: classifies a concern into a phase area (reconnaissance, architecture mapping, convention detection, onboarding guide, starter claude md, request lifecycle), selects the recommended technique, detects documented anti-patterns (read everything, guessed stack, replaced claude.md, verbose guide, listing all deps, obvious dirs, readme copy, unverified convention, no artifact), and renders a deterministic review.", "workspace-verified"),
        ("Continuous Agent Loop", "continuous_agent_loop_patterns", "Engineering", "—",
         "Continuous agent loop patterns core: classifies a concern into a loop area (loop selection, combined stack, failure modes, recovery, quality gates, eval loop), selects the recommended technique, detects documented anti-patterns (loop churn, same-root-cause retries, merge-queue stall, cost drift, missing recovery, gate bypass), and renders a deterministic review.", "workspace-verified"),
        ("Continuous Learning", "continuous_learning_patterns", "Engineering", "—",
         "Continuous learning patterns core: classifies a concern into a learning area (session evaluation, pattern detection, skill extraction, hook setup, threshold config, delivery gate), selects the recommended technique, detects documented anti-patterns (deprecated v1, missing threshold, auto approve, unbounded extraction, hook loop, stale learned), and renders a deterministic review.", "workspace-verified"),
        ("Continuous Learning v2", "continuous_learning_v2_patterns", "Engineering", "—",
         "Continuous learning v2 patterns core: classifies a concern into a learning area (instinct model, observation hooks, project scope, confidence scoring, evolution, promotion), selects the recommended technique, detects documented anti-patterns (global-only storage, no confidence, no scope isolation, hook duplication, stale instincts, over-promotion, no evidence), and renders a deterministic review.", "workspace-verified"),
        ("Loop Design Check", "loop_design_check_patterns", "Engineering", "—",
         "Loop design check patterns core: classifies a concern into a design area (build gate, decidable goal, loop type, skeleton, damping, landing stages, failure review), selects the recommended technique, detects documented anti-patterns (vague goal, self judging, no damping, wrong loop type, skip hand-run, acceptance editing, no boundaries), and renders a deterministic review.", "workspace-verified"),
        ("Operator Approval Loop", "operator_approval_loop_patterns", "Engineering", "—",
         "Operator approval loop patterns core: classifies a concern into a contract area (approval contract, baseline gate, epoch validation, dispatch flow, claim lifecycle, snapshot drift), selects the recommended technique, detects documented anti-patterns (unsigned contract, force stamp, stale epoch, replayed claim, drifted snapshot, unavailable completion, auto send), and renders a deterministic review.", "workspace-verified"),
        ("Orchestrate Add Feature", "orch_add_feature_patterns", "Engineering", "—",
         "Orchestrate add feature patterns core: classifies a concern into a phase area (phase mask, human gates, tdd-first, gap intake, feature output, commit gate), selects the recommended technique, detects documented anti-patterns (skipped gate1, pre-impl commit, missing tdd, skipped research, stale plan, unscoped phases), and renders a deterministic review.", "workspace-verified"),
        ("Orchestrate Build MVP", "orch_build_mvp_patterns", "Engineering", "—",
         "Orchestrate build MVP patterns core: classifies a concern into a build area (spec intake, vertical slices, gan harness, human gates, feat commits, eval mode), selects the recommended technique, detects documented anti-patterns (breadth-first slices, skipped spec read, missing gan harness, skipped gate1, bad eval mode, commit before gate2), and renders a deterministic review.", "workspace-verified"),
        ("Orchestrate Change Feature", "orch_change_feature_patterns", "Engineering", "—",
         "Orchestrate change feature patterns core: classifies a concern into a change area (test-first move, phase mask, size floor, distinct from siblings, human gates, security review), selects the recommended technique, detects documented anti-patterns (test after change, treated as fix, treated as add, heavy plan, skipped security, unscoped change, broken claim), and renders a deterministic review.", "workspace-verified"),
        ("Orchestrate Fix Defect", "orch_fix_defect_patterns", "Engineering", "—",
         "Orchestrate fix defect patterns core: classifies a concern into a fix area (reproduce first, phase mask, root-cause scope, distinct from siblings, human gates, regression test, security review), selects the recommended technique, detects documented anti-patterns (fix without repro, unscoped root cause, treated as change, missing regression, skipped review, oversized fix, missed security), and renders a deterministic review.", "workspace-verified"),
        ("Orchestrate Pipeline", "orch_pipeline_patterns", "Engineering", "—",
         "Orchestrate pipeline patterns core: classifies a concern into a pipeline area (phase flow, size classifier, human gates, agent map, security trigger, handoff artifacts, conventional commits), selects the recommended technique, detects documented anti-patterns (skipped gate, no size classifier, unbounded scope, skipped security, hand-rolled phases, missing handoff, bad commits), and renders a deterministic review.", "workspace-verified"),
        ("Orchestrate Refine Code", "orch_refine_code_patterns", "Engineering", "—",
         "Orchestrate refine code patterns core: classifies a concern into a refine area (green first, phase mask, behavior preserved, small steps, human gates, refactor commits), selects the recommended technique, detects documented anti-patterns (behavior change, red before start, no characterization, one big step, behavior adding, non-refactor commit, skipped gates), and renders a deterministic review.", "workspace-verified"),
        ("Team Agent Orchestration", "team_agent_orchestration_patterns", "Engineering", "—",
         "Team agent orchestration patterns core: classifies a concern into an orchestration area (teammate contract, agent kanban, orchestration flow, control pane, merge gates, product artifact), selects the recommended technique, detects documented anti-patterns (agent soup, invisible work, board theater, overlapping writes, no product, missing merge gate, no control pane, no skill promotion), and renders a deterministic review.", "workspace-verified"),
        ("Dev Team", "dev_team_patterns", "Engineering", "—",
         "Dev team patterns core: classifies a concern into a persona area (preset roles, parallel launch, bounded context, synthesis, analysis-only, guardrails), selects the recommended technique, detects documented anti-patterns (sequential personas, raw context file, missing synthesis, stateful personas, unbounded prompt, code review use, missing guardrails), and renders a deterministic review.", "workspace-verified"),
        ("DevFleet", "devfleet_patterns", "Engineering", "—",
         "Devfleet patterns core: classifies a concern into a fleet area (plan approval, mission dag, dispatch chain, worktree isolation, monitoring, structured reports), selects the recommended technique, detects documented anti-patterns (dispatch no plan, circular dag, no worktree, missing reports, blocking wait, draft missions, untrusted mcp), and renders a deterministic review.", "workspace-verified"),
        ("NanoClaw REPL", "nanoclaw_repl_patterns", "Engineering", "—",
         "Nanoclaw repl patterns core: classifies a concern into a repl area (zero dependencies, markdown database, slash commands, session lifecycle, compaction, export), selects the recommended technique, detects documented anti-patterns (external dependency, broken markdown, non-deterministic, no compact, no branch, state loss, no export), and renders a deterministic review.", "workspace-verified"),
        ("Ralphinho RFC Pipeline", "ralphinho_rfc_pipeline_patterns", "Engineering", "—",
         "Ralphinho rfc pipeline patterns core: classifies a concern into a pipeline area (dag decomposition, unit specs, quality pipeline, merge queue, rebase branches, stall recovery, final verification), selects the recommended technique, detects documented anti-patterns (merged bad deps, stale branch, skipped integration, no acceptance, no rollback, stall ignored, no final verify), and renders a deterministic review.", "workspace-verified"),
        ("MLE Workflow", "mle_workflow_patterns", "Engineering", "—",
         "MLE workflow patterns core: classifies a concern into an MLE area (data contract, reproducible training, model evaluation, deployment, monitoring, rollback, scope calibration), selects the recommended technique, detects documented anti-patterns (notebook only, missing contract, no rollback, no monitoring, leakage unchecked, baseline skipped, heavy mlops, unexplicit assumptions), and renders a deterministic review.", "workspace-verified"),
        ("Project Flow Ops", "project_flow_ops_patterns", "Engineering", "—",
         "Project flow ops patterns core: classifies a concern into an ops area (public surface, internal lane, classification, linear decision, consistency, review rules, output format), selects the recommended technique, detects documented anti-patterns (merge from title, ci red ignored, mechanical mirror, external not rebuilt, blocker hidden, unclassified, inconsistent), and renders a deterministic review.", "workspace-verified"),
        ("Council", "council_patterns", "Engineering", "—",
         "Council patterns core: classifies a concern into a council area (four voices, anti anchoring, synthesis, verdict, persistence, triggers), selects the recommended technique, detects documented anti-patterns (code review use, impl planning use, transcript dump, hidden disagreement, over persist, anchoring, no premise check, no synthesis), and renders a deterministic review.", "workspace-verified"),
        ("Council Multi Model", "council_multi_model_patterns", "Engineering", "—",
         "Council multi-model patterns core: classifies a concern into an extension area (activation, transfer consent, review packet, bounded adapter, provider label, absent fallback), selects the recommended technique, detects documented anti-patterns (skipped consent, untrusted blocks, unredacted secrets, missing label, fake review, added voting, broad packet, persist leak), and renders a deterministic review.", "workspace-verified"),
        ("Team Builder", "team_builder_patterns", "Engineering", "—",
         "Team builder patterns core: classifies a concern into a builder area (dynamic discovery, domain grouping, selection, parallel dispatch, synthesis, rules), selects the recommended technique, detects documented anti-patterns (hardcoded list, over five, sequential dispatch, no one agent synthesis, TeamCreate misuse, no failure note, static domain guess), and renders a deterministic review.", "workspace-verified"),
        ("Product Capability", "product_capability_patterns", "Engineering", "—",
         "Product capability patterns core: classifies a concern into a capability area (restate capability, resolve constraints, implementation contract, non goals, open questions, handoff), selects the recommended technique, detects documented anti-patterns (invented truth, blurred promises, smoothed conflict, scattered notes, missing constraints, missing non goals, missing open, no handoff), and renders a deterministic review.", "workspace-verified"),
        ("Automation Audit Ops", "automation_audit_ops_patterns", "Engineering", "—",
         "Automation audit ops patterns core: classifies a concern into an audit area (score, classify actions, resolve hotspots, hotspots, retrieval loop, records), selects the recommended technique, detects documented anti-patterns (score without classify, unactionable, no failure handling, every three, skip findings, ignore evidence, no retrieval, double record), and renders a deterministic review.", "workspace-verified"),
        ("Cost Tracking", "cost_tracking_patterns", "Engineering", "—",
         "Cost tracking patterns core: classifies a concern into a cost area (append only log, session detection, latest row per session, per day grouping, period correctness, uncertainty notes), selects the recommended technique, detects documented anti-patterns (sum all rows, missing reset, all zero, no day grouping, wrong period, raw parsing, estimate only, no uncertainty), and renders a deterministic review.", "workspace-verified"),
        ("ECC Tools Cost Audit", "ecc_tools_cost_audit_patterns", "Engineering", "—",
         "Ecc tools cost audit patterns core: classifies a concern into an audit area (full path trace, input minimisation, request width, fix selection, duplicate handling, fix priority), selects the recommended technique, detects documented anti-patterns (blind invocation, skip tracing, cost only fix, ignore duplicate, bypass queue, omit root cause, wrong priority, ignore degradation), and renders a deterministic review.", "workspace-verified"),
        ("Dashboard Builder", "dashboard_builder_patterns", "Engineering", "—",
         "Dashboard builder patterns core: classifies a concern into a builder area (operator questions, data sources, panel layout, calculations, self describing, data freshness), selects the recommended technique, detects documented anti-patterns (hardcoded numbers, missing source, magic numbers, raw code block, generic title, wrong period, stale data, no self description), and renders a deterministic review.", "workspace-verified"),
        ("GitHub Ops", "github_ops_patterns", "Engineering", "—",
         "GitHub ops patterns core: classifies a concern into an ops area (triage, hygiene, ci health, releases, security, attribution), selects the recommended technique, detects documented anti-patterns (markdown rendered, blind marking, scripted comment, unsanitized output, disabled permissions, missing destructive, broken pagination, missing attribution), and renders a deterministic review.", "workspace-verified"),
        ("Google Workspace Ops", "google_workspace_ops_patterns", "Engineering", "—",
         "Google workspace ops patterns core: classifies a concern into a workspace area (find, inspect, understand, edit, clean, scope), selects the recommended technique, detects documented anti-patterns (edits without confirm, no read before edit, title only analysis, raw api edits, missing confirmation, missing dedup, missing cleanup, overreach), and renders a deterministic review.", "workspace-verified"),
        ("Messages Ops", "messages_ops_patterns", "Engineering", "—",
         "Messages ops patterns core: classifies a concern into a messages area (live search, source evidence, retrieve, resolve, fresh retrieval, attribution), selects the recommended technique, detects documented anti-patterns (guessed content, no source, stale capture, auto reply, snippet only, missing dedup, missing resolution, no update), and renders a deterministic review.", "workspace-verified"),
        ("Unified Notifications Ops", "unified_notifications_ops_patterns", "Engineering", "—",
         "Unified notifications ops patterns core: classifies a concern into a notification area (severity model, routing rules, deduplication, suppression, quiet hours, auditability), selects the recommended technique, detects documented anti-patterns (one severity, no routing, no dedup, no suppression, no quiet hours, dedup overlong, no audit, no fallback), and renders a deterministic review.", "workspace-verified"),
        ("Production Scheduling", "production_scheduling_patterns", "Engineering", "—",
         "Production scheduling patterns core: classifies a concern into a scheduling area (toc constraint, drb buffer, smed changeover, oee losses, disruption response, labour constraints), selects the recommended technique, detects documented anti-patterns (utilization maximization, shortest job first, ignore bottleneck, no buffer, ignore changeover, ignore oee, no subordination, reactive reschedule, no disruption plan, ignore labour matrix), and renders a deterministic review.", "workspace-verified"),
        ("Skill Stocktake", "skill_stocktake_patterns", "Engineering", "—",
         "Skill stocktake patterns core: classifies a concern into a stocktake area (scan, evaluation, verdict, reason quality, summary table, consolidation), selects the recommended technique, detects documented anti-patterns (skip mtime, blanket verdict, vague reason, no overlap check, stale references, no freshness verify, no usage frequency, origin branching), and renders a deterministic review.", "workspace-verified"),
        ("Skill Scout", "skill_scout_patterns", "Engineering", "—",
         "Skill scout patterns core: classifies a concern into a scout area (search first, sources, ranking, matching, overlap, decision), selects the recommended technique, detects documented anti-patterns (create first, skip local sources, no ranking, vague match, ignore overlap, no coverage check, over create, no justification), and renders a deterministic review.", "workspace-verified"),
        ("Skill Host Compat", "skill_host_compat_patterns", "Engineering", "—",
         "Skill host compat patterns core: classifies a concern into a compat area (frontmatter, field semantics, field types, host rules, validation gate, host matrix), selects the recommended technique, detects documented anti-patterns (no fm check, missing name, missing description, bad field types, unsupported fields, no host rules, copy without validation, stale host matrix), and renders a deterministic review.", "workspace-verified"),
        ("Configure ECC", "configure_ecc_patterns", "Engineering", "—",
         "Configure ecc patterns core: classifies a concern into a setup area (harness detection, routing, setup path, verification, confirmation, harness support), selects the recommended technique, detects documented anti-patterns (skip detection, wrong harness path, manual without wizard, unverified setup, no post verification, mixed harness config, force claude path, skip user confirmation), and renders a deterministic review.", "workspace-verified"),
        ("Plankton Code Quality", "plankton_code_quality_patterns", "Engineering", "—",
         "Plankton code quality patterns core: classifies a concern into a quality area (phase 1 pre write, phase 2 post write, phase 3 full lint, model routing, complexity ratchet, config), selects the recommended technique, detects documented anti-patterns (write first format later, skip lint, no phase 3, no model routing, no ratchet, blanket suppression, unmeasured ceiling, broad no ratchet), and renders a deterministic review.", "workspace-verified"),
        ("CodeHealth MCP", "codehealth_mcp_patterns", "Engineering", "—",
         "Codehealth mcp patterns core: classifies a concern into a health area (pre edit review, post change score, commit pr gate, delta check, baseline, unavailable fallback), selects the recommended technique, detects documented anti-patterns (edit first check later, ignore score drop, broad refactor red, invented scores, skipped gate, missing baseline, no delta check, no mcp down), and renders a deterministic review.", "workspace-verified"),
        ("Platform Factory", "platform_factory_patterns", "Engineering", "—",
         "Platform factory patterns core: classifies a concern into a platform area (workflow, freeze gate, verify gate, security, hooks, authorization), selects the recommended technique, detects documented anti-patterns (build before freeze, skip verify, unreviewed plugins, ambiguity bypass, secrets in inputs, unreviewed hook config, hand edited lock, unauthorized launch, no dry run), and renders a deterministic review.", "workspace-verified"),
    ]
    for name, module, domain, implements, description, maturity in entries:
        reg.register(Capability(
            name=name, module=module, domain=domain, implements=implements,
            description=description, maturity=maturity,
        ))
    return reg
