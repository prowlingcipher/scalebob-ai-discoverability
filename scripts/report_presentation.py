"""Derived ScaleBob report presentation. Standard library; no analysis or state writes."""
from __future__ import annotations

import base64
import html
import re
from pathlib import Path
from urllib.parse import urlsplit

ASSETS = Path(__file__).resolve().parents[1] / 'assets/reports'
KINDS = {
    'context': ('00', 'Company context', 'Founder summary'),
    'intelligence': ('01', 'Discovery intelligence', 'Intelligence brief'),
    'execution': ('02', 'Discovery execution', 'Execution brief'),
    'automation': ('03', 'Discoverability automation', 'Recurring decision brief'),
}
FONT_FILES = (('Manrope',400,'manrope-regular.woff2'),
              ('Manrope',700,'manrope-bold.woff2'),
              ('Manrope',800,'manrope-extrabold.woff2'),
              ('IBM Plex Mono',500,'ibm-plex-mono-medium.woff2'))


def data_uri(path, mime):
    return 'data:'+mime+';base64,'+base64.b64encode(path.read_bytes()).decode('ascii')


def company_name(profile, fallback):
    """Use an explicit document heading, never title-case a company's identity."""
    heading = re.search(r'^# (.+?)\s+[—–]\s+.+$', profile, re.M)
    return heading[1].strip() if heading else fallback


def safe_link(target):
    if any(ord(c)<32 for c in target) or '\\' in target:
        return False
    try:u=urlsplit(target)
    except ValueError:return False
    return (u.scheme in {'http','https'} and bool(u.netloc)) or (not u.scheme and not u.netloc and not target.startswith('/'))


def plain(text):
    escaped=html.escape(text)
    return re.sub(r'\b(?:[CFUOPXS]\d{3,}|K[a-f0-9]{20}|cycle-[a-f0-9]{20})\b',
                  r'<span class="evidence-ref">\g<0></span>',escaped)


def inline(text):
    """Small escaped Markdown subset. Source HTML, images and scripts stay inert."""
    pieces=[];pos=0
    for m in re.finditer(r'\[([^\]\n]+)\]\(([^)\n]+)\)|\*\*([^*\n]+)\*\*|`([^`\n]+)`',text):
        pieces.append(plain(text[pos:m.start()]))
        if m[1] is not None:
            label=plain(m[1]);target=m[2]
            pieces.append('<a href="'+html.escape(target,quote=True)+'">'+label+'</a>' if safe_link(target) else label+' ('+plain(target)+')')
        elif m[3] is not None:pieces.append('<strong>'+plain(m[3])+'</strong>')
        else:pieces.append('<code>'+html.escape(m[4])+'</code>')
        pos=m.end()
    pieces.append(plain(text[pos:]));return ''.join(pieces)


def paragraphs(lines):
    out=[];listing=False
    for line in lines:
        if not line.strip():continue
        if line.startswith('- '):
            if not listing:out.append('<ul>');listing=True
            out.append('<li>'+inline(line[2:])+'</li>');continue
        if listing:out.append('</ul>');listing=False
        field=re.match(r'^(Why|Prepared|Evidence|Decision needed|Next check|Blockers|Data dates|Next trigger|Delivery):\s*(.*)$',line)
        if field:
            cls='field-evidence' if field[1]=='Evidence' else 'field'
            out.append(f'<p class="{cls}"><span class="label">'+html.escape(field[1])+':</span> '+inline(field[2])+'</p>')
        else:out.append('<p>'+inline(line)+'</p>')
    if listing:out.append('</ul>')
    return '\n'.join(out)


def action_register(actions):
    """Name every recorded action. Display states; do not derive or change decisions."""
    groups={key:[] for key in ('Pending review','Revision requested','Approved · awaiting execution',
        'Deferred','Blocked','Implemented · verification pending','Completed · verification recorded','Rejected','Other recorded state')}
    for a in actions:
        decision=a.get('decision_state','unknown');execution=a.get('execution_state','not-executed');verification=a.get('verification_state','unknown')
        if execution in {'executed','executed-unverified'}:
            group='Completed · verification recorded' if verification in {'verified-local','operator-verified'} else 'Implemented · verification pending'
        elif execution!='not-executed':group='Other recorded state'
        else:group={'awaiting-decision':'Pending review','revise':'Revision requested','approved':'Approved · awaiting execution',
                    'deferred':'Deferred','blocked':'Blocked','rejected':'Rejected'}.get(decision,'Other recorded state')
        groups[group].append(a)
    out=[]
    for label,rows in groups.items():
        if not rows:continue
        out.append('<div class="action-group"><h3>'+html.escape(label)+'</h3>')
        for a in rows:
            title=a.get('title','Unnamed recorded action');aid=a.get('source_action_id','');ref=a.get('artifact_ref')
            name=plain(f'{aid}: {title}')
            if ref and safe_link(ref):name='<a href="'+html.escape(ref,quote=True)+'">'+name+'</a>'
            out.append('<article class="action"><h4>'+name+'</h4>')
            state=' · '.join([a.get('decision_state','unknown'), 'execution '+a.get('execution_state','not-executed'), 'verification '+a.get('verification_state','unknown')])
            if a.get('verification_state')=='verified-local':state+=' · synthetic local test only'
            out.append('<p class="action-state">'+html.escape(state)+'</p>')
            if a.get('decision_request'):out.append('<p>'+inline(a['decision_request'])+'</p>')
            details=f"Revision {a.get('revision','unknown')} · {a.get('action_key','unknown')}"
            out.append('<p class="action-binding">'+html.escape(details)+'</p></article>')
        out.append('</div>')
    empty=[label for label in ('Pending review','Approved · awaiting execution','Deferred','Blocked','Completed · verification recorded') if not groups[label]]
    if empty:out.append('<p class="empty-states">None recorded: '+html.escape('; '.join(empty))+'.</p>')
    out.append('<p class="review-boundary">Approval is not implementation or a verified outcome. Operator-reported verification and synthetic local verification remain distinct; see the recorded states and original receipts.</p>')
    return '\n'.join(out)


def render_markdown(markdown, *, kind, company=None, actions=None, metadata='', theme='light'):
    number,workflow,title=KINDS[kind]
    if theme not in {'light','dark'}:raise ValueError('Unknown report masthead theme')
    lines=markdown.splitlines();heading=next((x[2:] for x in lines if x.startswith('# ')),title)
    company=company or re.split(r'\s+[—–]\s+',heading,maxsplit=1)[0]
    sections=[];intro=[];body=intro
    for line in lines:
        if line.startswith('# '):continue
        if line.startswith('## '):
            body=[];sections.append((line[3:],body))
        else:body.append(line)
    content=['<div class="intro">'+paragraphs(intro)+'</div>']
    for i,(name,body) in enumerate(sections,1):
        boundary=name in {'Review boundary','Next and limits'}
        content.append('<section class="section'+(' limits' if boundary else '')+'"><h2 class="section-heading"><span class="section-number">'+f'{i:02d}'+'</span>'+inline(name)+'</h2>')
        if kind=='automation' and name=='Decisions and execution' and actions is not None:
            content.append(action_register(actions))
        else:content.append(paragraphs(body))
        content.append('</section>')
    fonts='\n'.join("@font-face{font-family:'"+family+"';font-style:normal;font-weight:"+str(weight)+";font-display:block;src:url('"+data_uri(ASSETS/filename,'font/woff2')+"') format('woff2')}" for family,weight,filename in FONT_FILES)
    logo=data_uri(ASSETS/f'scalebob-logo-{theme}.svg','image/svg+xml')
    notices='\n\n'.join((ASSETS/name).read_text() for name in ('NOTICE.txt','Manrope-OFL.txt','IBM-Plex-Mono-OFL.txt'))
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:; font-src data:; base-uri \'none\'; form-action \'none\'">'
        '<meta name="generator" content="ScaleBob report presentation 1.0"><title>'+html.escape(company+' — '+title)+'</title><style>'+fonts+'\n'+(ASSETS/'report.css').read_text()+'</style></head>'
        '<body><main class="sheet report-'+kind+'"><header class="masthead'+(' masthead-dark' if theme=='dark' else '')+'">'
        '<img class="wordmark" width="510" height="130" alt="ScaleBob" src="'+logo+'"><div class="edition">AI Discoverability Kit<br>Private report · '+number+'</div></header>'
        '<div class="title-block"><p class="eyebrow">'+html.escape(workflow)+'</p><h1>'+html.escape(company)+'</h1><p class="subtitle">'+html.escape(title)+'</p>'
        +('<p class="metadata">'+html.escape(metadata)+'</p>' if metadata else '')+'</div>'+'\n'.join(content)
        +'<footer class="report-footer"><span>Founder-led GTM.<br>Built around your business.</span><span class="folio">ScaleBob / '+number+'<br>Evidence and review states preserved</span></footer>'
        '<details class="asset-notices"><summary>Asset and font licensing notices</summary><pre>'+html.escape(notices)+'</pre></details></main></body></html>\n')
