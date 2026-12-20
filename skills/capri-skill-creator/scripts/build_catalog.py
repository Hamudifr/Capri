#!/usr/bin/env python3
"""Regenerate CATALOG.md + bundles.json from registry (deterministic, no LLM)."""
import os,re,json
from collections import defaultdict
base=os.path.expanduser('~/workspace/custom-skills')
reg={x['name']:x for x in json.load(open(base+'/capri-quantum-control/registry.json'))}
g=defaultdict(list)
for d in sorted(reg): g[reg[d].get('cluster','general')].append(d)
out=['# Capri Skills Catalog (generated, revamp v2)','',
f"{len(reg)} skills. Agent Skills frontmatter + Capri metadata; body on trigger; scripts/references/examples/evals on demand. Regenerate: `python3 capri-skill-creator/scripts/build_catalog.py`.",'']
for c in sorted(g):
 out += [f'## {c} ({len(g[c])})','']
 for d in g[c]:
  y=open(f'{base}/{d}/skill.yaml').read(); desc=re.search(r'^description:\s*"?(.+?)"?\s*$',y,re.M).group(1)
  marks=[m for m in ('scripts','references','examples','evals') if os.path.isdir(f'{base}/{d}/{m}')]
  out.append(f'- [{d}]({d}/SKILL.md) — {desc}'+(f' `{" ".join(marks)}`' if marks else ''))
 out.append('')
open(base+'/CATALOG.md','w').write('\n'.join(out))
json.dump({'version':2,'bundles':{c:sorted(v) for c,v in g.items()},'count':len(reg)},open(base+'/bundles.json','w'),indent=1)
print(len(reg),'skills catalog+bundles regenerated')
