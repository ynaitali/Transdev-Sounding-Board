"""Local source versions, literal passage search and explicit human evidence judgments.

Imported text is stored/rendered as data. This module never invokes a model or fetches a URL.
"""
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import PurePath
import re
from typing import Literal
from uuid import uuid4
from pydantic import Field, field_validator
from .models import Model, Text, Organization
from .store import Store

MAX_SOURCE_BYTES = 256_000
MAX_PASSAGE_CHARS = 1400


def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

class SourceBinding(Model):
    kind: Literal['responsibility', 'asset', 'process']
    target_id: Text

class SourceInput(Model):
    title: Text
    document_date: str | None = None
    provenance: Literal['illustrative', 'user_supplied', 'public_reference']
    reference: Text
    imported_by: Text
    body: Text
    bindings: list[SourceBinding] = Field(default_factory=list)

    @field_validator('document_date')
    @classmethod
    def calendar_date(cls, value):
        if value is not None:
            date.fromisoformat(value)
        return value

    @field_validator('body')
    @classmethod
    def valid_text(cls, value):
        value=value.removeprefix('\ufeff').replace('\r\n','\n').replace('\r','\n')
        if len(value.encode())>MAX_SOURCE_BYTES:
            raise ValueError('Source text exceeds the 256 KB limit')
        if not value.strip() or any(ord(char)<32 and char not in '\n\t' for char in value):
            raise ValueError('Source must contain readable text; binary/control characters are not accepted')
        return value

class SourceVersion(SourceInput):
    id: Text
    source_id: Text
    revision: int = Field(ge=1)
    imported_at: Text
    content_sha256: Text
    identity_hash: Text
    organization: Organization

class Passage(Model):
    id: Text
    version_id: Text
    ordinal: int = Field(ge=1)
    start: int = Field(ge=0)
    end: int = Field(ge=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    text: Text

class PassageMatch(Model):
    document: SourceVersion
    passage: Passage
    match_reason: Text

class EvidenceJudgment(Model):
    run_id: Text
    finding_id: Text
    passage_id: Text
    claim: Text
    quotation: Text
    relation: Literal['supports', 'contradicts', 'context', 'not_relevant']
    reviewer: Text
    rationale: Text

class EvidenceReview(EvidenceJudgment):
    id: Text
    sequence: int = Field(ge=1)
    created_at: Text
    version_id: Text
    quote_start: int = Field(ge=0)
    quote_end: int = Field(ge=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)

class EvidenceBundle(Model):
    documents: list[SourceVersion] = Field(default_factory=list)
    passages: list[Passage] = Field(default_factory=list)
    reviews: list[EvidenceReview] = Field(default_factory=list)

    def current_reviews(self, finding_id: str | None = None) -> list[EvidenceReview]:
        latest={}
        for review in self.reviews:
            if finding_id is None or review.finding_id==finding_id:
                latest[(review.finding_id,review.passage_id,review.reviewer.strip().casefold(),review.claim.strip().casefold())]=review
        return list(latest.values())


def decode_source(filename: str, content: bytes) -> str:
    if PurePath(filename).suffix.casefold() not in {'.txt','.md'}:
        raise ValueError('Import a .txt or .md file; PDF and Word extraction are not available in this slice')
    if len(content)>MAX_SOURCE_BYTES:
        raise ValueError('File exceeds the 256 KB import limit')
    try:
        body=content.decode('utf-8-sig')
    except UnicodeDecodeError as exc:
        raise ValueError('The source must be UTF-8 text. Export it as UTF-8 and try again.') from exc
    return SourceInput.valid_text(body)


def passages_for(document: SourceVersion) -> list[Passage]:
    passages=[]
    for match in re.finditer(r'\S[\s\S]*?(?=\n[ \t]*\n|\Z)',document.body):
        start,finish=match.span()
        while start<finish:
            end=min(start+MAX_PASSAGE_CHARS,finish)
            if end<finish:
                boundary=document.body.rfind(' ',start+MAX_PASSAGE_CHARS//2,end)
                if boundary>start:
                    end=boundary
            text=document.body[start:end]
            if text.strip():
                passages.append(Passage(id=digest(dict(version=document.id,start=start,end=end)),version_id=document.id,
                    ordinal=len(passages)+1,start=start,end=end,
                    line_start=document.body.count('\n',0,start)+1,
                    line_end=document.body.count('\n',0,end-1)+1,text=text))
            start=end
    return passages


def _validate_bindings(source: SourceInput, organization: Organization):
    allowed=dict(responsibility={r.id for r in organization.responsibilities},asset={a.id for a in organization.assets},
                 process={p.id for p in organization.processes})
    seen=set()
    for binding in source.bindings:
        key=(binding.kind,binding.target_id)
        if key in seen or binding.target_id not in allowed[binding.kind]:
            raise ValueError(f'Duplicate or unknown {binding.kind} link: {binding.target_id}')
        seen.add(key)

class EvidenceStore:
    def __init__(self, store: Store):
        self.store=store
        with store.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS evidence_sources (id TEXT PRIMARY KEY, latest_version TEXT)')
            db.execute('''CREATE TABLE IF NOT EXISTS evidence_versions (
                id TEXT PRIMARY KEY,source_id TEXT NOT NULL REFERENCES evidence_sources(id),revision INTEGER NOT NULL,
                organization_id TEXT NOT NULL,identity_hash TEXT NOT NULL,payload TEXT NOT NULL,UNIQUE(source_id,revision))''')
            db.execute('''CREATE TABLE IF NOT EXISTS evidence_passages (
                id TEXT PRIMARY KEY,version_id TEXT NOT NULL REFERENCES evidence_versions(id),ordinal INTEGER NOT NULL,payload TEXT NOT NULL)''')
            db.execute('''CREATE TABLE IF NOT EXISTS evidence_bindings (
                version_id TEXT NOT NULL REFERENCES evidence_versions(id),kind TEXT NOT NULL,target_id TEXT NOT NULL,
                PRIMARY KEY(version_id,kind,target_id))''')
            db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS evidence_search USING fts5(passage_id UNINDEXED,version_id UNINDEXED,title,body,tokenize="unicode61")')
            db.execute('''CREATE TABLE IF NOT EXISTS evidence_reviews (
                sequence INTEGER PRIMARY KEY,id TEXT UNIQUE NOT NULL,run_id TEXT NOT NULL REFERENCES runs(id),
                passage_id TEXT NOT NULL REFERENCES evidence_passages(id),payload TEXT NOT NULL)''')

    def load(self, version_id: str) -> SourceVersion:
        with self.store.connect() as db:
            row=db.execute('SELECT payload FROM evidence_versions WHERE id=?',(version_id,)).fetchone()
        if row is None:
            raise ValueError('Source version not found')
        return SourceVersion.model_validate_json(row[0])

    def latest(self, source_id: str) -> SourceVersion:
        with self.store.connect() as db:
            row=db.execute('SELECT latest_version FROM evidence_sources WHERE id=?',(source_id,)).fetchone()
        if row is None or row[0] is None:
            raise ValueError('Source not found')
        return self.load(row[0])

    def list_sources(self, organization_id: str) -> list[SourceVersion]:
        with self.store.connect() as db:
            rows=db.execute('''SELECT v.payload FROM evidence_versions v JOIN evidence_sources s ON s.latest_version=v.id
                               WHERE v.organization_id=? ORDER BY v.rowid DESC''',(organization_id,)).fetchall()
        return [SourceVersion.model_validate_json(row[0]) for row in rows]

    def history(self, source_id: str) -> list[SourceVersion]:
        with self.store.connect() as db:
            rows=db.execute('SELECT payload FROM evidence_versions WHERE source_id=? ORDER BY revision DESC',(source_id,)).fetchall()
        return [SourceVersion.model_validate_json(row[0]) for row in rows]

    def import_source(self, source: SourceInput, organization: Organization, *, source_id: str | None = None,
                      expected_revision: int | None = None) -> SourceVersion:
        source=SourceInput.model_validate(source.model_dump())
        organization=Organization.model_validate(organization.model_dump())
        _validate_bindings(source,organization)
        identity=digest(dict(source=source.model_dump(exclude={'imported_by'}),organization=organization.model_dump()))
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if source_id is not None:
                row=db.execute('''SELECT v.payload FROM evidence_versions v JOIN evidence_sources s ON s.latest_version=v.id
                                  WHERE s.id=?''',(source_id,)).fetchone()
                if row is None:
                    raise ValueError('Source to update was not found')
                previous=SourceVersion.model_validate_json(row[0])
                if previous.organization.id!=organization.id:
                    raise ValueError('Cannot update a source belonging to another organization')
                if expected_revision!=previous.revision:
                    raise ValueError('A newer source version exists. Reload it and reapply your changes; your text has not been overwritten.')
                if previous.identity_hash==identity:
                    return previous
                revision=previous.revision+1
            else:
                row=db.execute('''SELECT v.payload FROM evidence_versions v JOIN evidence_sources s ON s.latest_version=v.id
                                  WHERE v.organization_id=? AND v.identity_hash=?''',(organization.id,identity)).fetchone()
                if row:
                    return SourceVersion.model_validate_json(row[0])
                source_id=uuid4().hex
                revision=1
                db.execute('INSERT INTO evidence_sources(id) VALUES (?)',(source_id,))
            version_id=digest(dict(source_id=source_id,revision=revision,identity=identity))
            document=SourceVersion(**source.model_dump(),id=version_id,source_id=source_id,revision=revision,
                imported_at=datetime.now(timezone.utc).isoformat(),content_sha256=hashlib.sha256(source.body.encode()).hexdigest(),
                identity_hash=identity,organization=organization)
            passages=passages_for(document)
            if not passages:
                raise ValueError('No readable passages were found')
            db.execute('INSERT INTO evidence_versions VALUES (?,?,?,?,?,?)',
                       (document.id,source_id,revision,organization.id,identity,document.model_dump_json()))
            for passage in passages:
                db.execute('INSERT INTO evidence_passages VALUES (?,?,?,?)',(passage.id,document.id,passage.ordinal,passage.model_dump_json()))
                db.execute('INSERT INTO evidence_search(passage_id,version_id,title,body) VALUES (?,?,?,?)',
                           (passage.id,document.id,document.title,passage.text))
            for binding in source.bindings:
                db.execute('INSERT INTO evidence_bindings VALUES (?,?,?)',(document.id,binding.kind,binding.target_id))
            db.execute('UPDATE evidence_sources SET latest_version=? WHERE id=?',(document.id,source_id))
        return document

    def passages(self, version_id: str) -> list[Passage]:
        self.load(version_id)
        with self.store.connect() as db:
            rows=db.execute('SELECT payload FROM evidence_passages WHERE version_id=? ORDER BY ordinal',(version_id,)).fetchall()
        return [Passage.model_validate_json(row[0]) for row in rows]

    def passage(self, passage_id: str) -> Passage:
        with self.store.connect() as db:
            row=db.execute('SELECT payload FROM evidence_passages WHERE id=?',(passage_id,)).fetchone()
        if row is None:
            raise ValueError('Passage not found')
        return Passage.model_validate_json(row[0])

    def search(self, organization_id: str, query: str = '', *, bindings: list[SourceBinding] | None = None,
               limit: int = 12) -> list[PassageMatch]:
        if not 1<=limit<=40:
            raise ValueError('Choose between 1 and 40 search results')
        tokens=list(dict.fromkeys(re.findall(r'\w+',query,flags=re.UNICODE)))[:24]
        if query.strip() and not tokens:
            return []
        params=[organization_id]
        where=['v.organization_id=?']
        joins=''
        order='v.rowid DESC,p.ordinal'
        reason='Current source; inspect the passage before judging its relevance.'
        if tokens:
            joins=' JOIN evidence_search ON evidence_search.passage_id=p.id'
            where.append('evidence_search MATCH ?')
            params.append(' OR '.join('"'+token.replace('"','""')+'"' for token in tokens))
            order='bm25(evidence_search),v.rowid DESC,p.ordinal'
            reason='Literal text match; this is not a claim of supporting evidence.'
        if bindings:
            clauses=[]
            for binding in bindings:
                clauses.append('(b.kind=? AND b.target_id=?)');params += [binding.kind,binding.target_id]
            where.append('EXISTS(SELECT 1 FROM evidence_bindings b WHERE b.version_id=v.id AND ('+' OR '.join(clauses)+'))')
            reason+=' Source linked to the selected organizational scope.'
        sql='''SELECT v.payload,p.payload FROM evidence_passages p JOIN evidence_versions v ON v.id=p.version_id
               JOIN evidence_sources s ON s.latest_version=v.id'''+joins+' WHERE '+' AND '.join(where)+' ORDER BY '+order+' LIMIT ?'
        with self.store.connect() as db:
            rows=db.execute(sql,params+[limit]).fetchall()
        return [PassageMatch(document=SourceVersion.model_validate_json(row[0]),passage=Passage.model_validate_json(row[1]),match_reason=reason) for row in rows]

    def judge(self, judgment: EvidenceJudgment) -> EvidenceReview:
        judgment=EvidenceJudgment.model_validate(judgment.model_dump())
        run=self.store.load(judgment.run_id)
        if judgment.finding_id not in {f.id for f in run.findings}:
            raise ValueError('Finding does not belong to this analysis')
        passage=self.passage(judgment.passage_id);document=self.load(passage.version_id)
        if document.organization.id!=run.organization.id:
            raise ValueError('This source belongs to another organization')
        start=passage.text.find(judgment.quotation)
        if start<0:
            raise ValueError('Copy the quotation exactly from the saved passage; paraphrases cannot be stored as source quotations')
        quote_start=passage.start+start;quote_end=quote_start+len(judgment.quotation)
        with self.store.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            sequence=db.execute('SELECT COALESCE(MAX(sequence),0)+1 FROM evidence_reviews').fetchone()[0]
            review=EvidenceReview(**judgment.model_dump(),id=uuid4().hex,sequence=sequence,
                created_at=datetime.now(timezone.utc).isoformat(),version_id=document.id,quote_start=quote_start,quote_end=quote_end,
                line_start=document.body.count('\n',0,quote_start)+1,line_end=document.body.count('\n',0,quote_end-1)+1)
            db.execute('INSERT INTO evidence_reviews VALUES (?,?,?,?,?)',(sequence,review.id,run.id,passage.id,review.model_dump_json()))
        return review

    def bundle(self, run_id: str) -> EvidenceBundle:
        self.store.load(run_id)
        with self.store.connect() as db:
            rows=db.execute('SELECT payload FROM evidence_reviews WHERE run_id=? ORDER BY sequence',(run_id,)).fetchall()
        reviews=[EvidenceReview.model_validate_json(row[0]) for row in rows]
        passages={r.passage_id:self.passage(r.passage_id) for r in reviews}
        documents={p.version_id:self.load(p.version_id) for p in passages.values()}
        return EvidenceBundle(documents=list(documents.values()),passages=list(passages.values()),reviews=reviews)
