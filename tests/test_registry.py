import json
from pathlib import Path
import tempfile
import unittest
from transdev.engine import analyze
from transdev.models import Organization, Scenario
from transdev.registry import Registry, RegistryConflict, changes, coverage, edit_entity
from transdev.store import Store

ROOT = Path(__file__).resolve().parents[1]

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(f'{self.temp.name}/test.sqlite3')
        self.registry = Registry(self.store)
        self.org = Organization.model_validate_json((ROOT / 'data/personas/roles.json').read_text())
        self.base = self.registry.initialize(self.org)

    def save(self, org, revision=1):
        return self.registry.save(org, expected_revision=revision, editor='Test administrator', reason='Review assignment')

    def test_initialize_once_and_history_preserves_previous_knowledge(self):
        persona = self.org.personas[0].model_dump() | {'name': 'Revised workshop owner', 'remit': 'Keep vehicles serviceable'}
        revised = edit_entity(self.org, 'personas', persona['id'], persona)
        saved = self.save(revised)
        self.assertEqual(saved.revision, 2)
        reopened = Registry(Store(self.store.path))
        self.assertEqual(reopened.initialize(self.org).organization, revised)
        self.assertEqual(reopened.load(1).organization, self.org)
        self.assertEqual(len(reopened.history()), 2)
        self.assertEqual(changes(self.org, revised)[0]['fields'], 'name, remit')
        self.assertEqual(self.save(revised, 2).revision, 2)  # no-op edit creates no redundant version

    def test_stale_session_cannot_overwrite_another_edit(self):
        other = Registry(Store(self.store.path))
        stale = other.load()
        changed = edit_entity(self.org, 'personas', 'workshop', self.org.personas[0].model_dump() | {'name': 'New owner'})
        self.save(changed)
        with self.assertRaises(RegistryConflict):
            other.save(stale.organization, expected_revision=stale.revision, editor='Other editor', reason='Stale edit')
        self.assertEqual(self.registry.load().organization, changed)
        self.assertEqual(len(self.registry.history()), 2)

    def test_invalid_edit_removal_and_duplicate_are_rejected_without_write(self):
        for collection, key in [('departments', 'workshop'), ('responsibilities', 'maintenance'), ('assets', 'bus')]:
            with self.subTest(collection=collection), self.assertRaises(ValueError):
                edit_entity(self.org, collection, key, None)
        with self.assertRaises(ValueError):
            edit_entity(self.org, 'personas', 'workshop', self.org.personas[0].model_dump(), create=True)
        with self.assertRaises(ValueError):
            edit_entity(self.org, 'personas', 'workshop', self.org.personas[0].model_dump() | {'id': 'renamed'})
        with self.assertRaises(ValueError):
            edit_entity(self.org, 'invalid', 'workshop', None)
        self.assertEqual(len(self.registry.history()), 1)

    def test_owner_gap_is_inspectable_after_removing_persona(self):
        changed = edit_entity(self.org, 'personas', 'cleaning', None)
        self.save(changed)
        self.assertEqual(coverage(changed)[0]['kind'], 'Missing owner')
        scenario = Scenario(id='new', name='New', description='Installation', impact_tags=['hardware'])
        self.assertEqual(analyze(changed, scenario).uncovered_responsibilities, ['cleaning'])

    def test_new_responsibility_and_assignment_changes_analysis_not_history(self):
        scenario = Scenario.model_validate_json((ROOT / 'data/scenarios/workshop_shift.json').read_text())
        original = analyze(self.org, scenario)
        self.store.save(original)
        new = dict(id='roster', name='Workshop staffing', tags=['maintenance_roster'], asset_ids=[], process_ids=[],
                   category='operations', question='Who owns roster feasibility?', consequence='Shift changes could leave maintenance capacity uncovered.')
        updated = edit_entity(self.org, 'responsibilities', 'roster', new, create=True)
        workshop = self.org.personas[0].model_dump()
        workshop['responsibility_ids'].append('roster')
        updated = edit_entity(updated, 'personas', 'workshop', workshop)
        self.save(updated)
        revised = analyze(self.registry.load().organization, scenario)
        self.assertEqual(revised.unmatched_tags, [])
        self.assertEqual({s.persona_id for s in revised.selections}, {'workshop', 'planning'})
        self.assertEqual(self.store.load(original.id).organization, self.org)
        self.assertEqual(self.store.load(original.id).unmatched_tags, ['maintenance_roster'])
        self.assertNotEqual(original.id, revised.id)
        self.assertTrue(all(f.evidence_status == 'hypothesis' for f in revised.findings))

    def test_audit_fields_and_organization_identity_enforced(self):
        for editor, reason in [('', 'Change'), ('Test', ' ')]:
            with self.assertRaises(ValueError):
                self.registry.save(self.org, expected_revision=1, editor=editor, reason=reason)
        with self.assertRaises(ValueError):
            self.save(Organization.model_validate(self.org.model_dump() | {'id': 'other-org'}))
        self.assertEqual(len(self.registry.history()), 1)

    def test_entity_named_new_is_valid_and_shared_ownership_is_not_claimed_as_conflict(self):
        persona = self.org.personas[0].model_dump() | {'id': 'new', 'name': 'Second owner'}
        updated = edit_entity(self.org, 'personas', 'new', persona, create=True)
        self.assertEqual(coverage(updated)[0]['kind'], 'Shared ownership')
        self.assertIn('intentional', coverage(updated)[0]['question'])

    def test_registry_cli_does_not_fall_back_to_fixture(self):
        from transdev.cli import main
        changed = edit_entity(self.org, 'personas', 'control', None)
        self.save(changed)
        out = f'{self.temp.name}/reports'
        status = main(['--db', self.store.path, 'analyze', str(ROOT / 'data/scenarios/control_room_alerts.json'), '--registry', '--out', out])
        self.assertEqual(status, 0)
        result = json.loads(next(Path(out).glob('*.json')).read_text())['analysis']
        self.assertEqual(result['uncovered_responsibilities'], ['dispatch'])
        self.assertEqual({s['persona_id'] for s in result['selections']}, {'driver'})
