"""Small evidence-linked founder brief from the same validated run, not a new workflow."""


EMPTY_BRIEF = {"discoveries": [], "commercial_meaning": [], "priorities": [], "limitations": ""}


def validate_brief(data, findings, citations, claims):
    def require(value, message):
        if not value:
            raise ValueError(message)
    require(isinstance(data, dict) and set(data) == set(EMPTY_BRIEF), "Brief input needs discoveries, commercial_meaning, priorities, limitations")
    fids = {f["finding_id"] for f in findings}
    uids = {c["source_id"] for c in citations}
    for section, limit in (("discoveries", 3), ("commercial_meaning", 2), ("priorities", 3)):
        items = data[section]
        require(isinstance(items, list) and len(items) <= limit, "Too many brief items: " + section)
        for item in items:
            require(isinstance(item, dict) and isinstance(item.get("text"), str) and 0 < len(item["text"].split()) <= 30, "Brief statements must have 1–30 words")
            fs, us, cs = (item.get(k, []) for k in ("finding_ids", "source_ids", "context_claim_ids"))
            require(all(isinstance(x, list) for x in (fs, us, cs)), "Brief references must be lists")
            require(set(fs) <= fids and set(us) <= uids and set(cs) <= set(claims), "Dangling brief evidence reference")
            require(fs or us, "A brief claim/priority needs findings or source evidence; context alone is not an observed result")
    require(isinstance(data["limitations"], str) and len(data["limitations"].split()) <= 45, "Brief additional limitations: maximum45 words")


def render_brief(m, prompts, observations, findings, citations, data, contains_alias):
    """Only evaluated/reviewed answers support target absence; omitted entities stay unknown."""
    lines = [f"# {m['company_id']} — discovery intelligence", "",
             f"{m['workflow_config']['mode'].capitalize()} · {m['created_at'][:10]} · context v{m['profile_version']} ({m['context_status']})", "",
             "## What did we discover?", ""]
    if not any(o['status'] == 'success' for o in observations):
        lines += ["**BLOCKED: no successful actual answers.** No discovery finding can be made.", ""]
    def items(section):
        result = []
        for row in data[section]:
            refs = row.get('finding_ids', []) + row.get('source_ids', []) + row.get('context_claim_ids', [])
            result.append(f"- {row['text']} ({', '.join(refs)})")
        return result
    lines += items('discoveries') or ["No commercial conclusions supplied yet; missing analysis is not absence."]
    lines += ["", "## What evidence supports it?", ""]
    reviewed = set(m['reviewed_observations'])
    for engine in m['engines']:
        eligible = {o['observation_id'] for o in observations if o['engine'] == engine and o['status'] == 'success' and o['prompt_class'] == 'unbranded'}
        target = [f for f in findings if f['entity_type'] == 'vendor' and f['mention_scope'] == 'answer' and contains_alias(f['brand'], m['aliases'])]
        assessed = set()
        present = set()
        for f in target:
            ids = set(f['observation_ids'].split(';')) & eligible & reviewed
            if f['mention'] in {'yes', 'no'}:
                assessed |= ids
            if f['mention'] == 'yes':
                present |= ids
        lines.append(f"- {engine}: target mentioned in {len(present)}/{len(assessed)} explicitly assessed unbranded answers; {len(eligible)-len(assessed)} successful answers unassessed.")
    success = sum(o['status'] == 'success' for o in observations)
    pairs = len({(o['prompt_id'], o['engine']) for o in observations if o['status'] == 'success'})
    lines += [f"- Capture coverage: {pairs}/{len(prompts)*len(m['engines'])} planned pairs successful; {len(observations)-success} non-success records; {sum(bool(o.get('no_citations')) for o in observations if o['status']=='success')} successful answers uncited. Repeat draws remain separate records.",
              "- Branded probes are separate. Read exact questions, recommendations and excerpts in [the evidence report](discovery-report.md) and [findings](findings.csv).", "",
              "## Why does it matter commercially?", ""]
    lines += items('commercial_meaning') or ["Commercial implications await evidence review."]
    lines += ["", "## What should we do next?", ""]
    lines += items('priorities') or ["Review the evidence before selecting actions; no unsupported priorities generated."]
    lines += ["", "**Limits:** One exploratory sample, not demand, conversions or actual coding-agent selection. Requested geography is not verified location; model/session/search conditions may be unknown. Citations do not establish support. " + data['limitations'], "",
              "Complete original answers, research provenance and snapshots remain in this private run. Priorities are hypotheses for owner review; no publication or downstream execution is implied.", ""]
    result = '\n'.join(lines)
    if len(result.split()) > 550:
        raise ValueError("Founder brief exceeds550 words; shorten analyst input")
    return result


def brief_html(markdown, *, company=None):
    from report_presentation import render_markdown
    return render_markdown(markdown, kind='intelligence', company=company)
