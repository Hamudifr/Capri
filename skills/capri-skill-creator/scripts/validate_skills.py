#!/usr/bin/env python3
"""Deterministic skill audit v2 (2026-12-20 revamp): Agent Skills frontmatter spec + schema, truncation, provenance, size, cross-refs, catalog/bundles sync."""
import glob, os, re, sys
base = os.path.expanduser('~/workspace/custom-skills')
names = {os.path.basename(os.path.dirname(p)) for p in glob.glob(base+'/*/SKILL.md')} - {'_template'}
issues=[]
descs={}
fetch=open(os.path.expanduser('~/workspace/FETCH-CORE.md')).read() if os.path.exists(os.path.expanduser('~/workspace/FETCH-CORE.md')) else ''
for d in sorted(names):
    body=open(f'{base}/{d}/SKILL.md').read()
    y=open(f'{base}/{d}/skill.yaml').read() if os.path.exists(f'{base}/{d}/skill.yaml') else ''
    m=re.search(r'^description:\s*"?(.+?)"?\s*$', y, re.M)
    desc=m.group(1) if m else ''
    if not y: issues.append(f'{d}: missing skill.yaml')
    if not desc: issues.append(f'{d}: missing description')
    if desc and len(desc)<40: issues.append(f'{d}: description {len(desc)} chars <40')
    norm=re.sub(r'[^a-z0-9]','',desc.lower())
    if norm in {re.sub(r'[^a-z0-9]','',d.lower())}: issues.append(f'{d}: placeholder description')
    if desc in descs: issues.append(f'{d}: duplicate description of {descs[desc]}')
    elif desc: descs[desc]=d
    if d not in fetch: issues.append(f'{d}: not routed in FETCH-CORE')
    fm=re.search(r'^---\n.*?^description:\s*"?(.+?)"?\s*$.*?^---', body, re.M|re.S)
    if fm and fm.group(1)!=desc: issues.append(f'{d}: frontmatter description != skill.yaml')
    if len(desc)>170: issues.append(f'{d}: description {len(desc)} chars >170')
    if 'Provenance' in desc: issues.append(f'{d}: provenance leaked into description')
    if desc and not desc.rstrip().endswith(('.',')')): issues.append(f'{d}: description may be truncated')
    if not re.search(r'^(#{1,3} .*provenance|provenance[: (]|.*\bprovenance:)', body, re.M|re.I): issues.append(f'{d}: no provenance footer/section')
    for ref in re.findall(r'capri-[a-z0-9-]+', body):
        if ref not in names and ref not in ('capri-muse','capri-chatgpt','capri-coordination','capri-9b07','capri-orcin'): issues.append(f'{d}: dangling cross-ref {ref}')

    # revamp v2: spec frontmatter required (agentskills.io), name=dir, desc sync, size budget
    fm2=re.match(r'^---\n(.*?)\n---\n', body, re.S)
    if not fm2: issues.append(f'{d}: missing spec frontmatter')
    else:
        f=fm2.group(1)
        nm=re.search(r'^name:\s*(\S+)',f,re.M)
        if not nm or nm.group(1)!=d: issues.append(f'{d}: frontmatter name != dir')
        if d!='pre_delivery_surface_check' and not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*',d): issues.append(f'{d}: name not kebab spec')
        if len(d)>64: issues.append(f'{d}: name >64')
        if not re.search(r'^license:',f,re.M): issues.append(f'{d}: frontmatter missing license')
        if 'metadata:' not in f: issues.append(f'{d}: frontmatter missing metadata')
    if body.count(chr(10))>500: issues.append(f'{d}: SKILL.md >500 lines, split to references/')
    for sub in ('scripts','references','examples','evals'):
        for ref in re.findall(r'`('+sub+r'/[A-Za-z0-9_./-]+\.[a-z]+)`', body):
            ref=ref.rstrip('.,)')
            if '*' not in ref and not os.path.exists(f'{base}/{d}/{ref}'): issues.append(f'{d}: broken {ref}')

cat=open(base+'/CATALOG.md').read() if os.path.exists(base+'/CATALOG.md') else ''
for d in sorted(names):
    if f'({d}/SKILL.md)' not in cat: issues.append(f'{d}: missing from CATALOG.md (run build_catalog.py)')
print(f'{len(names)} skills, {len(issues)} issues')
for i in issues: print('-',i)
sys.exit(1 if issues else 0)
