"""Research provenance, mode compatibility and bounded founder reports; no network."""
import csv
import io
import json
from pathlib import Path
import shutil
import unittest

import test_discovery_workflow as baseline


class ResearchModeTests(unittest.TestCase):
    cli = baseline.DiscoveryWorkflowTests.cli
    capture = baseline.DiscoveryWorkflowTests.capture
    import_capture = baseline.DiscoveryWorkflowTests.import_capture
    observations = baseline.DiscoveryWorkflowTests.observations
    manifest = baseline.DiscoveryWorkflowTests.manifest
    finding = baseline.DiscoveryWorkflowTests.finding
    write_findings = baseline.DiscoveryWorkflowTests.write_findings
    prompt = staticmethod(baseline.DiscoveryWorkflowTests.prompt)
    write_csv = staticmethod(baseline.DiscoveryWorkflowTests.write_csv)

    def setUp(self):
        baseline.DiscoveryWorkflowTests.setUp(self)
        self.research = self.base / 'research'
        shutil.copytree(baseline.ROOT / 'examples/discovery/workshop', self.research)
        self.prompts = self.research / 'buyer-prompts.csv'

    def initialize(self, *extra, ok=True, mode='workshop'):
        return self.cli('init', '--context', self.context, '--prompts', self.prompts,
                        '--run', self.run, '--run-id', 'synthetic-research-001',
                        '--scope', 'Fictional onboarding selection', '--synthetic',
                        '--mode', mode, '--research', self.research, *extra, ok=ok)

    def revise_research(self, change):
        p = self.research / 'question-research.json'
        data = json.loads(p.read_text())
        change(data)
        p.write_text(json.dumps(data))

    def import_first(self):
        question = next(csv.DictReader(io.StringIO(self.prompts.read_text())))['exact_prompt']
        self.import_capture(self.capture(exact_prompt=question))

    def test_workshop_preserves_contract_and_context_and_printable_brief(self):
        before = (self.context / 'company-profile.md').read_bytes()
        self.initialize()
        self.cli('validate', '--run', self.run, '--require-current-report')
        self.assertEqual('1.0', self.manifest()['schema_version'])
        self.assertEqual('0.1', self.manifest()['context_schema_version'])
        self.assertEqual(before, (self.run / 'context/company-profile.md').read_bytes())
        self.assertEqual(8, self.manifest()['counts']['planned_pairs'])
        self.assertEqual('workshop', self.manifest()['workflow_config']['mode'])
        brief = (self.run / 'intelligence-brief.md').read_text()
        self.assertLessEqual(len(brief.split()), 550)
        self.assertIn('BLOCKED', brief)
        self.assertIn('@page{size:A4', (self.run / 'intelligence-brief.html').read_text())

    def test_mode_requires_research_before_freeze(self):
        self.cli('init', '--context', self.context, '--prompts', self.prompts,
                 '--run', self.run, '--run-id', 'missing-research', '--scope', 'Synthetic',
                 '--mode', 'workshop', ok=False)
        self.assertFalse(self.run.exists())

    def test_every_question_needs_qualification(self):
        self.revise_research(lambda d: d['selections'].pop())
        self.initialize(ok=False)

    def test_observed_question_requires_exact_wording(self):
        self.revise_research(lambda d: d['signals'][1].update(observed_text='customer onboarding checklist'))
        self.initialize(ok=False)

    def test_keyword_or_paa_cannot_be_actual_buyer_question(self):
        for kind in ['search-keyword', 'search-paa']:
            with self.subTest(kind=kind):
                self.revise_research(lambda d: d['signals'][1].update(kind=kind))
                self.initialize(ok=False)

    def test_serp_snippet_is_not_full_public_question_inspection(self):
        self.revise_research(lambda d: d['signals'][1].update(access_status='snippet'))
        self.initialize(ok=False)

    def test_question_without_source_excerpt_is_rejected(self):
        self.revise_research(lambda d: d['signals'][0].update(observed_text='Invented evidence'))
        self.initialize(ok=False)

    def test_ai_question_dataset_needs_collection_method_and_corpus(self):
        self.revise_research(lambda d: d['signals'][1].update(kind='ai-question-dataset'))
        self.initialize(ok=False)

    def test_numeric_demand_needs_matching_original_evidence(self):
        self.revise_research(lambda d: d['signals'][0]['demand_indicators'][0].update(value=99999))
        self.initialize(ok=False)

    def test_search_estimate_cannot_be_observed_conversation_volume(self):
        self.revise_research(lambda d: d['signals'][0]['demand_indicators'][0].update(basis='observed-corpus'))
        self.initialize(ok=False)

    def test_absent_volume_is_allowed_and_not_converted_to_zero(self):
        self.revise_research(lambda d: d['signals'][0].update(demand_indicators=[]))
        self.initialize()
        data = json.loads((self.run / 'research/question-research.json').read_text())
        self.assertEqual([], data['signals'][0]['demand_indicators'])

    def test_missing_demand_limitations_fail(self):
        self.revise_research(lambda d: d['signals'][0].pop('demand_limitations'))
        self.initialize(ok=False)

    def test_no_available_signals_requires_explicit_limited_inferred_plan(self):
        rows = list(csv.DictReader(io.StringIO(self.prompts.read_text())))
        for row in rows:
            row.update(evidence_kind='inferred', evidence_refs='')
        self.write_csv(self.prompts, baseline.PROMPT_COLUMNS, rows)
        def limited(d):
            d.update(status='blocked', signals=[], attempts=[{'source':'Unavailable permitted research', 'status':'unavailable', 'outcome':'No access; no demand claimed.'}])
            for row in d['selections']:
                row.update(wording='inferred', signal_ids=[])
        self.revise_research(limited)
        self.initialize()
        self.assertIn('research status: blocked', (self.run / 'discovery-report.md').read_text())

    def test_nondefault_sample_needs_recorded_override(self):
        self.initialize('--engines', 'chatgpt', ok=False)
        self.initialize('--engines', 'chatgpt', '--plan-note', 'Only one actual manual surface available.')
        self.assertEqual(4, self.manifest()['counts']['planned_pairs'])

    def test_comprehensive_mode_retains_expandable_engine_configuration(self):
        self.initialize('--engines', 'chatgpt', 'gemini', 'manual-other', '--plan-note', 'Narrow research validation sample', mode='comprehensive')
        self.assertEqual(12, self.manifest()['counts']['planned_pairs'])
        self.assertIsNone(self.manifest()['workflow_config']['report_finding_limit'])

    def test_comprehensive_default_has_sixteen_pairs_and_full_detail(self):
        shutil.copyfile(baseline.ROOT / 'examples/discovery/input/buyer-prompts.csv', self.prompts)
        rows = list(csv.DictReader(io.StringIO(self.prompts.read_text())))
        self.revise_research(lambda d: d.update(selections=[{
            'prompt_id': p['prompt_id'], 'wording': 'inferred', 'signal_ids': [],
            'commercial_relevance': 'Fictional scope', 'selection_rationale': 'Strategic test scenario',
            'limitations': 'No real demand asserted'} for p in rows]))
        self.initialize(mode='comprehensive')
        self.assertEqual(16, self.manifest()['counts']['planned_pairs'])
        self.import_first()
        self.write_findings(*(self.finding(finding_id=f'F{i:03d}') for i in range(1, 26)))
        self.cli('report', '--run', self.run)
        self.assertIn('Showing 25/25', (self.run / 'discovery-report.md').read_text())

    def test_printable_brief_escapes_analyst_html(self):
        from discovery_brief import brief_html
        rendered = brief_html('# Safe heading\n<script>alert(1)</script>')
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)

    def test_research_and_configuration_are_immutable(self):
        self.initialize()
        path = self.run / 'research/evidence/synthetic.json'
        path.chmod(0o600)
        path.write_text(path.read_text() + 'changed')
        self.cli('validate', '--run', self.run, ok=False)

    def test_research_artifact_cannot_escape_pack(self):
        self.revise_research(lambda d: d['signals'][0].update(artifact='../outside.json'))
        self.initialize(ok=False)

    def test_incomplete_analysis_is_not_target_absence(self):
        self.initialize()
        self.import_first()
        self.cli('review', '--run', self.run, '--observation-id', 'O001')
        self.cli('report', '--run', self.run)
        self.assertIn('1 successful answers unassessed', (self.run / 'intelligence-brief.md').read_text())

    def test_brief_evidence_links_and_freshness(self):
        self.initialize()
        self.import_first()
        self.write_findings(self.finding())
        path = self.run / 'brief-input.json'
        data = json.loads(path.read_text())
        data['discoveries'] = [{'text':'A conditional shortlist emerged.', 'finding_ids':['F999']}]
        path.write_text(json.dumps(data))
        self.cli('report', '--run', self.run, ok=False)
        data['discoveries'][0]['finding_ids'] = ['F001']
        path.write_text(json.dumps(data))
        self.cli('validate', '--run', self.run, '--require-current-report', ok=False)
        self.cli('report', '--run', self.run)
        self.cli('validate', '--run', self.run, '--require-current-report')
        brief = self.run / 'intelligence-brief.md'
        brief.write_text('Untracked rewrite')
        self.cli('validate', '--run', self.run, ok=False)

    def test_workshop_bounds_display_without_dropping_records(self):
        self.initialize()
        self.import_first()
        self.write_findings(*(self.finding(finding_id=f'F{i:03d}') for i in range(1, 41)))
        self.cli('report', '--run', self.run)
        self.assertIn('Showing 20/40', (self.run / 'discovery-report.md').read_text())
        self.assertEqual(40, len(list(csv.DictReader(io.StringIO((self.run / 'findings.csv').read_text())))))
        self.assertEqual(baseline.ANSWER, self.observations()[0]['raw_answer'])

    def test_more_than_three_priorities_is_rejected(self):
        self.initialize()
        path = self.run / 'brief-input.json'
        data = json.loads(path.read_text())
        data['priorities'] = [{'text':'Unsupported filler', 'finding_ids':[]}]*4
        path.write_text(json.dumps(data))
        self.cli('report', '--run', self.run, ok=False)

    def test_fork_carries_provenance_without_replaying_answers(self):
        self.initialize()
        output = self.base / 'fork'
        self.cli('fork', '--run', self.run, '--output', output, '--run-id', 'synthetic-fork')
        self.cli('validate', '--run', output, '--require-current-report')
        self.assertEqual('', (output / 'observations.jsonl').read_text())
        self.assertEqual((self.run / 'research/question-research.json').read_bytes(), (output / 'research/question-research.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
