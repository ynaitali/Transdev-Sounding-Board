import argparse
import json
import sys
from pathlib import Path
from pydantic import ValidationError
from .engine import analyze
from .models import Organization, Scenario, ReviewDecision, InnovationIdea
from .reports import markdown
from .store import Store
from .evidence import EvidenceStore
from .registry import Registry
from .providers import OllamaProvider
from .reasoning import propose_scope, review_scope, analyze_reviewed_scope

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline illustrative stakeholder analysis")
    parser.add_argument("--db", default="local/analyses.sqlite3")
    commands = parser.add_subparsers(dest="command", required=True)
    new = commands.add_parser("scenario", help="create a validated scenario JSON")
    new.add_argument("path"); new.add_argument("--id", required=True); new.add_argument("--name", required=True)
    new.add_argument("--description", required=True); new.add_argument("--tags", nargs="+", required=True)
    new.add_argument("--assumption", action="append", default=[])
    analysis = commands.add_parser("analyze")
    analysis.add_argument("scenario")
    knowledge = analysis.add_mutually_exclusive_group()
    knowledge.add_argument("--organization", default="data/personas/roles.json")
    analysis.add_argument("--out", default="local/reports")
    knowledge.add_argument("--registry", action="store_true", help="use current persistent organization instead of JSON")
    review = commands.add_parser("review")
    review.add_argument("run_id"); review.add_argument("finding_id")
    review.add_argument("decision", choices=["accept", "dismiss", "comment"])
    review.add_argument("--comment", default=""); review.add_argument("--reviewer", required=True)
    export = commands.add_parser("export")
    export.add_argument("run_id"); export.add_argument("--out", default="local/reports")
    scope = commands.add_parser("scope", help="propose a scope for human review")
    scope.add_argument("idea", help="JSON with id, name, description and optional assumptions")
    scope.add_argument("--organization", default="data/personas/roles.json")
    scope.add_argument("--provider", choices=["offline", "ollama"], default="offline")
    scope.add_argument("--model", default="qwen3:0.6b")
    scope.add_argument("--out", default="local/scopes")
    scoped = commands.add_parser("analyze-scope", help="review saved scope and create an analysis")
    scoped.add_argument("draft_id")
    scoped.add_argument("--tags", nargs="*")
    scoped.add_argument("--assets", nargs="*")
    scoped.add_argument("--processes", nargs="*")
    scoped.add_argument("--reviewer", required=True)
    scoped.add_argument("--comment", default="")
    scoped.add_argument("--provider", choices=["rules", "ollama"], default="rules")
    scoped.add_argument("--model", default="qwen3:0.6b")
    scoped.add_argument("--out", default="local/reports")
    args = parser.parse_args(argv)
    try:
        if args.command == "scenario":
            scenario = Scenario(id=args.id, name=args.name, description=args.description,
                                impact_tags=args.tags, assumptions=args.assumption)
            with Path(args.path).open("x") as file:
                file.write(scenario.model_dump_json(indent=2) + "\n")
            return 0
        store = Store(args.db)
        if args.command == "scope":
            organization = Organization.model_validate_json(Path(args.organization).read_text())
            idea = InnovationIdea.model_validate_json(Path(args.idea).read_text())
            draft = propose_scope(organization, idea, OllamaProvider(args.model) if args.provider == "ollama" else None,
                                  audit=store.record_generation)
            store.save_scope(draft)
            output = Path(args.out); output.mkdir(parents=True, exist_ok=True)
            (output / f"{draft.id}.json").write_text(draft.model_dump_json(indent=2) + "\n")
            print(f"Scope draft {draft.id} saved; review before analysis. {len(draft.proposal.items)} proposed items.")
            return 0
        if args.command == "review":
            store.review(args.run_id, ReviewDecision(finding_id=args.finding_id, decision=args.decision,
                         comment=args.comment, reviewer=args.reviewer))
            print("Review saved; evidence status remains unchanged.")
            return 0
        if args.command == "analyze-scope":
            draft = store.load_scope(args.draft_id)
            defaults = lambda kind: [item.value for item in draft.proposal.items if item.kind == kind]
            review = review_scope(draft, tags=args.tags if args.tags is not None else defaults("tag") + defaults("gap"),
                assets=args.assets if args.assets is not None else defaults("asset"),
                processes=args.processes if args.processes is not None else defaults("process"),
                reviewer=args.reviewer, comment=args.comment)
            store.record_scope_review(review)
            run = analyze_reviewed_scope(review, OllamaProvider(args.model) if args.provider == "ollama" else None,
                                         audit=store.record_generation)
            store.save(run)
        elif args.command == "analyze":
            organization = (Registry(store).load().organization if args.registry else
                            Organization.model_validate_json(Path(args.organization).read_text()))
            scenario = Scenario.model_validate_json(Path(args.scenario).read_text())
            run = analyze(organization, scenario)
            store.save(run)
        else:
            run = store.load(args.run_id)
        reviews = store.reviews(run.id)
        evidence = EvidenceStore(store).bundle(run.id)
        output = Path(args.out); output.mkdir(parents=True, exist_ok=True)
        (output / f"{run.id}.json").write_text(json.dumps(
            {"analysis": run.model_dump(), "reviews": [r.model_dump() for r in reviews], "evidence": evidence.model_dump()}, indent=2) + "\n")
        (output / f"{run.id}.md").write_text(markdown(run, reviews, evidence))
        print(f"{run.id}: {len(run.selections)} stakeholders, {len(run.findings)} hypotheses; reports in {output}")
        return 0
    except (OSError, ValueError, ValidationError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
