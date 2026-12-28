#!/usr/bin/env python3
"""Inventory all pruned Android 16 projects and materialized namespace imports.

This is a static audit and candidate finder, NOT a Soong dependency resolver.
The build workflow must pass strict 'm nothing' before compiling recovery.
"""
import argparse, collections, json, os, re
from pathlib import Path
from xml.etree import ElementTree as ET

def rows(xml):
    root=ET.parse(xml).getroot()
    if root.tag!='manifest': raise ValueError('Expected repo manifest')
    out={}
    for p in root.findall('project'):
        path=p.get('path',p.get('name'))
        if path in out: raise ValueError('Duplicate manifest path: '+path)
        out[path]=p.attrib
    return root,out

def without_comments(s):
    # Preserve quoted strings and escaped quotes; strip only actual comments.
    return re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',
                  lambda m:m.group(0) if m.group(0).startswith('"') else ' ',
                  s,flags=re.S)

def audit(default,prune,effective):
    _,all_projects=rows(default); _,present=rows(effective)
    removed=ET.parse(prune).getroot().findall('remove-project')
    pruned={}
    for p in removed:
        matches=[x for x,v in all_projects.items()
                 if ((p.get('path') is None or x==p.get('path'))
                 and (p.get('name') is None or v['name']==p.get('name')))]
        if len(matches)!=1: raise ValueError('Removal selector missing or ambiguous: '+str(p.attrib))
        pruned[matches[0]]=all_projects[matches[0]]
    lock=json.loads((Path(__file__).resolve().parent/'mona16-provider-lock.json').read_text())
    restored=sorted(set(pruned)&set(present))
    missing=sorted(set(pruned)-set(present))
    if not set(lock['projects'])<=set(present): raise ValueError('Required pinned providers absent from effective manifest')
    return {
        'aosp_project_count':len(all_projects),'pruned_count':len(pruned),
        'effective_project_count':len(present),'restored_pruned_count':len(restored),
        'restored_pruned_projects':restored,'unrestored_pruned_count':len(missing),
        'unrestored_pruned_projects':[{**pruned[x],'path':x} for x in missing],
        'unrestored_by_top_level':dict(sorted(collections.Counter(x.split('/')[0] for x in missing).items())),
        'note':'Pruned does not mean required. Only real Soong graph can certify dependency closure.'
    }

def scan_namespace_imports(root):
    declarations={}; imports=[]
    for base,dirs,files in os.walk(root):
        dirs[:]=[x for x in dirs if x not in ('.repo','.git','out','__pycache__')]
        if 'Android.bp' not in files: continue
        bp=Path(base)/'Android.bp'
        if bp.is_symlink(): continue
        try: source=without_comments(bp.read_text(errors='replace'))
        except OSError: continue
        m=re.search(r'\bsoong_namespace\s*\{(.*?)\}',source,re.S)
        if not m: continue
        rel=bp.parent.relative_to(root).as_posix()
        declarations[rel]=bp.relative_to(root).as_posix()
        imp=re.search(r'\bimports\s*:\s*\[(.*?)\]',m.group(1),re.S)
        if imp:
            for val in re.findall(r'"([^"\\]+)"',imp.group(1)):
                imports.append((rel,val))
    absent=[{'from':x,'import':y,'directory_exists':(root/y).is_dir()}
            for x,y in sorted(set(imports)) if y not in declarations]
    return {'namespaces_found':len(declarations),'literal_imports_found':len(set(imports)),
            'missing_literal_namespace_imports':absent,
            'namespace_note':'Static literal import check; Soong is authoritative. No automatic source modifications.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--default',type=Path,required=True)
    p.add_argument('--prune',type=Path,required=True)
    p.add_argument('--effective',type=Path,required=True)
    p.add_argument('--android-root',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args(); result=audit(a.default,a.prune,a.effective)
    if a.android_root:result.update(scan_namespace_imports(a.android_root.resolve()))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(f"Scope audit: {result['pruned_count']} originally pruned; {result['restored_pruned_count']} restored; {result['unrestored_pruned_count']} remaining omitted (not necessarily needed).")
    if 'missing_literal_namespace_imports' in result:
        print('Static missing literal namespace imports:',len(result['missing_literal_namespace_imports']))
