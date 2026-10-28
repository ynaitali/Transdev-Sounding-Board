"""Versioned organizational knowledge with optimistic concurrency control."""
from typing import Literal
from pydantic import Field
from .models import Model, Organization, Text
from .store import Store

Collection = Literal['personas', 'responsibilities', 'dependencies', 'departments', 'assets', 'processes', 'sources']
COLLECTIONS = ('personas', 'responsibilities', 'dependencies', 'departments', 'assets', 'processes', 'sources')

class Revision(Model):
    revision: int = Field(ge=1)
    created_at: Text
    editor: Text
    reason: Text
    organization: Organization

class RegistryConflict(ValueError):
    """The editor's base revision is no longer current."""

class Registry:
    def __init__(self, store: Store):
        self.store = store
        with store.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS organization_revisions (
                revision INTEGER PRIMARY KEY, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                editor TEXT NOT NULL, reason TEXT NOT NULL, payload TEXT NOT NULL)''')

    @staticmethod
    def _revision(row) -> Revision:
        return Revision(revision=row[0], created_at=row[1], editor=row[2], reason=row[3],
                        organization=Organization.model_validate_json(row[4]))

    def initialize(self, organization: Organization, editor: str = 'Local setup') -> Revision:
        # Seed once, atomically; a second process must never reset edited knowledge.
        organization = Organization.model_validate(organization.model_dump())
        if not editor.strip():
            raise ValueError('Editor is required')
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('''INSERT INTO organization_revisions(revision, editor, reason, payload)
                SELECT 1, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM organization_revisions)''',
                (editor, 'Initialize illustrative registry', organization.model_dump_json()))
            row = db.execute('SELECT * FROM organization_revisions ORDER BY revision DESC LIMIT 1').fetchone()
        return self._revision(row)

    def load(self, revision: int | None = None) -> Revision:
        with self.store.connect() as db:
            if revision is None:
                row = db.execute('SELECT * FROM organization_revisions ORDER BY revision DESC LIMIT 1').fetchone()
            else:
                row = db.execute('SELECT * FROM organization_revisions WHERE revision=?', (revision,)).fetchone()
        if row is None:
            raise ValueError('Registry revision not found; initialize the registry first')
        return self._revision(row)

    def history(self) -> list[dict]:
        with self.store.connect() as db:
            rows = db.execute('SELECT revision, created_at, editor, reason FROM organization_revisions ORDER BY revision DESC').fetchall()
        return [dict(zip(('revision', 'created_at', 'editor', 'reason'), row)) for row in rows]

    def save(self, organization: Organization, *, expected_revision: int, editor: str, reason: str) -> Revision:
        organization = Organization.model_validate(organization.model_dump())
        if not editor.strip() or not reason.strip():
            raise ValueError('Your name and a reason for the change are required')
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM organization_revisions ORDER BY revision DESC LIMIT 1').fetchone()
            if row is None or row[0] != expected_revision:
                raise RegistryConflict('Knowledge changed in another session. Refresh knowledge, inspect the change, then reapply your edit.')
            current = self._revision(row)
            if current.organization.id != organization.id:
                raise ValueError('Organization identity cannot change within a registry')
            if current.organization == organization:
                return current
            db.execute('INSERT INTO organization_revisions(revision, editor, reason, payload) VALUES (?,?,?,?)',
                       (expected_revision + 1, editor.strip(), reason.strip(), organization.model_dump_json()))
            result = db.execute('SELECT * FROM organization_revisions WHERE revision=?', (expected_revision + 1,)).fetchone()
        return self._revision(result)


def edit_entity(organization: Organization, collection: Collection, entity_id: str,
                payload: dict | None, *, create: bool = False) -> Organization:
    """Validate the entire graph before committing an edit or removal."""
    if collection not in COLLECTIONS:
        raise ValueError('Unknown registry collection')
    raw = organization.model_dump()
    exists = any(entity['id'] == entity_id for entity in raw[collection])
    if create and exists:
        raise ValueError('That identifier already exists; choose another identifier')
    if not create and not exists:
        raise ValueError('Entity does not exist')
    if payload is not None and payload.get('id') != entity_id:
        raise ValueError('Identifiers cannot change; create a new entity instead')
    if payload is None:
        raw[collection] = [entity for entity in raw[collection] if entity['id'] != entity_id]
    elif create:
        raw[collection].append(payload)
    else:
        raw[collection] = [payload if entity['id'] == entity_id else entity for entity in raw[collection]]
    return Organization.model_validate(raw)


def coverage(organization: Organization) -> list[dict]:
    """Registry diagnostics are questions for administrators, never accuracy scores."""
    issues = []
    for responsibility in organization.responsibilities:
        owners = [p.name for p in organization.personas if responsibility.id in p.responsibility_ids]
        if not owners:
            issues.append(dict(kind='Missing owner', responsibility=responsibility.name,
                               question='Who should be consulted for this responsibility?'))
        elif len(owners) > 1:
            issues.append(dict(kind='Shared ownership', responsibility=responsibility.name,
                               question=f"Clarify handoff between {', '.join(owners)}; shared ownership may be intentional."))
    return issues


def changes(before: Organization, after: Organization) -> list[dict]:
    result = []
    for collection in COLLECTIONS:
        old = {item.id: item.model_dump() for item in getattr(before, collection)}
        new = {item.id: item.model_dump() for item in getattr(after, collection)}
        for key in sorted(old.keys() | new.keys()):
            if old.get(key) == new.get(key):
                continue
            fields = sorted(k for k in (old.get(key, {}).keys() | new.get(key, {}).keys())
                            if old.get(key, {}).get(k) != new.get(key, {}).get(k))
            result.append(dict(collection=collection, id=key,
                               change='added' if key not in old else 'removed' if key not in new else 'edited',
                               fields=', '.join(fields)))
    return result
