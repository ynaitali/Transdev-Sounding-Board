"""Curated source-context demonstration. Explicit design inputs, no model or prediction."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, model_validator

from .engine import analyze
from .models import Model, Text, Organization, Scenario, AnalysisRun
from .reasoning import fingerprint
from .store import Store

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'source-perspectives-0.1'
State = Literal['yes', 'no', 'unknown']
Trigger = Literal['manual', 'automatic', 'unknown']


class PublicExcerpt(Model):
    id: Text
    title: Text
    publisher: Text
    url: Text
    document_date: str | None
    locator: Text
    excerpt: Text
    excerpt_sha256: Text
    scope: Text

    @model_validator(mode='after')
    def check(self):
        parsed = urlsplit(self.url)
        if parsed.scheme != 'https' or not parsed.netloc or parsed.username or parsed.password:
            raise ValueError('Public source reference must be a plain HTTPS URL')
        if self.document_date:
            date.fromisoformat(self.document_date)
        if hashlib.sha256(self.excerpt.encode()).hexdigest() != self.excerpt_sha256:
            raise ValueError('Source excerpt hash mismatch')
        return self


class Need(Model):
    id: Text
    perspective: Text
    source_id: Text
    context: Text
    need: Text
    interpretation: Text


class Design(Model):
    id: Text
    name: Text
    audio: State
    visual: State
    trigger: Trigger


class Outcome(Model):
    summary: Text
    possible_benefit: Text
    concern: Text
    unknowns: list[Text] = Field(min_length=1)
    next_check: Text


class NeedRule(Model):
    id: Text
    need_id: Text
    feature: Literal['audio', 'visual', 'trigger']
    outcomes: dict[str, Outcome]

    @model_validator(mode='after')
    def complete(self):
        expected = {'manual', 'automatic', 'unknown'} if self.feature == 'trigger' else {'yes', 'no', 'unknown'}
        if set(self.outcomes) != expected:
            raise ValueError('Rule must cover exactly the supported states, including unknown')
        return self


class Catalog(Model):
    version: Text
    retrieved_on: str
    sources: list[PublicExcerpt] = Field(min_length=1)
    needs: list[Need] = Field(min_length=1)
    rules: list[NeedRule] = Field(min_length=1)
    variants: list[Design] = Field(min_length=2)

    @model_validator(mode='after')
    def references(self):
        date.fromisoformat(self.retrieved_on)
        for rows in [self.sources, self.needs, self.rules, self.variants]:
            if len({r.id for r in rows}) != len(rows):
                raise ValueError('Duplicate catalog identifiers')
        if {n.source_id for n in self.needs} - {s.id for s in self.sources}:
            raise ValueError('Unknown source for need')
        rule_needs = [r.need_id for r in self.rules]
        if set(rule_needs) != {n.id for n in self.needs} or len(rule_needs) != len(set(rule_needs)):
            raise ValueError('Each need must have exactly one rule')
        return self


class PerspectiveFeedback(Model):
    need: Need
    source: PublicExcerpt
    rule_id: Text
    feature: Text
    selected_state: Text
    outcome: Outcome
    status: Literal['hypothesis'] = 'hypothesis'
    basis: Literal['developer_authored_rule'] = 'developer_authored_rule'


class PassengerReview(Model):
    id: Text
    method_version: Literal['source-perspectives-0.1'] = VERSION
    demo_only: Literal[True] = True
    catalog: Catalog
    design: Design
    perspectives: list[PerspectiveFeedback]
    operational_review: AnalysisRun
    quality_grade: None = None
    independent_validation: Literal['not_established'] = 'not_established'


def load_catalog() -> Catalog:
    return Catalog.model_validate_json((ROOT / 'data/demos/passenger_information/catalog.json').read_text())


def review_design(catalog: Catalog, design: Design, organization: Organization) -> PassengerReview:
    catalog = Catalog.model_validate(catalog.model_dump())
    design = Design.model_validate(design.model_dump())
    needs = {n.id: n for n in catalog.needs}
    sources = {s.id: s for s in catalog.sources}
    rows = []
    for rule in catalog.rules:
        need = needs[rule.need_id]
        state = getattr(design, rule.feature)
        rows.append(PerspectiveFeedback(need=need, source=sources[need.source_id], rule_id=rule.id,
                    feature=rule.feature, selected_state=state, outcome=rule.outcomes[state]))
    scenario = Scenario(id='passenger-demo-' + design.id, name='DEMO ONLY — ' + design.name,
        description=f'Fictional proposal for upcoming-stop information: audio={design.audio}, visual={design.visual}, trigger={design.trigger}.',
        impact_tags=['audio', 'accessibility', 'driver_workload'],
        assumptions=['Illustrative design and perspectives, not Transdev profiles or observed outcomes.',
                     'Audibility, readability, timing, reliability and operating procedures remain untested.',
                     'Public source context is from the UK; local applicability requires review.'])
    operational = analyze(organization, scenario)
    result = PassengerReview(id='pending', catalog=catalog, design=design,
                             perspectives=rows, operational_review=operational)
    result.id = fingerprint(result.model_dump(exclude={'id'}))
    return result


def save_review(store: Store, review: PassengerReview) -> None:
    review = PassengerReview.model_validate(review.model_dump())
    expected = review_design(review.catalog, review.design, review.operational_review.organization)
    if review != expected:
        raise ValueError('Review does not match its frozen design, sources and rules')
    with store.connect() as db:
        db.execute('CREATE TABLE IF NOT EXISTS passenger_demo_reviews (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        db.execute('INSERT OR IGNORE INTO passenger_demo_reviews VALUES (?, ?)', (review.id, review.model_dump_json()))


def saved_reviews(store: Store) -> list[PassengerReview]:
    with store.connect() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='passenger_demo_reviews'").fetchone():
            return []
        return [PassengerReview.model_validate_json(r[0]) for r in
                db.execute('SELECT payload FROM passenger_demo_reviews ORDER BY rowid DESC')]


def report(review: PassengerReview) -> str:
    lines = ['# DEMO ONLY — ' + review.design.name, '',
        'Curated public-source context + developer-authored conditional rules. All implications are hypotheses.',
        'Not Transdev personas, a legal assessment, predicted reactions or independent validation.', '',
        f'Snapshot: {review.id}', f'Method: {review.method_version}; catalog: {review.catalog.version}', '',
        f'Design inputs: audio={review.design.audio}; visual={review.design.visual}; trigger={review.design.trigger}.', '']
    for row in review.perspectives:
        lines += ['## ' + row.need.perspective, row.need.context, '',
            'Curated need/task: ' + row.need.need, 'Interpretation boundary: ' + row.need.interpretation,
            f'Source: {row.source.publisher} — {row.source.url}',
            f'Location: {row.source.locator}; date: {row.source.document_date or "unknown"}',
            'Exact selected excerpt (PDF line breaks normalized):', row.source.excerpt,
            'Excerpt SHA-256: ' + row.source.excerpt_sha256, 'Scope: ' + row.source.scope, '',
            f'Rule: {row.rule_id}; {row.feature}={row.selected_state}. Applicability unverified.',
            'Hypothesis: ' + row.outcome.summary, 'Possible benefit: ' + row.outcome.possible_benefit,
            'Concern: ' + row.outcome.concern, 'Unknown: ' + '; '.join(row.outcome.unknowns),
            'Next check: ' + row.outcome.next_check, '']
    lines += ['## Original operational safety/questions retained',
              'The companion operational review uses the unchanged engine and supplied registry; its generic findings do not establish persona outcomes.', '']
    for finding in review.operational_review.findings:
        lines += [f'{finding.category.upper()} — {finding.consequence}'] + finding.open_questions
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='New isolated local directory')
    args = parser.parse_args(argv)
    catalog = load_catalog()
    organization = Organization.model_validate_json((ROOT / 'data/personas/roles.json').read_text())
    reviews = [review_design(catalog, variant, organization) for variant in catalog.variants]
    args.out.mkdir(parents=True, exist_ok=False)
    store = Store(str(args.out / 'reviews.sqlite3'))
    for review in reviews:
        save_review(store, review)
        (args.out / f'{review.design.id}.json').write_text(review.model_dump_json(indent=2) + '\n')
        (args.out / f'{review.design.id}.md').write_text(report(review))
    print('Prepared two illustrative source-context reviews in', args.out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
