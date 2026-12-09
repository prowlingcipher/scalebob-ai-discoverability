"""Exact, bounded comparisons of validated W1 observations; no trend estimator."""
import discovery_intelligence as w1

REQUEST_FIELDS=('engine','surface','provider','endpoint_id','capture_mode','requested_geography',
                'requested_search_mode','prompt_language','turn','request_settings')
OBSERVED_FIELDS=('model','capture_location','search_mode','personalization')
LAYERS=('provider_sources','citation_pills','markdown_links','displayed_citations','retrieved_links')


def read(run):
    errors=w1.validate_run(run,require_current_report=True)
    w1.require(not errors,'Invalid W1 input: '+'; '.join(errors))
    m,c,p,o=w1.load_run(run)
    f,u=w1.checked_analysis(run,m,c,p,o)
    return m,c,p,o,f,u


def assessment(data,o):
    m,_,_,_,findings,_=data
    rows=[f for f in findings if o['observation_id'] in w1.refs(f['observation_ids'])]
    target=[f for f in rows if f['brand'].casefold() in {a.casefold() for a in m['aliases']} and f['entity_type']=='vendor' and f['mention_scope']=='answer']
    mentions={f['mention'] for f in target}
    mention=next(iter(mentions)) if len(mentions)==1 and 'unknown' not in mentions else 'unknown'
    recs={f['recommendation'] for f in target if f['recommendation']!='unknown'}
    recommendation=next(iter(recs)) if len(recs)==1 else 'unknown'
    vendors=sorted({f['brand'] for f in rows if f['entity_type']=='vendor' and f['mention_scope']=='answer' and f['recommendation'] in {'yes','conditional'}})
    vendor_assessments={}
    for f in rows:
        if f['entity_type']=='vendor' and f['mention_scope']=='answer':
            vendor_assessments.setdefault(f['brand'],[]).append({'finding_id':f['finding_id'],'recommendation':f['recommendation'],'excerpt':f['evidence_excerpt']})
    discrepancies=[{'finding_id':f['finding_id'],'assessment':f['claim_assessment'],'excerpt':f['evidence_excerpt']} for f in rows if f['claim_assessment'] in {'mismatch','disputed','unknown'}]
    return {'mention':mention,'recommendation':recommendation,'recommended_vendors':vendors,'vendor_assessments':vendor_assessments,'finding_ids':[f['finding_id'] for f in rows],'positioning_claims':discrepancies}


def source_layers(o):
    # No pooling of provider candidates, visible citations and ordinary links.
    return {layer:sorted({x['url'] for x in (o.get(layer) or []) if isinstance(x,dict) and isinstance(x.get('url'),str)}) for layer in LAYERS}


def compare(previous,current,*,scope_equivalence=''):
    cur=read(current);prev=read(previous) if previous else None
    cm,_,_,co,_,_=cur
    result={'schema_version':'1.0','prior_run_id':prev[0]['run_id'] if prev else None,'current_run_id':cm['run_id'],
            'data_basis':'Saved observations; comparison creation is not a new capture.','pairs':[],'summary':[],
            'scope_equivalence_rationale':scope_equivalence,'limits':['Single paired draws describe sampled differences only; no trend, demand, ranking, conversion or causal claim.']}
    if not prev:
        result['limits'].append('No prior comparable history: baseline established.')
    used=set()
    for o in co:
        exact=[x for x in (prev[3] if prev else []) if x['exact_prompt']==o['exact_prompt'] and x['prompt_class']==o['prompt_class'] and x['engine']==o['engine'] and x['repeat_index']==o['repeat_index']]
        old=exact[0] if len(exact)==1 else None
        item={'current':f"{cm['run_id']}:{o['observation_id']}",'current_prompt':o['prompt_id'],'exact_prompt':o['exact_prompt'],
              'class':o['prompt_class'],'engine':o['engine'],'current_captured_at':o['captured_at'],
              'prior':f"{prev[0]['run_id']}:{old['observation_id']}" if old else None,
              'prior_prompt':old['prompt_id'] if old else None,'prior_captured_at':old['captured_at'] if old else None,
              'status':'not-comparable','limitations':[],'current_assessment':assessment(cur,o),'prior_assessment':assessment(prev,old) if old else None,
              'requested_settings':{k:o.get(k) for k in REQUEST_FIELDS},'prior_requested_settings':{k:old.get(k) for k in REQUEST_FIELDS} if old else None}
        problems=[]
        if not old: problems.append('No unique exact prompt/class/engine/repeat match; changed/unmatched/ambiguous prompt is not a trend pair.')
        else:
            used.add(old['observation_id'])
            if prev[0]['company_id']!=cm['company_id']:problems.append('Company identity differs.')
            if (previous/'context/company-profile.md').read_bytes()!=(current/'context/company-profile.md').read_bytes():problems.append('Context changed; establish a new documented baseline.')
            if prev[0]['scope']!=cm['scope']:
                if not scope_equivalence:problems.append('Scope changed without an explicit bounded equivalence review.')
                else:item['limitations'].append('Narrative scope differs; operator equivalence applies only to these exact matched prompts: '+scope_equivalence)
            if any(old.get(k)!=o.get(k) for k in REQUEST_FIELDS):problems.append('Requested collection surface/provider/settings differ.')
            for k in OBSERVED_FIELDS:
                a,b=old.get(k),o.get(k)
                if a is not None and b is not None and a!=b:problems.append('Known observed '+k+' differs.')
                elif a is None or b is None:item['limitations'].append('Unknown observed '+k+' limits inference.')
            item['limitations'].append('Session freshness, independence and personalization are not established by matching requested settings.')
            if old['status']!='success' or o['status']!='success':problems.append('Failed/partial/no-answer draw cannot substantiate comparison.')
            if old['observation_id'] not in prev[0]['reviewed_observations'] or o['observation_id'] not in cm['reviewed_observations']:problems.append('An observation is not assessed/reviewed.')
            if any(a['mention']=='unknown' for a in [item['prior_assessment'],item['current_assessment']]):problems.append('Target mention assessment is missing or ambiguous; not absence.')
            if old['captured_at'] and o['captured_at'] and w1.datetime.fromisoformat(old['captured_at'].replace('Z','+00:00'))>w1.datetime.fromisoformat(o['captured_at'].replace('Z','+00:00')):problems.append('Current observation predates prior observation.')
            if not problems:
                same_call=bool(old.get('gateway_call_id') and old.get('gateway_call_id')==o.get('gateway_call_id'))
                same_capture=bool(old.get('captured_at') and old['captured_at']==o.get('captured_at') and old['raw_answer']==o['raw_answer'] and old['markdown']==o['markdown'])
                item['status']='same-observation' if old['raw_sha256']==o['raw_sha256'] or same_call or same_capture else 'limited'
                if same_call or same_capture:item['limitations'].append('Same call/capture identity; reserialization is not an independent observation.')
                a,b=item['prior_assessment'],item['current_assessment']
                item['observed_mention_delta']=int(b['mention']=='yes')-int(a['mention']=='yes')
                new=set(b['recommended_vendors'])-set(a['recommended_vendors']);removed=set(a['recommended_vendors'])-set(b['recommended_vendors'])
                def explicit_no(assessment,vendor):
                    values={v['recommendation'] for v in assessment['vendor_assessments'].get(vendor,[])}
                    return values=={'no'}
                item['new_recommended_vendors']=sorted(v for v in new if explicit_no(a,v))
                item['removed_recommended_vendors']=sorted(v for v in removed if explicit_no(b,v))
                item['classification_gaps']={'newly_classified_not_established_new':sorted(new-set(item['new_recommended_vendors'])),'previously_recommended_now_unassessed':sorted(removed-set(item['removed_recommended_vendors']))}
                if any(item['classification_gaps'].values()):item['limitations'].append('Nonexhaustive vendor findings: missing recommendation classification is unknown, not a new or lost recommendation. Inspect exact saved answers before claiming a change.')
                item['recommendation_changed']=None if 'unknown' in {a['recommendation'],b['recommendation']} else a['recommendation']!=b['recommendation']
                if item['recommendation_changed'] is None:item['limitations'].append('Target recommendation assessment is missing/ambiguous in at least one draw; no recommendation-change claim.')
                before,after=source_layers(old),source_layers(o)
                item['sources_by_layer']={k:{'new':sorted(set(after[k])-set(before[k])),'removed':sorted(set(before[k])-set(after[k]))} for k in LAYERS}
                item['observed_answer_changed']=old['raw_answer']!=o['raw_answer'] or old['markdown']!=o['markdown']
        item['limitations'].extend(problems)
        result['pairs'].append(item)
    result['unmatched_prior']=[f"{prev[0]['run_id']}:{o['observation_id']}" for o in prev[3] if o['observation_id'] not in used] if prev else []
    for engine,cls in sorted({(p['engine'],p['class']) for p in result['pairs']}):
        group=[p for p in result['pairs'] if (p['engine'],p['class'])==(engine,cls)]
        matched=[p for p in group if p['status']=='limited']
        result['summary'].append({'engine':engine,'class':cls,'current_observations':len(group),'paired_distinct_successful_assessed':len(matched),
            'prior_target_mentions':sum(p['prior_assessment']['mention']=='yes' for p in matched),
            'current_target_mentions':sum(p['current_assessment']['mention']=='yes' for p in matched),
            'same_observation_replays':sum(p['status']=='same-observation' for p in group),
            'not_comparable':sum(p['status']=='not-comparable' for p in group)})
    return result
