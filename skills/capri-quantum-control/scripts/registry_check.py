#!/usr/bin/env python3
"""Registry vs skill dirs: no phantoms, no missing."""
import json,os,sys
root=os.path.expanduser("~/workspace/custom-skills")
reg=json.load(open(os.path.join(root,"capri-quantum-control/registry.json")))
entries=reg if isinstance(reg,list) else reg.get("skills",reg)
names={e["name"] if isinstance(e,dict) else e for e in entries}
dirs={d for d in os.listdir(root) if os.path.isdir(os.path.join(root,d))}
print(f"registry={len(names)} dirs={len(dirs)} phantom={sorted(names-dirs)} missing={sorted(dirs-names)}")
sys.exit(0 if names==dirs else 1)
