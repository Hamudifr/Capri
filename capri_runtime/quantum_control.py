"""Hybrid quantum-adaptive Capri control plane (quantum-inspired, classical).

Honesty boundary: no quantum hardware, no speedup claim. The metaphor maps to
real control mechanisms:
- superposition: every candidate skill carries an amplitude before selection
- interference: overlap/conflict destructively interferes, dependency and
  complementarity constructively interfere
- entanglement: dependency edges force co-selection or explicit rejection
- decoherence: stale/unused skills decay unless revalidated
- measurement/collapse: greedy budget+permission constrained selection with trace
Goal is control/observability over many skills, not intelligence.
"""
from __future__ import annotations
import json, math, re
from dataclasses import dataclass, field

ALLOWED_LICENSES={"MIT","Apache-2.0","BSD-3-Clause","own","first-party"}
@dataclass(frozen=True)
class Skill:
    name:str; triggers:tuple[str,...]=(); cluster:str="general"; cost_tokens:int=400
    license:str="own"; provenance:str="first-party"; permissions:tuple[str,...]=()
    depends_on:tuple[str,...]=(); conflicts_with:tuple[str,...]=(); prior:float=0.5
    age_days:float=0.0; depth:str="stub"  # stub|full
    def validate(self):
        if not self.name or self.cost_tokens<=0: raise ValueError("invalid skill")
        if self.license not in ALLOWED_LICENSES: raise ValueError(f"license gate: {self.name} {self.license}")
        if not self.provenance: raise ValueError(f"provenance gate: {self.name}")
        if not 0<=self.prior<=1: raise ValueError("prior range")

@dataclass
class Candidate:
    skill:Skill; amplitude:float; relevance:float; interference:float=0.0; reasons:list[str]=field(default_factory=list)
    @property
    def probability(self): return self.amplitude**2

class QuantumControl:
    def __init__(self, skills, *, half_life_days=30.0, feedback=None):
        self.skills={s.name:s for s in skills}
        if len(self.skills)!=len(skills): raise ValueError("duplicate skill")
        for s in skills:
            s.validate()
            for d in s.depends_on:
                if d not in self.skills: raise ValueError(f"missing dependency {d} for {s.name}")
        self.half_life=half_life_days; self.feedback=dict(feedback or {})  # name->[-1,1]
        self.trace=[]
    # v2: stemming + synonym expansion (richer triggers without registry bloat)
    _SYN={"compress":"compression shrink summarize truncate","diagram":"diagramming architecture flowchart graph visualize","game":"gamedev phaser godot unity pygame play","memory":"remember recall session context learning","security":"audit vulnerability threat trust","design":"dashboard ui ux taste slop visual","agent":"agents fleet swarm orchestration","skill":"skills workflow","token":"tokens budget context cost","code":"codebase engineering software","test":"testing qa verify evaluation benchmark","research":"recent search investigate","video":"ffmpeg motion film animation","bug":"bugs diagnose hunting defect","review":"critique audit qa","build":"builder building create","minimal":"yagni lazy simple","spec":"specification driven plan","human":"humanizer writing voice natural","teach":"tutor socratic learning explain","remote":"control plane sessions approvals","parallel":"fleet swarm worktrees","mcp":"connector server tools","gemini":"embeddings rag live api","reverse":"binary decompile analysis","production":"deploy reliability engineering","harness":"optimization context memory","discord":"chat server general","persona":"voice character capri","operations":"github pr merge ledger protocol"}
    @staticmethod
    def _stem(w):
        for suf in ("ing","edly","ed","es","s"):
            if len(w)>4 and w.endswith(suf): return w[:-len(suf)]
        return w
    def _tokens(self,text):
        out=set()
        for w in re.findall(r"[a-z0-9]+",text.lower()):
            out.add(self._stem(w))
            for syn in self._SYN.get(w,"").split(): out.add(self._stem(syn))
        return out
    def _relevance(self,task,skill):
        words=self._tokens(task); hits=0.0; total=0
        for t in skill.triggers:
            tw=self._tokens(t); total+=max(1,len(tw)); hits+=len(words&tw)
            if t.lower() in task.lower(): hits+=1.0  # exact phrase bonus
        name_hits=len(words & {self._stem(x) for x in skill.name.replace("capri-","").replace("_","-").split("-")})
        if not skill.triggers and not name_hits: return 0.0
        return min(1.0,(hits/max(1,total))*1.4 + name_hits*0.22)
    def superposition(self,task):
        # v2: NO global interference here (v1 demoted correct skills before
        # selection). Interference is applied in measure() only vs selected.
        cands=[]
        for s in self.skills.values():
            rel=self._relevance(task,s)
            decoh=0.5**(s.age_days/self.half_life) if self.half_life>0 else 1.0
            fb=1.0+0.5*self.feedback.get(s.name,0.0)
            depth=1.05 if s.depth=="full" else 0.97
            amp=math.sqrt(max(0.0,rel))*(0.75+0.25*s.prior)*decoh*fb*depth
            cands.append(Candidate(s,amp,rel,reasons=[f"rel={rel:.2f}",f"decoherence={decoh:.2f}",f"feedback={fb:.2f}",f"depth={s.depth}"]))
        norm=math.sqrt(sum(c.probability for c in cands)) or 1.0
        for c in cands: c.amplitude/=norm
        return sorted(cands,key=lambda c:-c.probability)
    def measure(self,task,*,budget_tokens=4000,granted_permissions=(),max_skills=5,max_per_cluster=2,mode="balanced",min_relevance=0.05):
        """mode: quality|balanced|token — token/quality Pareto knob.
        Interference only vs already-selected; cluster cap by relevance
        margin (strong same-cluster skills are not dropped by a hard cap)."""
        lam={"quality":0.0,"balanced":0.15,"token":0.45}.get(mode)
        if lam is None: raise ValueError(f"unknown mode {mode}")
        granted=set(granted_permissions); selected=[]; spent=0; rejected=[]
        pool=[c for c in self.superposition(task) if c.probability>0 and c.relevance>=min_relevance]
        while pool and len(selected)<max_skills:
            def score(c):
                s=c.skill; f=1.0
                for x in selected:
                    if x.skill.name in s.depends_on or s.name in x.skill.depends_on: f*=1.20
                    elif x.skill.cluster==s.cluster and s.cluster!="general": f*=0.88
                return c.probability*f/(1.0+lam*s.cost_tokens/400.0)
            pool.sort(key=lambda c:-score(c)); c=pool.pop(0); s=c.skill
            same=[x for x in selected if x.skill.cluster==s.cluster]
            if len(same)>=max_per_cluster:
                best=max(x.relevance for x in same)
                if not (len(same)<4 and c.relevance>=max(0.45,0.75*best)):
                    rejected.append((s.name,"cluster-cap")); continue
                c.reasons.append("cluster-margin-pass")
            if not set(s.permissions)<=granted: rejected.append((s.name,"permission")); continue
            if any(x.skill.name in s.conflicts_with or s.name in x.skill.conflicts_with for x in selected):
                rejected.append((s.name,"conflict")); continue
            deps=[self.skills[d] for d in s.depends_on if d not in {x.skill.name for x in selected}]
            if any(not set(d.permissions)<=granted for d in deps):
                rejected.append((s.name,"dependency-permission")); continue
            cost=s.cost_tokens+sum(d.cost_tokens for d in deps)
            if spent+cost>budget_tokens: rejected.append((s.name,"budget")); continue
            for d in deps: selected.append(Candidate(d,0,0,reasons=[f"entangled-by:{s.name}"])); spent+=d.cost_tokens
            c.reasons.append(f"mode={mode}"); selected.append(c); spent+=s.cost_tokens
        result={"task":task,"selected":[c.skill.name for c in selected],"spent_tokens":spent,
                "budget_tokens":budget_tokens,"mode":mode,"rejected":rejected,
                "trace":[{"skill":c.skill.name,"p":round(c.probability,4),"reasons":c.reasons} for c in selected]}
        self.trace.append(result); return result
    def adapt(self,outcomes):
        """outcomes: name->success bool; bounded feedback, never invented."""
        for name,ok in outcomes.items():
            if name not in self.skills: raise ValueError(f"unknown skill {name}")
            v=self.feedback.get(name,0.0)+(0.2 if ok else -0.2)
            self.feedback[name]=max(-1.0,min(1.0,v))
        return dict(self.feedback)
    @classmethod
    def from_json(cls,text,**kw):
        raw=json.loads(text); skills=[]
        for r in raw:
            for k in ("triggers","permissions","depends_on","conflicts_with"):
                if k in r: r[k]=tuple(r[k])
            skills.append(Skill(**r))
        return cls(skills,**kw)

    def adapt_from_records(self,records):
        """Real eval outcomes only: records are dicts with 'skills' (iterable)
        and 'success' (bool|None). Unresolved (success None) are skipped and
        counted, never invented. Returns (feedback, applied, skipped)."""
        applied=skipped=0
        for r in records:
            ok=r.get("success")
            if ok is None: skipped+=1; continue
            names=[n for n in r.get("skills",()) if n in self.skills]
            if not names: skipped+=1; continue
            self.adapt({n:bool(ok) for n in names}); applied+=1
        return dict(self.feedback),applied,skipped
    def feedback_json(self):
        return json.dumps(self.feedback,sort_keys=True)
    def load_feedback_json(self,text):
        raw=json.loads(text)
        if not isinstance(raw,dict): raise ValueError("feedback must be object")
        for k,v in raw.items():
            if k not in self.skills: raise ValueError(f"unknown skill {k}")
            if not isinstance(v,(int,float)) or not -1.0<=float(v)<=1.0: raise ValueError("feedback range")
        self.feedback={k:float(v) for k,v in raw.items()}
        return dict(self.feedback)
