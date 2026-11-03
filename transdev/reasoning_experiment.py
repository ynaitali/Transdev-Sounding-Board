"""Explicit local development comparison. No grading, model selection or fallback."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

from .compact_reasoning import analyze_compact_reviewed_scope, compact_requests
from .models import ScopeReview
from .providers import ModelProvider, OllamaProvider
from .reasoning import analyze_reviewed_scope
from .reports import markdown
from .store import Store


def compare(reviews: list[ScopeReview], provider: ModelProvider, out: Path, progress=None) -> dict:
    if not reviews:
        raise ValueError('Supply at least one explicitly configured development review')
    # Validate all inputs/packet budgets before inference or creating an output directory.
    reviews = [ScopeReview.model_validate(r.model_dump()) for r in reviews]
    plans = [compact_requests(analyze_reviewed_scope(r)) for r in reviews]
    frozen = dict(created_at=datetime.now(timezone.utc).isoformat(),
                  caveat='Development comparison only. Reviewer names are self-declared; no independent review or quality grades implied.',
                  order='baseline then compact per case; sequential, no automatic retries',
                  provider_configuration=dict(adapter=type(provider).__name__, **{
                      key: getattr(provider, key) for key in
                      ['model', 'endpoint', 'timeout', 'context_tokens', 'max_output_tokens'] if hasattr(provider, key)}),
                  cases=[dict(review=r.model_dump(), compact_requests=[p.payload() for p in plan])
                         for r, plan in zip(reviews, plans)],
                  implementation_sha256={name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                                         for name in ['reasoning.py', 'compact_reasoning.py', 'providers.py', 'reasoning_experiment.py']})
    encoded = json.dumps(frozen, indent=2, ensure_ascii=False) + '\n'
    out.mkdir(parents=True, exist_ok=False)
    (out / 'frozen-inputs.json').write_text(encoded)
    digest = hashlib.sha256(encoded.encode()).hexdigest()
    (out / 'frozen-inputs.sha256').write_text(digest + '\n')
    results = []
    for index, review in enumerate(reviews, 1):
        for mode, runner in [('baseline', analyze_reviewed_scope), ('compact', analyze_compact_reviewed_scope)]:
            folder = out / f'{index:02}-{mode}'
            folder.mkdir()
            store = Store(str(folder / 'audit.sqlite3'))
            store.save_scope(review.draft)
            store.record_scope_review(review)
            baseline = analyze_reviewed_scope(review)
            store.save(baseline)
            if progress:
                progress(f'{index}/{len(reviews)} {review.scenario.id}: {mode} started')
            started = time.monotonic()
            row = dict(case_index=index, case_id=review.scenario.id, mode=mode,
                       status='pending', input_digest=digest, quality_grade=None)
            try:
                run = runner(review, provider, audit=store.record_generation)
                store.save(run)
                (folder / 'analysis.json').write_text(run.model_dump_json(indent=2) + '\n')
                (folder / 'analysis.md').write_text(markdown(run))
                row.update(status='completed', run_id=run.id,
                           generated_findings=sum(f.origin == 'model' for f in run.findings))
            except ValueError as exc:
                # Completed invalid generations are already audited; timeout/errors stay separate.
                row.update(status='rejected_or_failed', error=str(exc))
            row['elapsed_seconds'] = round(time.monotonic() - started, 3)
            with store.connect() as db:
                exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='generations'").fetchone()
                records = ([json.loads(r[0]) for r in db.execute('SELECT payload FROM generations ORDER BY sequence')]
                           if exists else [])
            row['completed_generation_records'] = len(records)
            row['input_tokens'] = [r.get('input_tokens') for r in records]
            row['output_tokens'] = [r.get('output_tokens') for r in records]
            (folder / 'outcome.json').write_text(json.dumps(row, indent=2) + '\n')
            results.append(row)
            (out / 'summary.json').write_text(json.dumps(dict(input_digest=digest, results=results), indent=2) + '\n')
            if progress:
                progress(f'{mode}: {row["status"]}, {row["elapsed_seconds"]}s')
    return dict(input_digest=digest, results=results)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, action='append', required=True,
                        help='Frozen ScopeReview JSON; repeat for additional development cases')
    parser.add_argument('--out', type=Path, required=True, help='New ignored local output directory')
    parser.add_argument('--model', required=True, help='Explicit locally installed Ollama model')
    parser.add_argument('--timeout', type=float, default=90)
    parser.add_argument('--context-tokens', type=int, default=4096)
    parser.add_argument('--max-output-tokens', type=int, default=1400)
    args = parser.parse_args(argv)
    reviews = [ScopeReview.model_validate_json(p.read_text()) for p in args.review]
    provider = OllamaProvider(args.model, timeout=args.timeout, context_tokens=args.context_tokens,
                              max_output_tokens=args.max_output_tokens)
    compare(reviews, provider, args.out, progress=lambda message: print(message, flush=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
