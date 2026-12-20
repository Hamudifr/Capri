#!/usr/bin/env python3
import json,pathlib,sys
p=pathlib.Path.home()/"workspace/custom-skills/capri-evolution/references/fitness.json"
d=json.loads(p.read_text()); skills=d.get("skills",d)
items=skills.items() if isinstance(skills,dict) else [(s.get("name"),s) for s in skills]
used=[k for k,v in items if isinstance(v,dict) and v.get("uses",0)>0]
deep=[k for k,v in items if isinstance(v,dict) and v.get("uses",0)>=3]
print(f"fitness used={len(used)} deep>=3={len(deep)}")
print("PASS" if used else "FAIL no real use recorded")
sys.exit(0 if used else 1)
