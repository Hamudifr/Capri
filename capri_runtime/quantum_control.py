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
from dataclasses import dataclass, field, asdict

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
    def _relevance(self,task,skill):
        words=set(re.findall(r"[a-z0-9]+",task.lower())); hits=0; total=0
        for t in skill.triggers:
            tw=set(re.findall(r"[a-z0-9]+",t.lower())); total+=max(1,len(tw)); hits+=len(words&tw)
        name_hits=len(words & set(skill.name.replace("capri-","").split("-")))
        return min(1.0,(hits/max(1,total))*1.5 + name_hits*0.25) if skill.triggers or name_hits else 0.0
    def superposition(self,task):
        cands=[]
        for s in self.skills.values():
            rel=self._relevance(task,s)
            decoh=0.5**(s.age_days/self.half_life) if self.half_life>0 else 1.0
            fb=1.0+0.5*self.feedback.get(s.name,0.0)
            depth=1.15 if s.depth=="full" else 0.85
            amp=math.sqrt(max(0.0,rel))* (0.5+0.5*s.prior)*decoh*fb*depth
            c=Candidate(s,amp,rel,reasons=[f"rel={rel:.2f}",f"decoherence={decoh:.2f}",f"feedback={fb:.2f}",f"depth={s.depth}"])
            cands.append(c)
        # interference: same cluster overlap destructive unless dependency-linked
        by={c.skill.name:c for c in cands}
        for c in cands:
            for o in cands:
                if o is c or o.amplitude==0: continue
                if o.skill.name in c.skill.depends_on: c.interference+=0.15*o.amplitude; c.reasons.append(f"entangled+{o.skill.name}")
                elif o.skill.cluster==c.skill.cluster and c.skill.cluster!="general":
                    c.interference-=0.08*o.amplitude
                if o.skill.name in c.skill.conflicts_with: c.interference-=0.35*o.amplitude; c.reasons.append(f"conflict-{o.skill.name}")
            c.amplitude=max(0.0,c.amplitude+c.interference)
        norm=math.sqrt(sum(c.probability for c in cands)) or 1.0
        for c in cands: c.amplitude/=norm
        return sorted(cands,key=lambda c:-c.probability)
    def measure(self,task,*,budget_tokens=4000,granted_permissions=(),max_skills=5,max_per_cluster=2):
        granted=set(granted_permissions); selected=[]; spent=0; rejected=[]
        for c in self.superposition(task):
            if c.probability<=0 or len(selected)>=max_skills: continue
            s=c.skill
            if sum(1 for x in selected if x.skill.cluster==s.cluster)>=max_per_cluster: rejected.append((s.name,"cluster-cap")); continue
            if not set(s.permissions)<=granted: rejected.append((s.name,"permission")); continue
            if any(x.skill.name in s.conflicts_with or s.name in x.skill.conflicts_with for x in selected):
                rejected.append((s.name,"conflict")); continue
            # entanglement closure cost
            deps=[self.skills[d] for d in s.depends_on if d not in {x.skill.name for x in selected}]
            cost=s.cost_tokens+sum(d.cost_tokens for d in deps)
            if spent+cost>budget_tokens: rejected.append((s.name,"budget")); continue
            for d in deps:
                if not set(d.permissions)<=granted: rejected.append((s.name,f"dependency-permission:{d.name}")); cost=None; break
            if cost is None: continue
            for d in deps: selected.append(Candidate(d,0,0,reasons=[f"entangled-by:{s.name}"])); spent+=d.cost_tokens
            selected.append(c); spent+=s.cost_tokens
        result={"task":task,"selected":[c.skill.name for c in selected],"spent_tokens":spent,
                "budget_tokens":budget_tokens,"rejected":rejected,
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
