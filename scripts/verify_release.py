#!/usr/bin/env python3
"""Verify a sealed participant directory without Git or third-party dependencies."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote,urlsplit

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def headings(text):
    result=set(re.findall(r'\bid=[\"\']([^\"\']+)',text));counts={}
    for value in re.findall(r'^#{1,6}\s+(.+?)\s*#*$',text,re.M):
        slug=re.sub(r'[^\w\- ]','',value.lower()).replace(' ','-')
        n=counts.get(slug,0);counts[slug]=n+1
        result.add(slug+(f'-{n}' if n else ''))
    return result


def internal_links(root,paths):
    errors=[];count=0
    for relative in paths:
        if not relative.endswith('.md'):continue
        path=root/relative;text=path.read_text(encoding='utf-8')
        # Literal commands and template examples are not navigable document links.
        text=re.sub(r'^(```|~~~).*?^\1\s*$', '',text,flags=re.M|re.S)
        text=re.sub(r'`[^`\n]+`','',text)
        for target in re.findall(r'\[[^\]\n]+\]\(([^)\n]+)\)',text):
            target=target.strip('<>');u=urlsplit(target)
            if u.scheme or u.netloc:continue
            count+=1
            dest=(path.parent/unquote(u.path)).resolve() if u.path else path
            if not dest.is_relative_to(root.resolve()) or not dest.exists():
                errors.append(f'{relative}: missing/escaping link {target}');continue
            if u.fragment and dest.suffix=='.md' and unquote(u.fragment) not in headings(dest.read_text(encoding='utf-8')):
                errors.append(f'{relative}: missing anchor {target}')
    return count,errors


def verify(root):
    root=root.resolve();errors=[]
    allowed=json.loads((root/'release/allowlist.json').read_text(encoding='utf-8'))['files']
    if len(allowed)!=len(set(allowed)):errors.append('Duplicate allowlist entry')
    for name in allowed:
        if Path(name).is_absolute() or '..' in Path(name).parts:raise ValueError('Unsafe allowlist path: '+name)
        p=root/name
        if not p.is_file() or p.is_symlink():errors.append('Missing/linked release file: '+name)
    # Ignore only Git internals and Python's runtime bytecode caches, never company output.
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and
            '.git' not in p.relative_to(root).parts and '__pycache__' not in p.relative_to(root).parts}
    if actual!=set(allowed):errors.append('File inventory differs: '+str(sorted(actual^set(allowed))))
    sums=json.loads((root/'SHA256SUMS.json').read_text(encoding='utf-8'))
    if set(sums)!=set(allowed)-{'SHA256SUMS.json'}:raise ValueError('Hash inventory differs from allowlist')
    for name,digest in sums.items():
        p=root/name
        if not p.is_file() or p.is_symlink() or sha(p)!=digest:errors.append('Hash mismatch: '+name)
    provenance=json.loads((root/'assets/reports/provenance.json').read_text(encoding='utf-8'))
    for name,record in provenance['files'].items():
        if sha(root/'assets/reports'/name)!=record['sha256']:errors.append('Approved asset changed: '+name)
    count,links=internal_links(root,allowed);errors.extend(links)
    if errors:raise ValueError('\n'.join(errors))
    return {'validation':'PASS','files':len(allowed),'hashes':len(sums),'internal_links':count,'git_required':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);args=p.parse_args()
    try:print(json.dumps(verify(args.root)));return 0
    except (ValueError,OSError,KeyError) as exc:print(str(exc));return 1


if __name__=='__main__':raise SystemExit(main())
