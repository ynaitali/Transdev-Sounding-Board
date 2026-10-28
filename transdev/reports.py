from .models import AnalysisRun, ReviewDecision

def markdown(run: AnalysisRun, reviews: list[ReviewDecision] | None = None) -> str:
    lines = [f"# {run.scenario.name}", "", run.scenario.description, "", f"Run: {run.id}",
             f"Engine: {run.engine_version} ({run.provider})", ""]
    lines += [f"> {warning}" for warning in run.warnings]
    lines += ["", "## User assumptions", ""] + [f"- {a}" for a in run.scenario.assumptions]
    lines += ["", "## Stakeholder selection", ""]
    for selection in run.selections:
        lines += [f"- {selection.persona_id}: {'; '.join(selection.reasons)}"]
    lines += ["", "## Potential consequences", ""]
    for f in run.findings:
        lines += [f"### {f.id} — {f.category} — HYPOTHESIS", "", f.consequence,
                  f"Reason: {f.explanation}", f"Stakeholders: {', '.join(f.stakeholder_ids) or 'OWNER MISSING'}",
                  f"Assets/processes: {', '.join(f.asset_ids + f.process_ids) or 'unspecified'}",
                  "Evidence: none; review pending (acceptance does not verify a claim).", ""]
        lines += [f"- Question: {q}" for q in f.open_questions]
        lines += [f"- Validation: {f.validation_action}", ""]
    lines += ["## Dependencies", ""]
    lines += [f"- {d.from_responsibility} → {d.to_responsibility}: {d.explanation}" for d in run.dependencies]
    lines += ["", "## Coverage gaps", "", f"Unmatched tags: {', '.join(run.unmatched_tags) or 'none'}",
              f"Responsibilities without owners: {', '.join(run.uncovered_responsibilities) or 'none'}",
              "", "## Human review history", ""]
    lines += [f"- {r.finding_id}: {r.decision} by {r.reviewer}: {r.comment}" for r in reviews or []]
    return "\n".join(lines) + "\n"
