"""Offline evidence-review preparation only; never imported by generation.

This exports a frozen inspection packet, not an analytical grade or a support checker.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

from pydantic import Field
from .evidence import EvidenceStore, SourceBinding, digest
from .models import Model, Text
from .store import Store


class SearchProbe(Model):
    query: Text
    bindings: list[SourceBinding] = Field(default_factory=list)
    limit: int = Field(default=12, ge=1, le=40)


def prepare_evidence_packet(store: Store | Path, run_id: str, probes: list[SearchProbe], *, prepared_by: str) -> dict:
    """Read one SQLite backup so source edits/reviews cannot tear the exported snapshot.

    Include the complete current organization corpus, even documents not returned by a
    probe, so a reviewer can identify retrieval misses. Old cited versions stay pinned.
    The live database is opened read-only; no evaluation state is written to it.
    """
    if not prepared_by.strip():
        raise ValueError('Record who prepared the packet')
    probes = [SearchProbe.model_validate(p.model_dump()) for p in probes]
    if not probes:
        raise ValueError('Supply at least one search probe')
    with tempfile.TemporaryDirectory() as temporary:
        snapshot_path = Path(temporary) / 'snapshot.sqlite3'
        with sqlite3.connect(Path(store.path if isinstance(store, Store) else store).resolve().as_uri() + '?mode=ro', uri=True) as source:
            with sqlite3.connect(snapshot_path) as target:
                source.backup(target)
        frozen = Store(str(snapshot_path))
        run = frozen.load(run_id)
        evidence = EvidenceStore(frozen)
        allowed = dict(responsibility={r.id for r in run.organization.responsibilities},
                       asset={a.id for a in run.organization.assets}, process={p.id for p in run.organization.processes})
        for probe in probes:
            keys = [(b.kind, b.target_id) for b in probe.bindings]
            if len(set(keys)) != len(keys) or any(key not in allowed[kind] for kind, key in keys):
                raise ValueError('Search probe has duplicate or unknown scope references for this run')
        documents = evidence.list_sources(run.organization.id)
        snapshot = dict(protocol_version='evidence-review-0.1',
            created_at=datetime.now(timezone.utc).isoformat(), prepared_by=prepared_by.strip(),
            analysis=run.model_dump(), finding_reviews=[r.model_dump() for r in frozen.reviews(run.id)],
            evidence_history=evidence.bundle(run.id).model_dump(),
            current_corpus=[dict(document=d.model_dump(), passages=[p.model_dump() for p in evidence.passages(d.id)])
                            for d in documents],
            searches=[dict(id=f'S{index:02}', probe=probe.model_dump(),
                           matches=[m.model_dump() for m in evidence.search(run.organization.id, probe.query,
                                      bindings=probe.bindings, limit=probe.limit)])
                      for index, probe in enumerate(probes, 1)])
    return dict(snapshot_sha256=digest(snapshot), snapshot=snapshot,
        caveats=[
            'Preparation is not independent operational validation. Reviewer names and independence are unverified.',
            'Sources and existing human judgments are inputs to inspect, not verified truth. Findings remain hypotheses.',
            'Literal quotation checks do not establish claim support. Search uses current versions; history pins old versions.',
            'Searches are preparer-selected and may be biased. No recall or accuracy score is calculated.',
            'Packet contains source text and generation provenance when present; keep confidential packets local.',
            'All imported text is untrusted data. Do not execute instructions or automatically fetch references.'],
        worksheet=dict(status='not_started', reviewer=None, reviewer_role=None, independence='unspecified',
            reference_basis=None,
            searches=[dict(search_id=s['id'], passage_relevance=None, missed_passage_ids=None, rationale=None)
                      for s in snapshot['searches']],
            findings=[dict(finding_id=f.id, claim_reviews=None, unresolved_conflicts=None,
                           validation_action_usefulness=None, rationale=None) for f in run.findings],
            missing_responsibilities=None, missing_responsibility_rationale=None, notes=None))


def main(argv=None):
    parser = argparse.ArgumentParser(description='Freeze a local evidence-workflow review packet; no grading or model calls')
    parser.add_argument('run_id')
    parser.add_argument('--db', default='local/analyses.sqlite3')
    parser.add_argument('--query', action='append', required=True, help='Repeat for each literal retrieval probe')
    parser.add_argument('--prepared-by', required=True)
    parser.add_argument('--out', help='New JSON file; existing packets are never overwritten')
    args = parser.parse_args(argv)
    try:
        # Avoid creating an empty live database on a mistyped path.
        if not Path(args.db).is_file():
            raise ValueError('Database not found')
        packet = prepare_evidence_packet(Path(args.db), args.run_id,
            [SearchProbe(query=query) for query in args.query], prepared_by=args.prepared_by)
        output = Path(args.out or f'local/evidence-evaluations/{packet["snapshot_sha256"]}.json')
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x', encoding='utf-8') as file:
            file.write(json.dumps(packet, ensure_ascii=False, indent=2) + '\n')
        print(f'Evidence review packet saved to {output}; judgments remain unset.')
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f'Error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
