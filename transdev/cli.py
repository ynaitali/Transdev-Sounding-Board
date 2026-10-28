import argparse
import json
import sys
from pathlib import Path
from pydantic import ValidationError
from .engine import analyze
from .models import Organization, Scenario, ReviewDecision
from .reports import markdown
from .store import Store
from .registry import Registry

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
    args = parser.parse_args(argv)
    try:
        if args.command == "scenario":
            scenario = Scenario(id=args.id, name=args.name, description=args.description,
                                impact_tags=args.tags, assumptions=args.assumption)
            with Path(args.path).open("x") as file:
                file.write(scenario.model_dump_json(indent=2) + "\n")
            return 0
        store = Store(args.db)
        if args.command == "review":
            store.review(args.run_id, ReviewDecision(finding_id=args.finding_id, decision=args.decision,
                         comment=args.comment, reviewer=args.reviewer))
            print("Review saved; evidence status remains unchanged.")
            return 0
        if args.command == "analyze":
            organization = (Registry(store).load().organization if args.registry else
                            Organization.model_validate_json(Path(args.organization).read_text()))
            scenario = Scenario.model_validate_json(Path(args.scenario).read_text())
            run = analyze(organization, scenario)
            store.save(run)
        else:
            run = store.load(args.run_id)
        reviews = store.reviews(run.id)
        output = Path(args.out); output.mkdir(parents=True, exist_ok=True)
        (output / f"{run.id}.json").write_text(json.dumps(
            {"analysis": run.model_dump(), "reviews": [r.model_dump() for r in reviews]}, indent=2) + "\n")
        (output / f"{run.id}.md").write_text(markdown(run, reviews))
        print(f"{run.id}: {len(run.selections)} stakeholders, {len(run.findings)} hypotheses; reports in {output}")
        return 0
    except (OSError, ValueError, ValidationError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
