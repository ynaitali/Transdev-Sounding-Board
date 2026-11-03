from .models import AnalysisRun, ReviewDecision
from .evidence import EvidenceBundle
from .engagement import guidance


def record(run: AnalysisRun, reviews: list[ReviewDecision], evidence: EvidenceBundle) -> dict:
    """Complete export; engagement guidance is derived and versioned separately from the snapshot."""
    return dict(analysis=run.model_dump(), reviews=[r.model_dump() for r in reviews],
                evidence=evidence.model_dump(), engagement=guidance(run).model_dump())


def markdown(run: AnalysisRun, reviews: list[ReviewDecision] | None = None, evidence: EvidenceBundle | None = None) -> str:
    lines = [f"# {run.scenario.name}", "", run.scenario.description, "", f"Run: {run.id}",
             f"Engine: {run.engine_version} ({run.provider})", ""]
    lines += [f"> {warning}" for warning in run.warnings]
    lines += ["", "## User assumptions", ""] + [f"- {a}" for a in run.scenario.assumptions]
    if run.scope_review:
        review = run.scope_review
        lines += ["", "## Scope reviewed before analysis", "", f"Reviewer: {review.reviewer}",
                  f"Review note: {review.comment}", f"Draft: {review.draft.id}",
                  f"Reviewed topics: {', '.join(run.scenario.impact_tags)}", ""]
        lines += [f"- Proposed {item.kind} {item.value} ({item.basis}): {item.rationale}" for item in review.draft.proposal.items]
    lines += ["", "## Stakeholder selection", ""]
    for selection in run.selections:
        lines += [f"- {selection.persona_id}: {'; '.join(selection.reasons)}"]
    engagement = guidance(run)
    lines += ["", "## Who to involve and how", "", f"Guidance: {engagement.version}. {engagement.note}", ""]
    for advice in engagement.advice:
        lines += [f"- {advice.persona_name}: {advice.label}"] + [f"  - {reason}" for reason in advice.reasons]
    lines += [f"- {gap}" for gap in engagement.owner_gaps]
    lines += ["", "## Potential consequences", ""]
    for f in run.findings:
        lines += [f"### {f.id} — {f.category} — HYPOTHESIS", "", f.consequence,
                  f"Reason: {f.explanation}", f"Stakeholders: {', '.join(f.stakeholder_ids) or 'OWNER MISSING'}",
                  f"Assets/processes: {', '.join(f.asset_ids + f.process_ids) or 'unspecified'}",
                  f"Origin: {f.origin}",
                  "Generation-time evidence: none; review status pending at generation. Later source judgments and finding decisions are separate; acceptance does not verify a claim.", ""]
        if f.knowledge_gap:
            lines += [f"Knowledge gap: {f.knowledge_gap}"]
        if f.context_refs:
            lines += [f"Context references (not evidence): {', '.join(f.context_refs)}"]
        lines += [f"- Question: {q}" for q in f.open_questions]
        lines += [f"- Validation: {f.validation_action}", ""]
    lines += ["## Dependencies", ""]
    lines += [f"- {d.from_responsibility} → {d.to_responsibility}: {d.explanation}" for d in run.dependencies]
    lines += ["", "## Coverage gaps", "", f"Unmatched tags: {', '.join(run.unmatched_tags) or 'none'}",
              f"Responsibilities without owners: {', '.join(run.uncovered_responsibilities) or 'none'}",
              "", "## Human review history", ""]
    lines += [f"- {r.finding_id}: {r.decision} by {r.reviewer}: {r.comment}" for r in reviews or []]
    generations = ([run.scope_review.draft.generation] if run.scope_review and run.scope_review.draft.generation else []) + run.generations
    if generations:
        lines += ["", "## Generation provenance", ""]
        for generation in generations:
            lines += [f"- {generation.purpose}: {generation.provider}/{generation.model} ({generation.model_revision}); prompt {generation.prompt_version}; {generation.elapsed_seconds:.2f}s; tokens {generation.input_tokens}/{generation.output_tokens}"]
        lines += ["", "Complete prompts, raw responses and settings are retained in the JSON record. Inference cost is not estimated."]
    if evidence and evidence.reviews:
        lines += ["", "## Human source judgments", "", "These are reviewer judgments, not automatic claim verification. Findings remain hypotheses."]
        for review in evidence.current_reviews():
            document = next(d for d in evidence.documents if d.id == review.version_id)
            lines += ["", f"### {review.finding_id}: {review.relation}", ""]
            # Indented literal blocks keep imported instructions/markup as document data.
            details = f"Claim: {review.claim}\nReviewer: {review.reviewer}\nReason: {review.rationale}\nSource: {document.title}\nProvenance: {document.provenance}\nDocument date: {document.document_date or 'unknown'}\nReference: {document.reference}\nVersion: {document.revision} · lines {review.line_start}–{review.line_end}\nSHA-256: {document.content_sha256}\nQuotation:\n{review.quotation}"
            lines += ['    ' + line for line in details.splitlines()]
        lines += ["", "Complete source versions and judgment history are retained in the JSON export."]
    return "\n".join(lines) + "\n"
