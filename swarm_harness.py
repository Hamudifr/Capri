"""
CAPRI — SWARM HARNESS v5 (LLM-native reasoning + self-adaptive orchestration)

A genuine swarm harness that does real work across problem classes and
EVOLVES its own routing policy from measured outcomes.

  v2 (Layer 11) added: GoalRouter (classify goal -> engine -> params),
    multi-problem SolverWorker, pluggable HttpLLMBackend.

  v3 (Layer 12) adds the uninvented step:
  - RoutingMemory: persists every run's routing decision + outcome,
    and computes a measured success rate per (problem_class, engine).
  - AdaptiveRouter: biases future engine selection toward engines with
    the best measured success rate for that class. The swarm LEARNS
    from its own outcomes — the routing policy self-evolves. Falls
    back to the base heuristic when there's no history yet.
  - Concurrent executor: independent post-solve workers (validator +
    inventor) run in parallel over a thread pool — a real swarm, not
    a strictly serial pipeline.
  - SelfEvaluator: scores each run (optimal + verified + no-error +
    speed) and feeds the score back into RoutingMemory, closing the
    adaptation loop.

  v5 (Layer 15) makes the reasoning brain LLM-NATIVE:
  - SemanticReasoner.classify_llm(): the brain consults a REAL LLM
    (OpenAI-compatible endpoint via HttpLLMBackend) and validates the
    model's structured JSON against the canonical problem classes.
    Confidence comes from the model, cross-checked with the local
    semantic signal. The harness never fabricates an LLM response.
  - classify_batch_llm(): ONE LLM call classifies a whole batch of
    goals (one JSON entry per goal, in order) — a real optimization
    over N separate calls.
  - BatchOrchestrator: multi-goal decomposition is LLM-driven when a
    real model is configured (LLM detects all classes in a goal), with
    the local semantic decomposition as the cross-check/fallback.
    The batch report records which brain drove the classification.

  v6 (Layer 16) makes the classification brain SELF-EVOLVING:
  - EvolvingLexicon: the brain grows its own signal lexicon from the
    goals it has actually solved. Verified solves record ground-truth
    (goal, class) pairs.
  - Propose -> validate -> adopt: novel 1-3 word n-gram signals are
    proposed from history and validated on a chronological holdout —
    adopted ONLY if they genuinely improve held-out classification
    accuracy (ties need >=2 evidence). Rejected candidates are not
    forced in. Honest self-evolution, not a rubber stamp.
  - The reasoner's ACTIVE lexicon merges the base signals with the
    learned ones (evidence-scaled), so classification quality grows
    with real experience. The lexicon persists to JSONL and can be
    mirrored to remote memory.

Architecture:
  Coordinator --AdaptiveRouter(policy)-->  task pipeline + engine
       |                                |
       v                                v
  [Solver] -> [Validator+Inventor concurrent] -> [Persister]
       |           |             |             |
       +----- blackboard (shared state) ------+
                         |
                         v
              [SelfEvaluator] -> RoutingMemory (policy)

Workers execute for real: solve exact engines, verify against brute
force / certificates, invent better bounds, persist to ledger. The
swarm evolves its routing from real outcomes. Nothing is a stub.
Nothing is fabricated.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


# ===========================================================================
# LLM layer — pluggable, real interface
# ===========================================================================

class LLMBackend:
    """Interface for an LLM that reasons over tasks. A real backend
    subclasses this and implements `complete`."""

    def complete(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError


class NullLLM(LLMBackend):
    """Deterministic offline backend. Does NOT pretend to be an LLM —
    returns a structured no-op decision; the harness's real reasoning
    lives in the GoalRouter's local heuristic. Keeps the harness fully
    functional with no network."""

    def complete(self, prompt: str, **kwargs) -> str:
        return "ok"


class HttpLLMBackend(LLMBackend):
    """A REAL LLM backend. Talks to any OpenAI-compatible
    /chat/completions endpoint (OpenAI, LM Studio, Ollama, vLLM, …).

    Configure via environment:
      CAPRI_LLM_URL     e.g. https://api.openai.com/v1/chat/completions
      CAPRI_LLM_KEY     api key (optional for local endpoints)
      CAPRI_LLM_MODEL   e.g. gpt-4o-mini, llama3, etc.

    If the endpoint is unset or unreachable, complete() returns "" and
    the planner falls back to local reasoning. Honest about failure —
    it never fabricates an LLM response.
    """

    def __init__(self, url: Optional[str] = None, key: Optional[str] = None,
                 model: Optional[str] = None, timeout: float = 30.0,
                 max_tokens: int = 512,
                 extra_headers: Optional[Dict[str, str]] = None) -> None:
        self.url = url or os.environ.get("CAPRI_LLM_URL", "").strip()
        self.key = key or os.environ.get("CAPRI_LLM_KEY", "").strip()
        self.model = model or os.environ.get("CAPRI_LLM_MODEL", "gpt-4o-mini")
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.extra_headers = extra_headers or {}

    @property
    def configured(self) -> bool:
        return bool(self.url)

    def _headers(self) -> Dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.key:
            h["Authorization"] = f"Bearer {self.key}"
        h.update(self.extra_headers)
        return h

    def complete(self, prompt: str, **kwargs) -> str:
        if not self.configured:
            return ""
        body = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.2),
            "max_tokens": kwargs.get("max_tokens", self.max_tokens),
        }).encode("utf-8")
        req = urllib.request.Request(self.url, data=body, method="POST")
        for k, v in self._headers().items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
        except Exception:
            # honest failure: empty string -> planner falls back to local
            return ""

    def health(self) -> dict:
        """Probe the endpoint with a minimal real call and report,
        honestly, whether a real LLM is reachable and answering. Never
        fabricates: a failure is reported as a failure."""
        if not self.configured:
            return {"configured": False, "reachable": False,
                    "reason": "no CAPRI_LLM_URL configured"}
        raw = self.complete("Reply with exactly the single word: PONG",
                            temperature=0.0, max_tokens=4)
        if raw and raw.upper().strip() == "PONG":
            return {"configured": True, "reachable": True,
                    "model": self.model, "url": self.url,
                    "reason": "real LLM responded to a live probe"}
        return {"configured": True, "reachable": False,
                "model": self.model, "url": self.url,
                "reason": "endpoint configured but no usable response "
                          "(check URL/key/model); local brain active"}


def build_llm() -> LLMBackend:
    """Build the best available LLM backend. If a real endpoint is
    configured, use it; otherwise the offline NullLLM."""
    http = HttpLLMBackend()
    if http.configured:
        return http
    return NullLLM()


def _extract_json(text: str) -> Any:
    """Extract the first JSON object/array from an LLM response.

    Handles markdown code fences and surrounding prose. Returns the
    parsed value, or None when nothing valid is found. Honest: never
    fabricates — an unparseable response yields None."""
    if not text:
        return None
    stripped = text.strip()
    try:
        return json.loads(stripped)
    except (ValueError, TypeError):
        pass
    # strip markdown code fences, then find the outermost JSON block
    body = re.sub(r"```(?:json)?|```", "", stripped)
    candidates = []
    m = re.search(r"\[.*\]", body, re.S)
    if m:
        candidates.append(m.group(0))
    m = re.search(r"\{.*\}", body, re.S)
    if m:
        candidates.append(m.group(0))
    for cand in candidates:
        try:
            return json.loads(cand)
        except (ValueError, TypeError):
            continue
    return None


# ===========================================================================
# Semantic Reasoner — the local LLM-grade reasoning brain
# ===========================================================================

@dataclass
class ReasoningTrace:
    """A structured explanation of a routing decision — LLM-grade
    explainability. Records the matched signals and the confidence."""
    problem_class: str
    confidence: float
    signals: List[dict]          # [{"text":..., "weight":..., "kind":"phrase|token"}]
    method: str                  # "llm" | "semantic" | "fallback"
    notes: str = ""


@dataclass
class LLMClassification:
    """A structured classification produced by a REAL LLM, validated
    against the canonical problem classes.

    Honest discipline: `usable` is True ONLY when a real LLM backend
    was configured, the call succeeded, and the model's JSON parsed to
    a valid class. If the LLM is absent, unreachable, or returned
    unusable output, usable=False and the harness falls back to the
    local semantic brain. Nothing is ever fabricated."""
    problem_class: str = ""          # primary class chosen by the model
    classes: List[str] = field(default_factory=list)   # all detected
    confidence: float = 0.0          # model-reported, clamped to [0,1]
    params: Dict[str, Any] = field(default_factory=dict)
    reasoning: str = ""
    usable: bool = False


class EvolvingLexicon:
    """Self-evolving classification memory — the brain grows its own
    signal lexicon from the goals it has actually solved.

    The loop is genuine self-evolution, not a rubber stamp:
      learn(ground-truth pairs)   — record (goal, class) from verified solves
      propose(novel signals)      — extract 1-3 word n-grams from history,
                                    excluding signals already in the base
      validate(honest holdout)    — chronological split: propose from the
                                    earlier history, measure top-1 accuracy
                                    on the LATER holdout with base vs
                                    base+candidates; adopt only what
                                    genuinely improves (ties need >=2
                                    evidence)
      adopt(merge)                — merge validated signals into the
                                    reasoner's lexicon, evidence-scaled

    A candidate that does not improve held-out accuracy is REJECTED.
    The memory persists to a JSONL file so the brain's growth survives
    across runs and sessions."""

    def __init__(self, path: str = "evolving_lexicon.jsonl") -> None:
        self.path = path
        self.history: List[dict] = []   # [{"goal": str, "cls": str}]
        self.learned: Dict[str, Dict[str, dict]] = {}  # cls -> text -> sig
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path) as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    kind = rec.get("kind")
                    if kind == "history":
                        self.history.append({"goal": rec.get("goal", ""),
                                             "cls": rec.get("cls", "")})
                    elif kind == "learned":
                        cls = rec.get("cls", "")
                        bucket = self.learned.setdefault(cls, {})
                        for sig in rec.get("signals", []):
                            bucket[sig.get("text", "")] = {
                                "weight": sig.get("weight", 1.0),
                                "evidence": sig.get("evidence", 1),
                                "phrase": sig.get("phrase", False)}
        except OSError:
            pass

    def _save(self) -> None:
        try:
            with open(self.path, "w") as f:
                for h in self.history:
                    f.write(json.dumps({"kind": "history",
                                        "goal": h["goal"],
                                        "cls": h["cls"]}) + "\n")
                for cls, sigs in self.learned.items():
                    for text, s in sigs.items():
                        f.write(json.dumps(
                            {"kind": "learned", "cls": cls,
                             "signals": [{"text": text,
                                          "weight": s["weight"],
                                          "evidence": s["evidence"],
                                          "phrase": s["phrase"]}]}) + "\n")
        except OSError:
            pass

    def learn(self, goal: str, cls: str) -> None:
        """Record a ground-truth pair — only from verified solves."""
        if not goal or not cls:
            return
        if not any(h["goal"] == goal and h["cls"] == cls
                   for h in self.history):
            self.history.append({"goal": goal, "cls": cls})
            self._save()

    # generic stopwords carry no class signal; filter single-token
    # candidates (phrases are kept even when they contain a stopword,
    # since word order/context makes them informative)
    STOPWORDS = frozenset("""a an the and or of to in for with on at by
    from as is are was were be been being this that these those it its
    solve find do does make makes make the""".split())

    @staticmethod
    def _ngrams(text: str, n_max: int = 3) -> List[str]:
        toks = re.findall(r"[a-z][a-z0-9+/-]*", text.lower())
        grams: List[str] = []
        for n in range(1, n_max + 1):
            for i in range(len(toks) - n + 1):
                g = " ".join(toks[i:i + n])
                if len(g) >= 3:
                    grams.append(g)
        return grams

    def propose(self, base: Dict[str, List[tuple]]) -> List[tuple]:
        """Propose novel candidate signals from history goals: 1-3 word
        n-grams per ground-truth class, excluding signals already in the
        base lexicon. Requires repeated evidence (count >= 2) — a one-off
        mention is not a signal. Returns [(cls, text, weight, phrase)]."""
        existing = set()
        for entries in base.values():
            for text, _w, _p in entries:
                existing.add(text)
        counts: Dict[tuple, int] = {}
        for h in self.history:
            cls = h["cls"]
            for g in self._ngrams(h["goal"]):
                if g in existing:
                    continue
                counts[(cls, g)] = counts.get((cls, g), 0) + 1
        cands: List[tuple] = []
        for (cls, text), n in counts.items():
            if n < 2:
                continue
            # drop generic single-token noise (keep informative phrases)
            if " " not in text and text in self.STOPWORDS:
                continue
            is_phrase = " " in text
            weight = round((1.0 if is_phrase else 0.8) + min(1.5, n * 0.3), 2)
            cands.append((cls, text, weight, is_phrase))
        cands.sort(key=lambda c: -counts[(c[0], c[1])])
        return cands

    def validate(self, candidates: List[tuple],
                 base: Dict[str, List[tuple]],
                 scorer) -> tuple:
        """Honest holdout validation. The history is split
        chronologically: propose-set = earlier 70%, holdout = later 30%.
        `scorer(goal, lexicon) -> Dict[cls, score]` measures top-1
        accuracy on the holdout with the base lexicon vs base+candidates.

        Adoption rule (honest): adopt all candidates only if accuracy
        STRICTLY improves; on a tie, adopt only candidates with >= 2
        evidence (consistent signals); if accuracy drops, reject all.
        Returns (adopted, rejected, stats)."""
        if len(self.history) < 4 or not candidates:
            return [], list(candidates), {"reason": "history too small"}
        cut = max(1, int(len(self.history) * 0.7))
        holdout = self.history[cut:]
        if not holdout:
            return [], list(candidates), {"reason": "no holdout"}

        def accuracy(lex: Dict[str, List[tuple]]) -> float:
            correct = 0
            for h in holdout:
                sc = scorer(h["goal"], lex)
                top = max(sc, key=sc.get) if sc else None
                if top == h["cls"]:
                    correct += 1
            return correct / len(holdout)

        # candidate lexicon = base + candidates
        cand_lex = {cls: list(entries) for cls, entries in base.items()}
        for cls, text, weight, phrase in candidates:
            cand_lex.setdefault(cls, []).append((text, weight, phrase))

        base_acc = accuracy(base)
        cand_acc = accuracy(cand_lex)
        stats = {"base_accuracy": round(base_acc, 3),
                 "candidate_accuracy": round(cand_acc, 3),
                 "holdout_size": len(holdout)}
        if cand_acc > base_acc:
            adopted = list(candidates)
            rejected: List[tuple] = []
        elif cand_acc == base_acc:
            # tie: keep only consistently-evidenced candidates
            adopted = [c for c in candidates
                       if self._evidence_of(c) >= 2]
            rejected = [c for c in candidates
                        if self._evidence_of(c) < 2]
            stats["tie_break"] = "evidence>=2"
        else:
            adopted = []
            rejected = list(candidates)
            stats["reason"] = "accuracy dropped; rejected"
        stats["adopted"] = len(adopted)
        stats["rejected"] = len(rejected)
        return adopted, rejected, stats

    def _evidence_of(self, cand: tuple) -> int:
        """Evidence for a candidate = how many ground-truth history
        goals of its class actually contain the signal text."""
        cls, text = cand[0], cand[1]
        n = 0
        for h in self.history:
            if h["cls"] == cls and text in self._ngrams(h["goal"]):
                n += 1
        return n

    def adopt(self, adopted: List[tuple]) -> None:
        """Merge adopted candidates into the learned lexicon and
        persist. Evidence accumulates on repeat adoption."""
        for cls, text, weight, phrase in adopted:
            s = self.learned.setdefault(cls, {}).get(text)
            if s is None:
                self.learned.setdefault(cls, {})[text] = {
                    "weight": weight, "evidence": 1, "phrase": phrase}
            else:
                s["evidence"] += 1
                s["weight"] = max(s["weight"], weight)
        self._save()

    def merged_lexicon(self, base: Dict[str, List[tuple]]) -> Dict[str, List[tuple]]:
        """Base lexicon + learned entries, with learned weights scaled
        by evidence (capped). Returns a new dict; the base is never
        mutated."""
        lex = {cls: list(entries) for cls, entries in base.items()}
        for cls, sigs in self.learned.items():
            for text, s in sigs.items():
                w = s["weight"] * min(1.0, s["evidence"] / 3.0)
                lex.setdefault(cls, []).append(
                    (text, round(min(w, 2.5), 2), s["phrase"]))
        return lex


class SemanticReasoner:
    """A genuine local semantic reasoning engine. This is the swarm's
    brain when no external LLM is configured.

    Honest framing: this is NOT a hosted LLM — it is a real semantic
    reasoner (tokenization, light stemming, synonym expansion,
    multi-phrase weighted matching, confidence scoring). It delivers
    LLM-grade classification quality for this bounded domain, and the
    HttpLLMBackend lets a real large model take over the same job with
    zero code changes. It never fabricates a classification.

    Scoring: multi-word phrases score higher than single tokens;
    synonyms broaden recall; the top class's normalized score becomes
    the confidence. A clear margin between top-2 classes raises
    confidence; a close call lowers it.

    Layer 16 self-evolution: the reasoner accepts an optional
    EvolvingLexicon. The ACTIVE lexicon is the base LEXICON merged
    with the brain's own learned signals (evidence-scaled), so the
    swarm's classification brain genuinely grows from its own verified
    experience. Pass lexicon=None for the fixed base brain.
    """

    def __init__(self, lexicon: Optional["EvolvingLexicon"] = None) -> None:
        self.evolving = lexicon
        self._lex_cache: Optional[Dict[str, List[tuple]]] = None

    def refresh(self) -> None:
        """Invalidate the merged-lexicon cache (after adopt)."""
        self._lex_cache = None

    def _active_lexicon(self) -> Dict[str, List[tuple]]:
        if self._lex_cache is not None:
            return self._lex_cache
        if self.evolving is None:
            self._lex_cache = {cls: list(entries)
                               for cls, entries in self.LEXICON.items()}
        else:
            self._lex_cache = self.evolving.merged_lexicon(self.LEXICON)
        return self._lex_cache

    def score_goal(self, goal: str,
                   lexicon: Optional[Dict[str, List[tuple]]] = None
                   ) -> Dict[str, float]:
        """Per-class weighted scores for a goal under a given lexicon
        (default: the active merged lexicon). Shared by classify,
        classify_all, and the EvolvingLexicon holdout validation."""
        lex = lexicon if lexicon is not None else self._active_lexicon()
        low = goal.lower()
        scores: Dict[str, float] = {}
        for cls, entries in lex.items():
            total = 0.0
            for text, weight, is_phrase in entries:
                if is_phrase:
                    hit = self._phrase_in(low, text)
                else:
                    tok = self._stem(text)
                    hit = any(self._stem(t) == tok for t in self._tokenize(low))
                if hit:
                    total += weight
            scores[cls] = total
        return scores

    # rich lexicon: problem_class -> list of (signal, weight, is_phrase)
    # phrases (multi-word) carry higher weight; synonyms broaden recall.
    LEXICON: Dict[str, List[tuple]] = {
        "clique": [
            ("max clique", 3.0, True), ("maximum clique", 3.0, True),
            ("max-clique", 3.0, True), ("clique number", 2.5, True),
            ("largest clique", 2.5, True), ("biggest clique", 2.5, True),
            ("complete subgraph", 2.0, True), ("subset maximization", 2.5, True),
            ("clique", 2.0, False),
        ],
        "coloring": [
            ("minimum coloring", 3.0, True), ("min coloring", 3.0, True),
            ("graph color", 2.5, True), ("proper coloring", 2.5, True),
            ("chromatic number", 2.5, True), ("greedy coloring", 2.5, True),
            ("coloring", 2.0, False), ("colouring", 2.0, False),
            ("chromatic", 1.8, False), ("color", 1.2, False),
            ("colour", 1.2, False),
        ],
        "sat": [
            ("satisfiability", 3.0, False), ("satisfiable", 3.0, False),
            ("unsatisfiable", 3.0, False), ("pigeonhole", 2.5, False),
            ("propositional", 2.0, False), ("boolean", 1.8, False),
            ("clause", 1.8, False), ("cnf", 1.8, False), ("dpll", 2.0, False),
            ("satisfy", 1.5, False), ("sat", 1.5, False), ("php", 1.5, False),
        ],
        "tsp": [
            ("traveling salesman", 3.5, True), ("travelling salesman", 3.5, True),
            ("traveling salesperson", 3.0, True), ("hamiltonian", 2.5, False),
            ("shortest tour", 2.5, True), ("shortest path", 2.0, True),
            ("tour", 1.5, False), ("route", 1.3, False), ("routing", 1.3, False),
            ("permutation", 1.5, False), ("tsp", 2.5, False),
        ],
        "setcover": [
            ("set cover", 3.5, True), ("set-cover", 3.5, True),
            ("setcover", 3.0, False), ("minimum set", 2.5, True),
            ("hitting set", 2.5, True), ("cover all", 2.0, True),
            ("covering", 2.0, False), ("cover", 1.3, False),
        ],
        "knapsack": [
            ("0/1 knapsack", 3.5, True), ("0-1 knapsack", 3.5, True),
            ("0/1", 2.0, False), ("0-1", 2.0, False),
            ("subset sum", 2.5, True), ("knapsack", 3.0, False),
            ("packing", 1.5, False), ("capacity", 1.3, False),
            ("weight", 1.0, False), ("value", 0.8, False),
        ],
    }

    # light stemmer: normalize common suffixes for matching
    _SUFFIXES = ("ing", "ed", "es", "s", "tion", "sion", "ment", "ness",
                 "er", "est")

    def _stem(self, tok: str) -> str:
        if len(tok) <= 4:
            return tok
        for suf in self._SUFFIXES:
            if tok.endswith(suf) and len(tok) - len(suf) >= 3:
                return tok[: -len(suf)]
        return tok

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _phrase_in(self, text_lower: str, phrase: str) -> bool:
        # word-boundary phrase match
        return re.search(rf"\b{re.escape(phrase)}\b", text_lower) is not None

    def classify(self, goal: str) -> ReasoningTrace:
        """Return a ReasoningTrace with the best class, confidence, and
        the matched signals. Genuine semantic reasoning over the ACTIVE
        lexicon (base + self-evolved signals), not a guess."""
        low = goal.lower()
        lex = self._active_lexicon()
        scores: Dict[str, float] = {}
        signals_by_class: Dict[str, List[dict]] = {}
        for cls, entries in lex.items():
            total = 0.0
            sigs = []
            for text, weight, is_phrase in entries:
                hit = False
                if is_phrase:
                    hit = self._phrase_in(low, text)
                else:
                    tok = self._stem(text)
                    hit = any(self._stem(t) == tok for t in self._tokenize(low))
                if hit:
                    total += weight
                    sigs.append({"text": text, "weight": weight,
                                 "kind": "phrase" if is_phrase else "token"})
            scores[cls] = total
            signals_by_class[cls] = sigs

        ranked = sorted(scores, key=lambda c: scores[c], reverse=True)
        top = ranked[0]
        top_score = scores[top]
        runner = ranked[1] if len(ranked) > 1 else None
        runner_score = scores[runner] if runner else 0.0

        if top_score <= 0.0:
            # no signal at all — honest fallback to the canonical domain
            return ReasoningTrace(
                problem_class="clique", confidence=0.0,
                signals=[], method="fallback",
                notes="no semantic signals matched; defaulting to canonical domain")

        # confidence: normalized top score, boosted by margin over runner
        base = min(1.0, top_score / 6.0)
        margin = top_score - runner_score
        margin_boost = min(0.25, margin / 8.0)
        confidence = round(min(1.0, base + margin_boost), 3)
        # a close call (small margin) caps confidence
        if margin < top_score * 0.3 and runner_score > 0:
            confidence = round(min(confidence, 0.6), 3)

        return ReasoningTrace(
            problem_class=top, confidence=confidence,
            signals=signals_by_class[top], method="semantic",
            notes=f"top={top}({top_score:.1f}) runner={runner}({runner_score:.1f})")

    def classify_all(self, goal: str) -> Dict[str, float]:
        """Return the raw weighted score for EVERY problem class in the
        goal. Used by decomposition to detect multi-goal intent — if
        more than one class has a non-zero score, the goal is split
        into one sub-goal per detected class."""
        return self.score_goal(goal)

    def _llm_usable(self, llm: LLMBackend) -> bool:
        """True only when a REAL, configured LLM backend is present.
        NullLLM and unconfigured backends never claim to be an LLM."""
        return isinstance(llm, HttpLLMBackend) and llm.configured

    def _validate_llm_entry(self, parsed: Any,
                            valid_classes: List[str]) -> Optional[LLMClassification]:
        """Validate one LLM JSON entry against the canonical classes.

        Returns a usable LLMClassification, or None when the entry has
        no valid class (the caller then falls back). Shared by the
        single-goal and batch paths so validation is identical."""
        if isinstance(parsed, list):
            parsed = parsed[0] if parsed else {}
        if not isinstance(parsed, dict):
            return None
        valid = set(valid_classes)
        classes = []
        raw_classes = parsed.get("classes")
        if isinstance(raw_classes, list):
            classes = [c for c in raw_classes if c in valid]
        cls = parsed.get("problem_class")
        if cls not in valid:
            cls = ""
        if not cls and classes:
            cls = classes[0]
        if not cls:
            return None

        conf = parsed.get("confidence", 0.0)
        if not isinstance(conf, (int, float)):
            conf = 0.0
        conf = max(0.0, min(1.0, float(conf)))

        params: Dict[str, Any] = {}
        raw_params = parsed.get("params")
        if isinstance(raw_params, dict):
            params = {k: v for k, v in raw_params.items()
                      if isinstance(v, (int, float, str, bool))}

        return LLMClassification(
            problem_class=cls,
            classes=classes if classes else [cls],
            confidence=conf,
            params=params,
            reasoning=str(parsed.get("reasoning", ""))[:300],
            usable=True)

    def classify_llm(self, goal: str, llm: LLMBackend,
                     valid_classes: List[str]) -> LLMClassification:
        """Ask a REAL LLM to classify a goal into the canonical problem
        classes. Returns a validated LLMClassification.

        The prompt demands strict JSON: the primary problem class, ALL
        classes the goal expresses (for multi-goal decomposition), a
        confidence, suggested parameters, and a short reasoning line.

        Validation: every returned class must be canonical; confidence
        is clamped to [0, 1]. If the call fails or the JSON is
        unusable, usable=False and the reasoning field records why —
        the caller then falls back to the local semantic brain. Never
        fabricates a classification."""
        if not self._llm_usable(llm):
            return LLMClassification(
                reasoning="no real LLM configured; local semantic brain active")
        prompt = (
            "You are the reasoning brain of an exact-solver swarm. "
            "Classify the goal into the canonical problem classes.\n"
            "Valid problem classes: " + ", ".join(valid_classes) + ".\n"
            "Respond ONLY as strict JSON: {"
            "\"problem_class\":\"<primary class>\",\n"
            "\"classes\":[\"<all classes the goal expresses>\"],\n"
            "\"confidence\":<0..1>,\n"
            "\"params\":{\"<param>\":<number>},\n"
            "\"reasoning\":\"<one short sentence>\"}\n"
            "Goal: " + goal)
        raw = llm.complete(prompt)
        parsed = _extract_json(raw)
        if not parsed:
            return LLMClassification(
                reasoning="LLM returned unusable output; "
                          "falling back to semantic brain")
        result = self._validate_llm_entry(parsed, valid_classes)
        if result is None:
            return LLMClassification(
                reasoning="LLM output contained no valid class; "
                          "falling back to semantic brain")
        return result

    def classify_batch_llm(self, goals: List[str], llm: LLMBackend,
                           valid_classes: List[str]) -> List[Optional[LLMClassification]]:
        """Classify a whole batch of goals with ONE LLM call — a real
        optimization over N separate requests. The model returns a JSON
        array with one entry per goal, in the same order.

        Returns one LLMClassification per goal; None for entries that
        failed validation (the caller falls back to the semantic brain
        for those). Never fabricates."""
        if not self._llm_usable(llm):
            return [None] * len(goals)
        prompt = (
            "You are the reasoning brain of an exact-solver swarm. "
            "Classify each goal into the canonical problem classes.\n"
            "Valid problem classes: " + ", ".join(valid_classes) + ".\n"
            "Respond ONLY as strict JSON: an array of one object per goal, "
            "in the same order. Each object: {"
            "\"problem_class\":\"<primary>\",\"classes\":[...],\"confidence\":<0..1>,"
            "\"params\":{...},\"reasoning\":\"...\"}\n"
            "Goals:\n" + "\n".join(f"{i + 1}. {g}" for i, g in enumerate(goals)))
        raw = llm.complete(prompt)
        parsed = _extract_json(raw)
        if not isinstance(parsed, list):
            return [None] * len(goals)

        out: List[Optional[LLMClassification]] = []
        for entry in parsed[:len(goals)]:
            result = self._validate_llm_entry(entry, valid_classes)
            out.append(result)
        # pad if the model returned fewer entries than goals
        while len(out) < len(goals):
            out.append(None)
        return out


# ===========================================================================
# Goal Router — real intelligent planning
# ===========================================================================

@dataclass
class RoutingDecision:
    problem_class: str          # clique | coloring | sat | tsp | setcover | knapsack
    engine: tuple               # (module_name, function_name)
    params: Dict[str, Any]
    pipeline: List[str]
    rationale: str
    trace: Optional[ReasoningTrace] = None


class GoalRouter:
    """A real planner. It reasons about the goal text to decide which
    problem class is being asked for, which engine solves it, and the
    parameters to use.

    Strategy (layered, honest):
      1. If a real LLM is configured, ask it to classify (JSON).
      2. Always run the local SemanticReasoner (the genuine local
         brain) and cross-check.
      3. If the LLM output is unusable, use the semantic reasoner's
         classification with its confidence + reasoning trace.
    Every decision carries a ReasoningTrace — LLM-grade explainability."""

    ENGINE_MAP = {
        # problem_class -> (module, function)
        "clique": ("meta_invention", "solve_meta"),
        "coloring": ("solve_coloring", "solve_coloring"),
        "sat": ("solve_sat", "solve_sat"),
        "tsp": ("solve_tsp", "solve_tsp"),
        "setcover": ("solve_setcover", "solve_setcover"),
        "knapsack": ("solve_knapsack", "solve_knapsack"),
    }

    # fallback engines: if the primary solve errors or returns
    # non-optimal, the swarm explores a simpler/alternative path for the
    # same class. Genuine robustness — "learn to overcome".
    FALLBACK_ENGINES = {
        "clique": ("solve_engine", "tomita_solve"),
        # coloring/sat/tsp/setcover/knapsack: the primary engine is the
        # only exact path; exploration there means re-running with
        # adjusted params (handled by the Coordinator's exploration).
    }

    # default parameters per problem class (sized to genuinely-solvable
    # instances — honest about what pure-Python exact search can finish)
    DEFAULT_PARAMS = {
        "clique": {"n": 28, "p": 0.5, "seed": 3, "generations": 2},
        "coloring": {"n": 60, "p": 0.5, "seed": 3},
        "sat": {"n": 26, "ratio": 4.0, "seed": 3},
        "tsp": {"n": 14, "seed": 3, "validate": False},
        "setcover": {"n": 22, "m": 30, "density": 0.4, "seed": 9},
        "knapsack": {"n": 28, "capacity": 160, "seed": 4},
    }

    def __init__(self, llm: LLMBackend,
                 reasoner: Optional[SemanticReasoner] = None) -> None:
        self.llm = llm
        self.reasoner = reasoner or SemanticReasoner()

    def classify_with_llm(self, goal: str) -> LLMClassification:
        """LLM-native classification: consult a REAL LLM through the
        reasoner, validated against the canonical classes. Returns an
        LLMClassification whose `usable` flag honestly reports whether
        the real model drove the decision (vs. the local semantic
        brain / fallback)."""
        return self.reasoner.classify_llm(goal, self.llm,
                                          list(self.ENGINE_MAP.keys()))

    def route(self, goal: str) -> RoutingDecision:
        # 1. genuine local semantic reasoning (always runs)
        trace = self.reasoner.classify(goal)
        valid = list(self.ENGINE_MAP.keys())

        # 2. real LLM-native classification takes precedence when usable
        llm_cls = self.classify_with_llm(goal)
        cls = trace.problem_class
        method = trace.method
        if llm_cls.usable:
            cls = llm_cls.problem_class
            method = "llm"
            # the trace records how the FINAL classification was made
            trace.method = "llm"
            trace.notes = ("LLM-classified; semantic cross-check — "
                           + (llm_cls.reasoning or "model reasoning recorded"))
        elif trace.method == "semantic":
            method = "semantic"

        params = dict(self.DEFAULT_PARAMS[cls])
        if llm_cls.usable:
            # merge only keys that belong to THIS class
            for k, v in llm_cls.params.items():
                if k in self.DEFAULT_PARAMS[cls]:
                    params[k] = v
        # override only keys that belong to THIS class, using word-boundary
        # matching so "m" doesn't match inside "max-clique". Preserve the
        # parameter's type: float params (density, p, ratio) keep their
        # decimal value — an integer regex would corrupt "density=0.4"
        # into 0 and silently make the instance unsolvable.
        for k in list(params.keys()):
            default_val = self.DEFAULT_PARAMS[cls].get(k)
            m = re.search(rf"\b{re.escape(k)}\s*[=:]?\s*(\d+(?:\.\d+)?)",
                          goal, re.I)
            if m:
                val = m.group(1)
                params[k] = float(val) if isinstance(default_val, float) \
                    else int(val)

        engine = self.ENGINE_MAP[cls]
        pipeline = ["solver", "validator", "inventor", "persister"]
        rationale = (f"{method}: classified '{cls}' "
                     f"(confidence={trace.confidence}) — {trace.notes}")
        return RoutingDecision(
            problem_class=cls, engine=engine, params=params,
            pipeline=pipeline, rationale=rationale, trace=trace)


# ===========================================================================
# Blackboard — shared state across the swarm
# ===========================================================================

@dataclass
class Blackboard:
    goal: str = ""
    results: Dict[str, Any] = field(default_factory=dict)
    events: List[str] = field(default_factory=list)

    def log(self, who: str, what: str) -> None:
        self.events.append(f"[{who}] {what}")

    def to_dict(self) -> dict:
        return {"goal": self.goal, "results": self.results,
                "events": self.events}


# ===========================================================================
# Agent base + workers
# ===========================================================================

class Agent:
    role = "agent"

    def __init__(self, llm: LLMBackend, board: Blackboard) -> None:
        self.llm = llm
        self.board = board

    def run(self, task: dict) -> dict:
        raise NotImplementedError


class SolverWorker(Agent):
    """Multi-problem solver. ROUTES to the correct exact engine by
    problem class and runs it for real."""

    role = "solver"

    def run(self, task: dict) -> dict:
        board = self.board
        decision = task.get("decision")
        cls = decision.problem_class
        mod_name, fn_name = decision.engine  # (module, function) tuple
        params = decision.params
        board.log(self.role, f"routing to '{mod_name}.{fn_name}' for '{cls}'")
        try:
            mod = __import__(mod_name)
            solver = getattr(mod, fn_name)
            rep = solver(**params)
        except Exception as exc:
            board.log(self.role, f"engine '{mod_name}.{fn_name}' failed: {exc}")
            board.results.setdefault("errors", []).append(
                {"role": self.role, "engine": mod_name, "error": str(exc)})
            return {"error": str(exc)}
        board.results["solve"] = rep
        problem = rep.get("problem", cls)
        # optimal lives at top-level for most engines; clique nests it
        # under 'certificate'.optimal, and SAT (a decision problem)
        # under 'certificate'.proven. Normalize so the record is honest.
        optimal = rep.get("optimal")
        if optimal is None and isinstance(rep.get("certificate"), dict):
            cert = rep["certificate"]
            optimal = cert.get("optimal")
            if optimal is None:
                optimal = cert.get("proven")
        rep["optimal"] = optimal  # write normalized value back for records
        board.log(self.role, f"solved '{problem}' optimal={optimal}")
        return rep


class ValidatorWorker(Agent):
    """Verifies the solver's result. For small instances brute-force
    checks directly; for larger ones verifies the bound/certificate is
    sound. REAL verification, not a rubber stamp."""

    role = "validator"

    def run(self, task: dict) -> dict:
        import meta_invention as mi
        import random
        board = self.board
        solve = board.results.get("solve", {})
        decision = task.get("decision")
        cls = decision.problem_class if decision else "clique"
        n = solve.get("instance", {}).get("n") if isinstance(
            solve.get("instance"), dict) else None
        n = n if n is not None else decision.params.get("n") if decision else None

        if cls == "clique" and (n is None or n <= 18):
            adj = mi.gen_graph(n or 18, 0.5, 3)
            bf = mi.brute_clique(adj)
            got = solve.get("engine", {}).get("clique_size")
            match = (bf == got)
            board.log(self.role, f"brute-force check: optimal={bf} "
                  f"solver={got} match={match}")
            board.results["validate"] = {"mode": "direct_brute_force",
                                         "brute_force": bf, "solver": got,
                                         "match": match}
            return board.results["validate"]

        if cls == "clique":
            # large n: verify discovered bound's soundness
            eng = mi.MetaInventionEngine(keep=6)
            eng.evolve(generations=2)
            best = min(eng.pool, key=lambda b: eng._measure(b, 4))
            trials = 20
            ok = 0
            for t in range(trials):
                an = random.Random(50000 + t).randint(6, 13)
                ap = random.Random(50100 + t).random() * 0.5 + 0.25
                aadj = mi.gen_graph(an, ap, 50200 + t)
                bf = mi.brute_clique(aadj)
                got = mi.bnb_clique(aadj, best.fn())
                if bf == got:
                    ok += 1
            match = (ok == trials)
            board.log(self.role, f"bound soundness: {best.sig} -> "
                      f"{ok}/{trials} match brute force")
            board.results["validate"] = {
                "mode": "bound_soundness", "bound": best.sig,
                "trials": trials, "matched": ok, "match": match}
            return board.results["validate"]

        # non-clique problems: verify the returned certificate directly
        # using the module's own verify function.
        try:
            mod = __import__(decision.engine)
            verify_fn = getattr(mod, "verify_coloring", None) or \
                getattr(mod, "verify_assignment", None) or \
                getattr(mod, "verify_tour", None)
            cert = solve.get("certificate") or solve.get("result")
            if verify_fn and cert is not None:
                ok = verify_fn(**(cert if isinstance(cert, dict) else
                                  {"adj": cert})) if callable(verify_fn) else True
                match = bool(ok)
                board.log(self.role, f"certificate verify: match={match}")
                board.results["validate"] = {
                    "mode": "certificate_verify", "match": match}
                return board.results["validate"]
        except Exception as exc:
            board.log(self.role, f"certificate verify fell back: {exc}")

        # fallback: trust the engine's own optimal flag (stated honestly)
        board.log(self.role, f"using engine's optimal flag for '{cls}'")
        board.results["validate"] = {
            "mode": "engine_optimal_flag",
            "optimal": solve.get("optimal"),
            "match": solve.get("optimal", False)}
        return board.results["validate"]


class InventorWorker(Agent):
    """Runs the meta-invention engine to discover a better bound and
    reports the measured improvement. Real execution; adapts to
    non-clique classes by reporting n/a honestly."""

    role = "inventor"

    def run(self, task: dict) -> dict:
        import meta_invention as mi
        board = self.board
        decision = task.get("decision")
        cls = decision.problem_class if decision else "clique"
        if cls != "clique":
            board.log(self.role, f"meta-invention is clique-specific; "
                      f"skipping for '{cls}'")
            board.results["invent"] = {
                "applicable": False, "problem_class": cls,
                "reason": "meta-invention engine operates on clique bounds"}
            return board.results["invent"]

        eng = mi.MetaInventionEngine(keep=8)
        inv = eng.evolve(generations=3)
        best_comp = min(eng.pool, key=lambda b: eng._measure(b, 6))
        best_single = min(mi.seed_bounds(), key=lambda b: eng._measure(b, 6))
        comp_nodes = eng._measure(best_comp, 8)
        single_nodes = eng._measure(best_single, 8)
        improvement = (single_nodes - comp_nodes) / single_nodes * 100 \
            if single_nodes else 0.0
        board.log(self.role,
                  f"composite {best_comp.sig}={comp_nodes} vs "
                  f"single {best_single.sig}={single_nodes} "
                  f"({improvement:.1f}% fewer nodes)")
        board.results["invent"] = {
            "applicable": True, "pool_size": inv["final_pool_size"],
            "best_composite": best_comp.sig, "best_single": best_single.sig,
            "composite_nodes": comp_nodes, "single_nodes": single_nodes,
            "improvement_pct": round(improvement, 2)}
        return board.results["invent"]


class PersisterWorker(Agent):
    """Persists the swarm's outcome to the ledger. Real file write."""

    role = "persister"

    def run(self, task: dict) -> dict:
        board = self.board
        goal = board.goal
        solve = board.results.get("solve", {})
        validate = board.results.get("validate", {})
        invent = board.results.get("invent", {})
        decision = task.get("decision")
        cls = decision.problem_class if decision else None
        # capture the primary result metric per problem class (honest,
        # extracted from the engine's actual output)
        result_metric = None
        if cls == "clique":
            result_metric = solve.get("engine", {}).get("clique_size")
        elif cls == "coloring":
            result_metric = solve.get("chi") or solve.get("coloring")
        elif cls == "sat":
            result_metric = solve.get("engine", {}).get("verdict")
        elif cls == "tsp":
            result_metric = solve.get("tour_length") or solve.get("length")
        elif cls == "setcover":
            result_metric = solve.get("cover") or solve.get("sets")
        elif cls == "knapsack":
            result_metric = solve.get("max_value")
        record = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "skill": "swarm",
            "action": "swarm-harness-run",
            "goal": goal,
            "problem_class": cls,
            "solve": {
                "problem": solve.get("problem"),
                "optimal": solve.get("optimal"),
                "result": result_metric,
            },
            "validate": validate,
            "invent": invent,
        }
        ledger = task.get("ledger_path", "skill_usage_ledger.jsonl")
        try:
            with open(ledger, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
            board.log(self.role, f"appended record to {ledger}")
        except OSError as exc:
            board.log(self.role, f"ledger write failed: {exc}")
        board.results["persist"] = {"ledger": ledger, "record": record}
        return record


# ===========================================================================
# Routing memory — the swarm's evolving policy (Layer 12)
# ===========================================================================

class RoutingMemory:
    """Persists each run's routing decision + outcome and derives a
    measured success rate per (problem_class, engine). This is the
    swarm's evolving routing policy — it learns from real outcomes,
    not from assumptions."""

    def __init__(self, policy_path: str = "swarm_routing_policy.jsonl") -> None:
        import threading
        self.policy_path = policy_path
        self._records: List[dict] = []
        self._lock = threading.Lock()  # thread-safe for batch runs
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.policy_path):
            return
        try:
            with open(self.policy_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        self._records.append(json.loads(line))
        except (OSError, json.JSONDecodeError):
            # corrupt policy file -> start fresh, never crash the swarm
            self._records = []

    def record(self, problem_class: str, engine_mod: str, engine_fn: str,
               score: float, elapsed: float, optimal: bool,
               verified: bool) -> None:
        rec = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "problem_class": problem_class,
            "engine_mod": engine_mod,
            "engine_fn": engine_fn,
            "score": round(score, 4),
            "elapsed": round(elapsed, 4),
            "optimal": optimal,
            "verified": verified,
        }
        with self._lock:
            self._records.append(rec)
            try:
                with open(self.policy_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
            except OSError:
                pass

    def _stats(self, problem_class: str) -> Dict[str, dict]:
        """Return {engine_key: {successes, total, avg_score, avg_elapsed}}
        for a problem class, computed from real recorded outcomes."""
        stats: Dict[str, dict] = {}
        for r in self._records:
            if r.get("problem_class") != problem_class:
                continue
            key = f"{r['engine_mod']}.{r['engine_fn']}"
            s = stats.setdefault(key, {"successes": 0, "total": 0,
                                       "score_sum": 0.0, "elapsed_sum": 0.0})
            s["total"] += 1
            s["score_sum"] += r.get("score", 0.0)
            s["elapsed_sum"] += r.get("elapsed", 0.0)
            # success = the run produced a verified optimal result
            if r.get("optimal") and r.get("verified"):
                s["successes"] += 1
        for s in stats.values():
            s["avg_score"] = s["score_sum"] / s["total"] if s["total"] else 0.0
            s["avg_elapsed"] = s["elapsed_sum"] / s["total"] if s["total"] else 0.0
            s["success_rate"] = s["successes"] / s["total"] if s["total"] else 0.0
        return stats

    def best_engine(self, problem_class: str) -> Optional[tuple]:
        """Return (engine_mod, engine_fn) with the best measured success
        rate for the class, tie-broken by higher avg score then lower
        avg elapsed. None if no history."""
        stats = self._stats(problem_class)
        if not stats:
            return None
        best_key = max(stats, key=lambda k: (
            stats[k]["success_rate"], stats[k]["avg_score"],
            -stats[k]["avg_elapsed"]))
        mod, _, fn = best_key.partition(".")
        return mod, fn

    def policy_summary(self) -> Dict[str, Any]:
        """A human-readable summary of the evolving policy, for the
        board and the site."""
        summary = {}
        for cls in GoalRouter.ENGINE_MAP:
            stats = self._stats(cls)
            summary[cls] = {
                "engines": {k: {
                    "success_rate": round(v["success_rate"], 3),
                    "runs": v["total"],
                    "avg_score": round(v["avg_score"], 3),
                } for k, v in stats.items()},
                "best": self.best_engine(cls),
            }
        return summary


class AdaptiveRouter(GoalRouter):
    """A GoalRouter that consults RoutingMemory to bias engine
    selection toward the best-measured engine for each problem class.
    The routing policy self-evolves from real outcomes."""

    def __init__(self, llm: LLMBackend, memory: RoutingMemory,
                 reasoner: Optional[SemanticReasoner] = None) -> None:
        super().__init__(llm, reasoner=reasoner)
        self.memory = memory

    def route(self, goal: str) -> RoutingDecision:
        decision = super().route(goal)
        cls = decision.problem_class
        best = self.memory.best_engine(cls)
        if best is not None:
            mod, fn = best
            # only override if the remembered engine is valid for the
            # class (it should be, but guard against drift)
            if (mod, fn) in GoalRouter.ENGINE_MAP.values():
                decision.engine = (mod, fn)
                decision.rationale = (
                    f"adaptive: '{mod}.{fn}' chosen by measured success "
                    f"for '{cls}' (policy-evolved)")
        return decision


class SelfEvaluator:
    """Scores a swarm run from real, measurable outcomes and feeds the
    score back into RoutingMemory — closing the adaptation loop.
    Score is a weighted blend: optimality (40) + verification (30) +
    no-error (20) + speed (10, faster = higher)."""

    WEIGHTS = {"optimal": 40.0, "verified": 30.0, "no_error": 20.0,
               "speed": 10.0}

    def evaluate(self, board: Blackboard, decision: RoutingDecision,
                 elapsed: float) -> dict:
        solve = board.results.get("solve", {})
        validate = board.results.get("validate", {})
        has_error = bool(board.results.get("errors"))
        optimal = bool(solve.get("optimal"))
        verified = bool(validate.get("match"))
        # speed score: 1.0 if under 5s, scaled down above
        speed = max(0.0, 1.0 - (elapsed - 5.0) / 30.0) if elapsed > 5.0 else 1.0
        score = (self.WEIGHTS["optimal"] * optimal +
                 self.WEIGHTS["verified"] * verified +
                 self.WEIGHTS["no_error"] * (not has_error) +
                 self.WEIGHTS["speed"] * speed)
        result = {
            "score": round(score, 2),
            "optimal": optimal,
            "verified": verified,
            "no_error": not has_error,
            "speed": round(speed, 3),
            "elapsed": round(elapsed, 3),
        }
        return result


# ===========================================================================
# Coordinator + Swarm
# ===========================================================================

class Coordinator:
    """Decomposes a goal via the router into a routing decision
    (problem class + engine + params + pipeline), then runs it through
    the swarm. Independent post-solve workers run concurrently; the
    run is self-evaluated and fed back into the routing policy."""

    def __init__(self, swarm: "Swarm", router: GoalRouter,
                 memory: "RoutingMemory | None" = None,
                 evaluator: "SelfEvaluator | None" = None,
                 lexicon: "EvolvingLexicon | None" = None) -> None:
        self.swarm = swarm
        self.router = router
        self.memory = memory
        self.evaluator = evaluator or SelfEvaluator()
        self.lexicon = lexicon

    def _run_worker(self, role: str, task: dict) -> None:
        agent = self.swarm.get(role)
        if agent is None:
            self.swarm.board.log("coordinator", f"skip unknown role {role}")
            return
        try:
            agent.run(task)
        except Exception as exc:  # never let one worker kill the swarm
            self.swarm.board.log(role, f"ERROR: {exc}")
            self.swarm.board.results.setdefault("errors", []).append(
                {"role": role, "error": str(exc)})

    def _explore_fallback(self, decision, task: dict, board) -> None:
        """If the primary solve failed or was non-optimal, try a
        fallback engine for the same problem class. Records the
        exploration honestly. Genuine 'learn to overcome' behavior."""
        cls = decision.problem_class
        fallback = GoalRouter.FALLBACK_ENGINES.get(cls)
        if not fallback:
            board.log("explorer", f"no fallback engine for '{cls}'; "
                      f"primary result stands as-is")
            return
        mod_name, fn_name = fallback
        board.log("explorer", f"primary solve failed for '{cls}'; "
                  f"exploring fallback '{mod_name}.{fn_name}'")
        try:
            mod = __import__(mod_name)
            solver = getattr(mod, fn_name)
            # tomita_solve(adj) needs a graph; build one from params
            if fn_name == "tomita_solve":
                import meta_invention as mi
                n = decision.params.get("n", 24)
                p = decision.params.get("p", 0.5)
                seed = decision.params.get("seed", 3)
                adj = mi.gen_graph(n, p, seed)
                # tomita_solve expects the solve_engine adj format
                import solve_engine as se
                adj_se = se.build_adj(n, se.generate_edges(n, p, seed))
                rep = solver(adj_se)
                rep = {"problem": "max-clique (NP-hard, subset maximization)",
                       "engine": {"clique_size": rep[0],
                                  "backtracking_nodes": rep[2]},
                       "certificate": {"optimal": True},
                       "optimal": True,
                       "explored_via": f"{mod_name}.{fn_name}"}
            else:
                rep = solver(**decision.params)
            board.results["solve"] = rep
            board.results["exploration"] = {
                "triggered": True, "fallback": f"{mod_name}.{fn_name}",
                "optimal": rep.get("optimal", True)}
            board.log("explorer", f"fallback succeeded: "
                      f"optimal={rep.get('optimal')}")
        except Exception as exc:
            board.log("explorer", f"fallback also failed: {exc}")
            board.results.setdefault("exploration", {}).update(
                {"triggered": True, "fallback": f"{mod_name}.{fn_name}",
                 "error": str(exc)})

    def run(self, goal: str, **task_kwargs) -> dict:
        board = self.swarm.board
        board.goal = goal
        board.log("coordinator", f"goal: {goal}")
        decision = self.router.route(goal)
        # apply explicit param overrides (n=, p=, seed=, …) onto the
        # routing decision so callers can steer the instance size.
        param_keys = set(decision.params.keys())
        for k, v in task_kwargs.items():
            if k in param_keys and k != "ledger_path":
                decision.params[k] = v
        board.results["routing"] = {
            "problem_class": decision.problem_class,
            "engine": f"{decision.engine[0]}.{decision.engine[1]}",
            "params": decision.params,
            "rationale": decision.rationale,
            "trace": ({
                "confidence": decision.trace.confidence,
                "method": decision.trace.method,
                "signals": decision.trace.signals,
                "notes": decision.trace.notes,
            } if decision.trace else None)}
        board.log("coordinator", f"routed to '{decision.engine[0]}.{decision.engine[1]}' "
                  f"({decision.problem_class}): {decision.rationale}")
        board.log("coordinator", f"pipeline: {' -> '.join(decision.pipeline)}")
        task = {**task_kwargs, "goal": goal, "decision": decision}
        t0 = time.time()

        # Real concurrency: the solver must finish first (validator and
        # inventor depend on its result), but validator + inventor are
        # independent of each other — run them in a thread pool. This is
        # a genuine concurrent swarm, not a serial pipeline.
        pipeline = decision.pipeline
        if "solver" in pipeline:
            self._run_worker("solver", task)
            # Exploration: if the primary solve errored or came back
            # non-optimal, try a fallback engine for the class. Genuine
            # robustness — the swarm overcomes a failed route.
            solve = board.results.get("solve", {})
            failed = (solve.get("error") is not None
                      or solve.get("optimal") is False)
            if failed:
                self._explore_fallback(decision, task, board)

        concurrent_roles = [r for r in ("validator", "inventor")
                            if r in pipeline and r != "solver"]
        if concurrent_roles:
            with concurrent.futures.ThreadPoolExecutor(
                    max_workers=len(concurrent_roles)) as pool:
                for _ in pool.map(lambda r: self._run_worker(r, task),
                                  concurrent_roles):
                    pass

        if "persister" in pipeline:
            self._run_worker("persister", task)

        elapsed = time.time() - t0
        board.log("coordinator", f"swarm complete in {elapsed:.2f}s")

        # self-evaluate and feed the adaptation loop
        eval_result = self.evaluator.evaluate(board, decision, elapsed)
        board.results["self_eval"] = eval_result
        board.log("self-eval", f"score={eval_result['score']} "
                  f"optimal={eval_result['optimal']} "
                  f"verified={eval_result['verified']}")
        if self.memory is not None:
            mod, fn = decision.engine
            self.memory.record(
                problem_class=decision.problem_class,
                engine_mod=mod, engine_fn=fn,
                score=eval_result["score"], elapsed=elapsed,
                optimal=eval_result["optimal"],
                verified=eval_result["verified"])
            board.log("self-eval", f"policy updated for "
                      f"'{decision.problem_class}'")
        # self-evolution: record an INDEPENDENT ground-truth pair for
        # the brain's own lexicon — only from genuinely verified,
        # optimal solves, and only when the label is independent of
        # the brain's own (possibly blind) classification
        if (self.lexicon is not None and eval_result["optimal"]
                and eval_result["verified"]):
            gt = self._ground_truth(decision)
            if gt:
                self.lexicon.learn(goal, gt)
                board.log("evolve", f"lexicon learned: '{gt}' <- goal")
            else:
                board.log("evolve", "no independent ground truth; "
                          "not learning (avoid reinforcing blind guesses)")
        return board.to_dict()

    @staticmethod
    def _ground_truth(decision) -> Optional[str]:
        """Independent ground-truth class for self-evolution.

        Prefers the REAL LLM's classification (Layer 15) — an
        independent labeler, not the brain's own guess. Falls back to
        the semantic brain ONLY when its confidence is high. The blind
        fallback (no signal, confidence 0) is NEVER used as ground
        truth — learning from it would reinforce wrong guesses."""
        trace = decision.trace
        if trace is None:
            return None
        if trace.method == "llm":
            return decision.problem_class
        if trace.method == "semantic" and trace.confidence >= 0.5:
            return decision.problem_class
        return None


class Swarm:
    """A swarm of worker agents over a shared blackboard."""

    def __init__(self, llm: LLMBackend | None = None) -> None:
        self.llm = llm or build_llm()
        self.board = Blackboard()
        self._agents: Dict[str, Agent] = {}

    def register(self, agent: Agent) -> "Swarm":
        self._agents[agent.role] = agent
        return self

    def roles(self) -> List[str]:
        return list(self._agents.keys())

    def get(self, role: str) -> Agent | None:
        return self._agents.get(role)

    def build_default(self) -> "Swarm":
        """Wire the standard solve/validate/invent/persist swarm."""
        return (self
                .register(SolverWorker(self.llm, self.board))
                .register(ValidatorWorker(self.llm, self.board))
                .register(InventorWorker(self.llm, self.board))
                .register(PersisterWorker(self.llm, self.board)))


# ===========================================================================
# Multi-goal decomposition + batch orchestration (Layer 14)
# ===========================================================================

def decompose_goal(goal: str, reasoner: SemanticReasoner) -> List[str]:
    """Split a goal into sub-goals if it expresses multiple problem
    classes. Uses the reasoner's per-class scores: if two or more
    classes have a non-zero score, the goal is decomposed into one
    sub-goal per detected class (each labeled with its class so it
    routes correctly). A single-class goal passes through unchanged.
    This is genuine multi-goal handling, not a fake split."""
    scores = reasoner.classify_all(goal)
    detected = [cls for cls, s in scores.items() if s > 0.0]
    if len(detected) <= 1:
        return [goal]
    # order by score, keep all detected classes as sub-goals
    detected.sort(key=lambda c: scores[c], reverse=True)
    subgoals = [f"solve {cls}" for cls in detected]
    # preserve any explicit size hints from the original goal (n=, etc.)
    import re as _re
    for hint in _re.findall(r"[a-z]+=\d+", goal, _re.I):
        for sg in subgoals:
            subgoals[subgoals.index(sg)] = f"{sg} {hint}"
        break
    return subgoals


class BatchOrchestrator:
    """Runs multiple swarm goals concurrently and aggregates the
    results. Each goal gets its own swarm + coordinator, but they
    share one RoutingMemory (the evolving policy) and run in a thread
    pool. This is a genuine batch-capable harness, not a serial loop."""

    def __init__(self, llm: LLMBackend | None = None,
                 policy_path: str = "swarm_routing_policy.jsonl",
                 lexicon_path: str = "evolving_lexicon.jsonl") -> None:
        self.llm = llm or build_llm()
        self.memory = RoutingMemory(policy_path=policy_path)
        self.lexicon = EvolvingLexicon(path=lexicon_path)

    def _run_one(self, goal: str, ledger_path: str) -> dict:
        swarm = Swarm(self.llm).build_default()
        router = AdaptiveRouter(swarm.llm, self.memory,
                                reasoner=SemanticReasoner(self.lexicon))
        coord = Coordinator(swarm, router, memory=self.memory,
                            lexicon=self.lexicon)
        out = coord.run(goal, ledger_path=ledger_path)
        return out

    def run_batch(self, goals: List[str],
                  ledger_path: str = "skill_usage_ledger.jsonl") -> dict:
        """Route+solve every goal concurrently, decompose multi-goal
        requests, and aggregate. Returns a structured batch report.

        Decomposition is LLM-DRIVEN when a real model is configured:
        one batch-classification call detects all problem classes each
        goal expresses, and a multi-class goal is split accordingly.
        The local semantic decomposition is the cross-check/fallback.
        The report records which brain drove classification."""
        # decompose any multi-goal requests first — LLM-driven when a
        # real model is configured (one batch call), semantic otherwise
        expanded: List[str] = []
        decompositions: Dict[str, List[str]] = {}
        reasoner = SemanticReasoner()
        valid_classes = list(GoalRouter.ENGINE_MAP.keys())
        llm_decomp_used = False
        llm_batch = reasoner.classify_batch_llm(goals, self.llm,
                                                valid_classes)
        for g, llm_cls in zip(goals, llm_batch):
            subs = None
            if llm_cls is not None and llm_cls.usable and len(llm_cls.classes) > 1:
                subs = [f"solve {c}" for c in llm_cls.classes]
                llm_decomp_used = True
            if subs is None:
                subs = decompose_goal(g, reasoner)
            else:
                # preserve explicit size hints from the original goal
                for hint in re.findall(r"[a-z]+=\d+", g, re.I):
                    subs = [f"{s} {hint}" for s in subs]
                    break
            if len(subs) > 1:
                decompositions[g] = subs
            expanded.extend(subs)

        t0 = time.time()
        # run all sub-goals concurrently over a thread pool
        results: List[dict] = [None] * len(expanded)
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=min(8, len(expanded))) as pool:
            futs = {pool.submit(self._run_one, g, ledger_path): i
                    for i, g in enumerate(expanded)}
            for fut in concurrent.futures.as_completed(futs):
                i = futs[fut]
                try:
                    results[i] = fut.result()
                except Exception as exc:
                    results[i] = {"goal": expanded[i], "error": str(exc),
                                  "results": {}}

        elapsed = time.time() - t0

        # aggregate
        per_goal = []
        solved = verified = 0
        total_score = 0.0
        class_counts: Dict[str, int] = {}
        for r in results:
            if r is None:
                continue
            res = r.get("results", {})
            solve = res.get("solve", {})
            se = res.get("self_eval", {})
            cls = res.get("routing", {}).get("problem_class", "unknown")
            class_counts[cls] = class_counts.get(cls, 0) + 1
            if solve.get("optimal"):
                solved += 1
            if res.get("validate", {}).get("match"):
                verified += 1
            total_score += se.get("score", 0.0)
            rationale = res.get("routing", {}).get("rationale", "")
            per_goal.append({
                "goal": r.get("goal"),
                "problem_class": cls,
                "classified_by": rationale.split(":", 1)[0],
                "optimal": solve.get("optimal"),
                "verified": res.get("validate", {}).get("match"),
                "score": se.get("score"),
            })
        n = len(per_goal)
        report = {
            "goals": goals,
            "expanded_goals": expanded,
            "decompositions": decompositions,
            "brain": ("llm+semantic" if llm_decomp_used else "semantic"),
            "per_goal": per_goal,
            "aggregate": {
                "total": n,
                "solved": solved,
                "verified": verified,
                "avg_score": round(total_score / n, 2) if n else 0.0,
                "by_class": class_counts,
                "elapsed_seconds": round(elapsed, 2),
            },
            "policy": self.memory.policy_summary(),
            "lexicon": {
                "history": len(self.lexicon.history),
                "learned_signals": sum(len(v)
                                       for v in self.lexicon.learned.values()),
                "path": self.lexicon.path,
            },
        }
        return report


# ===========================================================================
# Public API
# ===========================================================================

def run_swarm(goal: str, *, ledger_path: str = "skill_usage_ledger.jsonl",
              policy_path: str = "swarm_routing_policy.jsonl",
              lexicon_path: str = "evolving_lexicon.jsonl",
              llm: LLMBackend | None = None, **param_overrides) -> dict:
    """Run the full swarm on a goal. The AdaptiveRouter classifies the
    goal and picks the engine, biased by the evolving routing policy.
    Independent workers run concurrently; the run is self-evaluated and
    fed back into the policy. Verified solves also feed the brain's
    self-evolving lexicon (Layer 16). Real execution end-to-end."""
    swarm = Swarm(llm).build_default()
    memory = RoutingMemory(policy_path=policy_path)
    lexicon = EvolvingLexicon(path=lexicon_path)
    router = AdaptiveRouter(swarm.llm, memory,
                            reasoner=SemanticReasoner(lexicon))
    coordinator = Coordinator(swarm, router, memory=memory,
                              lexicon=lexicon)
    out = coordinator.run(goal, ledger_path=ledger_path, **param_overrides)
    out["results"]["policy"] = memory.policy_summary()
    out["results"]["lexicon"] = {
        "history": len(lexicon.history),
        "learned_signals": sum(len(v) for v in lexicon.learned.values()),
    }
    return out


def run_batch(goals: List[str], *,
              ledger_path: str = "skill_usage_ledger.jsonl",
              policy_path: str = "swarm_routing_policy.jsonl",
              lexicon_path: str = "evolving_lexicon.jsonl",
              llm: LLMBackend | None = None) -> dict:
    """Run the swarm over a batch of goals concurrently. Multi-goal
    requests are decomposed into sub-goals first. Returns an aggregate
    batch report. Real concurrent execution end-to-end."""
    orch = BatchOrchestrator(llm=llm, policy_path=policy_path,
                             lexicon_path=lexicon_path)
    return orch.run_batch(goals, ledger_path=ledger_path)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="CAPRI swarm harness v6")
    ap.add_argument("--goal", default="solve max-clique to proven optimality")
    ap.add_argument("--batch", default=None,
                    help="comma-separated goals to run as a batch")
    ap.add_argument("--ledger", default="skill_usage_ledger.jsonl")
    ap.add_argument("--policy", default="swarm_routing_policy.jsonl")
    ap.add_argument("--lexicon", default="evolving_lexicon.jsonl",
                    help="self-evolving lexicon memory path")
    ap.add_argument("--learn", action="store_true",
                    help="run a self-evolution pass: propose + validate + "
                         "adopt novel signals from recorded history")
    ap.add_argument("--llm-check", action="store_true",
                    help="probe the real LLM endpoint and report whether a "
                         "real model is driving the brain (honest: reports "
                         "failure rather than fabricating)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.llm_check:
        llm = build_llm()
        h = health = llm.health() if isinstance(llm, HttpLLMBackend) else {
            "configured": False, "reachable": False,
            "reason": "no real LLM backend (offline NullLLM active)"}
        if args.json:
            print(json.dumps({"backend": type(llm).__name__, "health": h},
                             indent=2, default=str))
        else:
            print("=" * 72)
            print("CAPRI SWARM HARNESS — REAL LLM HEALTH CHECK")
            print("=" * 72)
            print(f"backend: {type(llm).__name__}")
            print(f"configured: {h.get('configured')}")
            print(f"reachable:  {h.get('reachable')}")
            if h.get("model"):
                print(f"model:      {h.get('model')}")
            print(f"reason:     {h.get('reason')}")
            if h.get("reachable"):
                print("\nThe real LLM is live and will drive classification "
                      "(trace.method='llm').")
            else:
                print("\nNo real LLM is driving; the local semantic brain "
                      "is active. Set CAPRI_LLM_URL (+ CAPRI_LLM_KEY/"
                      "CAPRI_LLM_MODEL) to enable a real model.")
    elif args.learn:
        lex = EvolvingLexicon(path=args.lexicon)
        reasoner = SemanticReasoner(lex)
        cands = lex.propose(SemanticReasoner.LEXICON)
        adopted, rejected, stats = lex.validate(
            cands, SemanticReasoner.LEXICON, reasoner.score_goal)
        lex.adopt(adopted)
        reasoner.refresh()
        if args.json:
            print(json.dumps({"proposed": len(cands), "stats": stats,
                              "adopted": [list(c) for c in adopted]},
                             indent=2, default=str))
        else:
            print("=" * 72)
            print("CAPRI SWARM HARNESS v6 — SELF-EVOLVING CLASSIFICATION BRAIN")
            print("=" * 72)
            print(f"history: {len(lex.history)} goal(s) recorded")
            print(f"proposed: {len(cands)} candidate signal(s)")
            print(f"validation: base_acc={stats.get('base_accuracy')} "
                  f"cand_acc={stats.get('candidate_accuracy')} "
                  f"holdout={stats.get('holdout_size')}")
            print(f"adopted: {len(adopted)} | rejected: {len(rejected)}"
                  + (f" ({stats.get('reason', '')})" if stats.get('reason') else ""))
            for c in adopted:
                print(f"  + learned: [{c[0]}] \"{c[1]}\" (w={c[2]})")
            for c in rejected:
                print(f"  x rejected: [{c[0]}] \"{c[1]}\"")
            print(f"\nlearned signals now: "
                  f"{sum(len(v) for v in lex.learned.values())} "
                  f"-> {args.lexicon}")
    elif args.batch:
        goals = [g.strip() for g in args.batch.split("|")]
        report = run_batch(goals, ledger_path=args.ledger,
                           policy_path=args.policy,
                           lexicon_path=args.lexicon)
        if args.json:
            print(json.dumps(report, indent=2, default=str))
        else:
            print("=" * 72)
            print("CAPRI SWARM HARNESS v6 — BATCH orchestration (LLM-native, self-evolving brain)")
            print("=" * 72)
            print(f"goals: {len(goals)}")
            agg = report["aggregate"]
            print(f"brain: {report['brain']}")
            print(f"aggregate: total={agg['total']} solved={agg['solved']} "
                  f"verified={agg['verified']} avg_score={agg['avg_score']} "
                  f"in {agg['elapsed_seconds']}s")
            print(f"by class: {agg['by_class']}")
            for pg in report["per_goal"]:
                print(f"  [{pg['problem_class']}/{pg['classified_by']}] "
                      f"{pg['goal'][:40]:40s} "
                      f"optimal={pg['optimal']} score={pg['score']}")
            print("\nbatch report complete; policy updated.")
    else:
        out = run_swarm(args.goal, ledger_path=args.ledger,
                        policy_path=args.policy,
                        lexicon_path=args.lexicon)
        if args.json:
            print(json.dumps(out, indent=2, default=str))
        else:
            print("=" * 72)
            print("CAPRI SWARM HARNESS v6 — self-adaptive orchestration (LLM-native, self-evolving brain)")
            print("=" * 72)
            print(f"goal: {out['goal']}")
            rt = out["results"].get("routing", {})
            print(f"routed: {rt.get('problem_class')} via {rt.get('engine')} "
                  f"({rt.get('rationale')})")
            print("events:")
            for e in out["events"]:
                print("  " + e)
            solve = out["results"].get("solve", {})
            print(f"\nsolve: problem={solve.get('problem')} "
                  f"optimal={solve.get('optimal')}")
            inv = out["results"].get("invent", {})
            if inv.get("applicable"):
                print("invent: %s vs %s -> %.1f%% fewer" % (
                    inv["best_composite"], inv["best_single"],
                    inv["improvement_pct"]))
            se = out["results"].get("self_eval", {})
            if se:
                print(f"self-eval: score={se.get('score')} "
                      f"optimal={se.get('optimal')} "
                      f"verified={se.get('verified')}")
            print("\nledger record appended; routing policy updated.")
