#!/usr/bin/env python3
"""Read validated saved inputs; export a new, sealed presentation directory only.

HTML requires the standard library. Explicit --pdf additionally uses optional
Playwright and a local Chromium installation; neither is a workflow dependency.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import report_presentation as presentation
import validate_context
from discovery_intelligence import json_bytes, private_destination, require, read_json
import discovery_execution as w2

NAMES={'context':'founder-summary','intelligence':'intelligence-brief',
       'execution':'execution-brief','automation':'recurring-brief'}


def sha(data):return hashlib.sha256(data).hexdigest()


def renderer_inventory():
    files={str(p.relative_to(presentation.ASSETS)):sha(p.read_bytes()) for p in presentation.ASSETS.rglob('*') if p.is_file()}
    for name in ('report_presentation.py','export_branded_report.py'):
        files['scripts/'+name]=sha(Path(__file__).with_name(name).read_bytes())
    return files


def context_summary(source):
    """Reuse supplied summary; otherwise excerpt existing section prose, no new claims."""
    supplied=source/'founder-summary.md'
    if supplied.exists():return supplied.read_text()
    profile=(source/'company-profile.md').read_text();parts=['# Company context — founder summary','',
        'Existing profile section summaries; no new research or factual interpretation.','']
    for block in re.split(r'^## ',profile,flags=re.M)[1:]:
        title,_,body=block.partition('\n')
        if title.strip()=='Changelog':continue
        prose=body.split('|',1)[0].strip()
        parts.extend(['## '+title.strip(),'',prose,''])
    parts.extend(['## Evidence and approval limits','',
        'Read company-profile.md, sources.csv and review-questions.md for claims, contradictions and unresolved review questions. Structural validation does not prove truth or founder approval.',''])
    return '\n'.join(parts)


def source_content(kind,source):
    actions=None;metadata='';support=[]
    if kind=='context':
        errors=validate_context.validate_pack(source);require(not errors,'Invalid context: '+'; '.join(errors))
        profile=(source/'company-profile.md').read_text();markdown=context_summary(source)
        fields=dict(re.findall(r'^([^:\n]+): (.+)$',profile,flags=re.M))
        metadata=' · '.join(['Profile v'+fields['Profile version'],fields['Status'], 'Research '+fields['Research date']])
        support=['company-profile.md','sources.csv','review-questions.md']
        fallback=fields['Company ID']
    elif kind=='intelligence':
        errors=w2.upstream.validate_run(source,require_current_report=True);require(not errors,'Invalid/current W1 report required: '+'; '.join(errors))
        m=read_json(source/'run-manifest.json');fallback=m['company_id']
        profile=(source/'context/company-profile.md').read_text()
        require((source/'intelligence-brief.md').is_file(),'This legacy run has no concise intelligence brief; prepare one through the existing W1 workflow first')
        markdown=(source/'intelligence-brief.md').read_text()
        support=['discovery-report.md','findings.csv','citation-opportunities.csv']
    elif kind=='execution':
        m,_,_,_,_,rows,_,_=w2.load(source,current=True);fallback=m['company_id']
        profile=(source/'upstream/context/company-profile.md').read_text();markdown=(source/'execution-brief.md').read_text()
        support=['action-plan.csv',*[a['artifact_ref'] for a in rows if a['artifact_ref']]]
    else:
        import discovery_automation as automation
        automation.validate(source);s,p=automation.load(source);fallback=s['company_id']
        cid=s['current_cycle'];require(cid,'No cycle briefing is available')
        c=read_json(source/f'cycles/{cid}/manifest.json')
        require(c['status']=='complete','Current cycle is incomplete; resolve its existing gate before exporting a current decision brief')
        # Reject a saved briefing from a different cycle, without repairing any state.
        require(s['last_successful_cycle']==cid and c.get('brief_revision'),'Current and successful briefing references disagree')
        require(s['outputs'].get('recurring-brief.md')==c['artifacts'].get(f'cycles/{cid}/brief-{c["brief_revision"]:03d}.md') or
                (source/'recurring-brief.md').read_bytes().replace(b'](./',b'](../../')==(source/f'cycles/{cid}/brief-{c["brief_revision"]:03d}.md').read_bytes(),
                'Saved current brief does not match the selected cycle archive')
        profile=(source/c['w1_ref']/'context/company-profile.md').read_text();markdown=(source/'recurring-brief.md').read_text()
        actions=list(automation.latest_actions(source,s).values())
        support=['action-ledger.jsonl',c['comparison_ref'],*[a['artifact_ref'] for a in actions if a.get('artifact_ref')]]
    return markdown,presentation.company_name(profile,fallback),actions,metadata,support


def export_pdf(html_path,pdf_path,browser=None):
    """Optional local print path. Block network requests; wait for embedded fonts."""
    try:from playwright.sync_api import sync_playwright, Error as BrowserError
    except ImportError as exc:raise ValueError('PDF is optional: install Playwright and a local Chromium, or print the standalone HTML from your browser') from exc
    with sync_playwright() as pw:
        options={'headless':True}
        if browser:options['executable_path']=browser
        try:instance=pw.chromium.launch(**options)
        except BrowserError as exc:raise ValueError('Optional PDF browser unavailable; install Chromium or use HTML/browser Print: '+str(exc)) from exc
        try:
            context=instance.new_context(offline=True)
            context.route(re.compile(r'^https?://'),lambda route:route.abort())
            # In-memory loading also works where managed browsers disallow file:
            # navigation. Everything required to render is embedded in the HTML.
            page=context.new_page();page.set_content(html_path.read_text(),wait_until='load')
            page.evaluate('document.fonts.ready')
            require(page.evaluate('document.fonts.check("400 10pt Manrope") && document.fonts.check("500 8pt \\\"IBM Plex Mono\\\"")'),'Embedded report fonts failed to load')
            page.pdf(path=str(pdf_path),format='A4',prefer_css_page_size=True,print_background=True,display_header_footer=False)
            require(pdf_path.read_bytes().startswith(b'%PDF-'),'Browser did not produce a PDF')
            return {'engine':'Chromium / Playwright','browser_version':instance.version,'network':'offline; HTTP(S) blocked','fonts_ready':True}
        except BrowserError as exc:raise ValueError('Optional PDF rendering failed; no export was sealed: '+str(exc)) from exc
        finally:instance.close()


def export(kind,source,output,*,pdf=False,browser=None,theme='light'):
    source=source.resolve();output=private_destination(output)
    require(not output.exists(),'Presentation destination must be new; never overwrite a sealed export')
    require(not output.is_relative_to(source) and not source.is_relative_to(output),'Export must be outside the source package')
    before=w2.files(source);markdown,company,actions,metadata,support=source_content(kind,source)
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.report-',dir=output.parent))
    try:
        name=NAMES[kind];html_path=temp/(name+'.html')
        html_path.write_text(presentation.render_markdown(markdown,kind=kind,company=company,actions=actions,metadata=metadata,theme=theme))
        (temp/(name+'.md')).write_text(markdown)
        for rel in dict.fromkeys(support):
            src=w2.local_file(source,rel);require(src.is_file() and not src.is_symlink(),'Missing/linked supporting file: '+rel)
            dest=temp/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dest)
        for notice in ('NOTICE.txt','Manrope-OFL.txt','IBM-Plex-Mono-OFL.txt'):
            dest=temp/'licenses'/notice;dest.parent.mkdir(exist_ok=True);shutil.copyfile(presentation.ASSETS/notice,dest)
        pdf_info=export_pdf(html_path,temp/(name+'.pdf'),browser) if pdf else None
        require(before==w2.files(source),'Source changed during presentation export; retry only after resolving source integrity')
        receipt={'presentation_version':'1.0','kind':kind,'theme':theme,'source_inventory':before,'renderer_inventory':renderer_inventory(),
            'outputs':w2.files(temp),'pdf':pdf_info,'notes':'Derived presentation only; supporting files are a selected review subset, not a complete workflow package. Original source history and evidence remain authoritative.'}
        (temp/'presentation-receipt.json').write_bytes(json_bytes(receipt));temp.rename(output)
    finally:
        if temp.exists():shutil.rmtree(temp)
    return {'output':str(output),'html':name+'.html','pdf':name+'.pdf' if pdf else None,'source_unchanged':True}


def check(source,output):
    receipt=read_json(output/'presentation-receipt.json')
    source_content(receipt['kind'],source.resolve())
    require(w2.files(source)==receipt['source_inventory'],'Presentation is stale: source package changed')
    require(renderer_inventory()==receipt['renderer_inventory'],'Presentation is stale: renderer or brand assets changed; export to a new directory')
    require({k:v for k,v in w2.files(output).items() if k!='presentation-receipt.json'}==receipt['outputs'],'Presentation outputs changed')
    return {'validation':'PASS','kind':receipt['kind'],'source_current':True,'renderer_current':True}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    e=sub.add_parser('export');e.add_argument('--kind',choices=NAMES,required=True);e.add_argument('--source',type=Path,required=True);e.add_argument('--output',type=Path,required=True)
    e.add_argument('--pdf',action='store_true');e.add_argument('--browser',help='Optional installed Chromium executable');e.add_argument('--theme',choices=('light','dark'),default='light')
    c=sub.add_parser('check');c.add_argument('--source',type=Path,required=True);c.add_argument('--output',type=Path,required=True)
    args=p.parse_args(argv)
    try:
        result=check(args.source,args.output) if args.command=='check' else export(args.kind,args.source,args.output,pdf=args.pdf,browser=args.browser,theme=args.theme)
        print(json.dumps(result));return 0
    except (ValueError,OSError,KeyError) as exc:print(str(exc),file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
