# Public development benchmark

This case uses public documents to exercise the existing analysis, evidence library and assessment
packets. It is not independently reviewed validation, an original customer brief or a held-out case.
The sources and retrospective findings were inspected during development. No quality ratings are set.

The [source catalog](sources.json) records five distinct roles and limitations. The two full PDFs
are retained only under ignored `local/public-sources/`. PIANOo, Vervoerregio Amsterdam and NDOV are
represented by short, attributed **developer paraphrases**, not original quotations. The source
version hashes for those entries identify the paraphrases, not the websites. The full CROW guide
and NDOV operational datasets have not been downloaded. Do not mistake catalog availability for
internal organizational ownership or independently reviewed project outcomes.

The case input is [scenario.json](../../data/evaluation_cases/zhn/scenario.json). Scope tags are
manually selected development inputs; the existing illustrative organization is reused unchanged.
No Qbuzz or Transdev organizational structure is inferred. The separate [rubric](zhn_rubric.json)
is a provisional, AI-assisted evaluation checklist with source locations and applicability caveats.
It is loaded only after the rule analysis, and never supplied to a model or engine.

## Reproduce locally

Manually download the catalog's ZHN and NIPV PDF URLs into:

- `local/public-sources/zhn-evaluation.pdf`
- `local/public-sources/nipv-incidentmanagement.pdf`

The preparation utility requires the local `pdftotext` executable. It extracts a stable byte copy
with fixed arguments, without a shell or network calls. Original PDF SHA-256 values, extracted-text
hashes and source version IDs are retained. Added PDF-page markers identify page boundaries;
line offsets refer to the saved extraction, not the printed PDF. Extraction may distort tables or
hyphenation; inspect the original page before relying on a quotation. This is an explicit developer
preparation utility, not PDF upload support in the product.

```bash
.venv/bin/python -m transdev.public_benchmark \
  --source-dir local/public-sources \
  --out local/public-benchmarks/zhn-development-02
```

Use a fresh output directory for every preparation. It contains:

- `analysis.json` / `analysis.md`: offline rule output and unchanged illustrative registry.
- `comparison.json`: one rule output, not a comparison of different models.
- `analyses.sqlite3`: isolated run, five evidence entries and an unscored assessment packet.
- `evidence-review.json`: frozen corpus/search snapshot and blank manual worksheet.
- `assessment-review.json`: concealed-label checklist review export, with no assessments.
- `preparation.json`: source provenance, hashes, explicit scope gaps and retrieval result counts.

The normal `local/analyses.sqlite3` database is not opened or modified. To inspect the isolated case
in the existing workbench, set `TRANSDEV_DB` to this benchmark's database when starting Streamlit
on localhost port **8517**. Do not replace or overwrite the normal database. Use the same five
sources' role/limitation notes when reviewing search hits; cross-project matches are not automatically
applicable evidence. Search remains literal, uses OR between terms, and is capped at 12 results per
probe. Counts say nothing about relevance or recall. No evidence judgments are auto-created.

## Observed development result

The first actual run selected five illustrative roles and explicitly left `charging_infrastructure`,
`grid_connection`, `permits` and `workforce` unmatched. These are literal registry coverage diagnostics,
not measured issue-recall scores. The output also included the existing maintenance-to-cleaning handoff
and its generic consumables question. Whether that question is relevant here requires assessment;
its presence is not a source-supported conclusion about this project.

The source catalog preserves two source-date limitations: an inconsistent concession-start year
within the ZHN report, and a Vervoerregio displayed date different from its URL. Neither was silently
corrected. The three summaries are in English while the PDFs are Dutch; this affects literal retrieval.

Next: a person reviews source relevance, claim-specific support, conflicts, omitted responsibilities
and validation actions using the two existing packet formats. Keep the frozen originals unchanged,
leave unfinished judgments null and record reviewer involvement. For independent validation, obtain
an actual independent reviewer and reserve another case before further development or generation.

## Focused developer correction: dependency-only findings

The initial `rules-0.1.0` output copied the cleaning responsibility's consumables question into the
public depot case solely because of an installation/service-access handoff. Developer inspection
identified that the handoff alone did not establish consumable-refill scope. With `rules-0.2.0`, the
same selected consultation asks what coordination the configured handoff requires. The fragrance
case still directly matches consumables and retains its full replenishment question. Safety
hypotheses remain visible, including those reached only through handoffs.

The original public packet is preserved; a new packet was prepared for the revised engine. The
four unmatched tags remain. This correction does not establish whether the cleaning handoff is
operationally relevant, supply the missing responsibilities or constitute independent evaluation.

## Provisional candidate registry comparison

Four explicit proposals are recorded in
[`candidate_responsibilities.json`](../../data/evaluation_cases/zhn/candidate_responsibilities.json).
They cover charger readiness, grid capacity, depot permitting coordination and workforce readiness.
They are **developer assumptions**, inspired by the public references and not independently reviewed.
The reference locations suggest what to inspect; they do not establish the proposed scope or owners.
No Transdev departments, staff counts, actual grid capacity or legal permit requirements are supplied.

```bash
.venv/bin/python -m transdev.public_benchmark \
  --source-dir local/public-sources \
  --candidate-proposal data/evaluation_cases/zhn/candidate_responsibilities.json \
  --out local/public-benchmarks/candidate-responsibilities-02
```

The explicit flag creates a candidate **copy**, appending provisional responsibilities and
`user_assumption` source metadata. Existing responsibilities, stakeholders, departments, assets,
processes and handoffs are retained. No owners are assigned, no live registry is changed, and no
approval or evidence judgment is recorded. Unknown source IDs, replacements, duplicate proposal IDs,
owner fields and claims of approved status are rejected. The baseline scenario's registry assumption
now explicitly distinguishes baseline and candidate use; operational description and tags are unchanged.

Both registries run through the same rule engine with the same scenario. Source documents and the
assessment rubric stay outside both engine calls. Proposal questions are intentionally generation
inputs; this development comparison tests a richer, tailored registry and cannot measure held-out
accuracy or isolate model reasoning. The names disclose their provisional nature, so concealed method
labels in the assessment desk do not guarantee reviewers cannot infer the variant.

Additional outputs:

- `candidate-proposal.json` and `candidate-organization.json`: frozen proposals and candidate copy.
- `candidate-analysis.json` / `.md`: resulting hypotheses and explicit missing-owner diagnostics.
- `candidate-evidence-review.json`: frozen evidence worksheet for the candidate run, with no judgments.
- `registry-comparison.md`: readable proposal questions, references and the two kinds of registry gap.
- `preparation.json`: candidate changes, owner questions and reference links pinned to source versions
  and content hashes, including whether the source is a PDF extraction or a developer paraphrase.

The existing assessment packet contains both outputs, unscored. Baseline and candidate analyses are
saved separately in the isolated database; previous packets are not overwritten. In the actual first
comparison, baseline findings match the preserved rules-0.2.0 public-case output. All four supplied
scope tags match the candidate responsibilities, as expected by construction, and all four proposed
responsibilities remain ownerless. Existing findings, including safety hypotheses, stay unchanged.
Neither tag matching nor additional finding counts establishes useful coverage. Review the four
questions and their applicability before considering adoption into an actual registry.
