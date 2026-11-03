# Source-context passenger demo

Open **Passenger demo** in the local workbench. This focused, offline demonstration compares two
versions of upcoming-stop information: A audio only with a driver-triggered announcement, and
B audio plus a visual message with automatic triggering. It is not general free-text reasoning,
passenger prediction, a conversation simulation or a claim of validated Transdev personas.

## What is supported, and what remains a hypothesis

Three curated perspectives cover a passenger with sight loss, a passenger with hearing loss and
the driver's operating task. Each record keeps travel/task context, a curated need/option, exact
selected source excerpt, source URL/publisher/date/location, excerpt SHA-256 and a scope caveat.
Selected PDF excerpts normalize line breaks into spaces; no full document extraction is claimed.
The hash pins the selected excerpt, not the full remote document or its semantic support.

The public references are:

- [RNIB Cymru's Wales bus-accessibility report](https://media.rnib.org.uk/documents/RNIB_Cymru_-_All_Aboard_-_Bus_Services_report_2025_1_1_1.pdf),
  PDF page 6, on-board recommendations. Gives context for an audible-information need. The report's
  [publication page](https://www.rnib.org.uk/professionals/research-and-data/reports-and-insight/all-aboard-the-challenges-faced-by-blind-and-partially-sighted-bus-users-in-wales/)
  dates publication to 29 May 2025.
- [Action on Hearing Loss / RNID consultation response](https://rnid.org.uk/wp-content/uploads/2020/05/Bus-Services-Act-Consultation-Response_Action-on-Hearing-Loss.pdf),
  PDF page 1, AIR01. Gives context for visual information. Original publication date remains unknown;
  the upload path's year is not silently used as publication date. Historical figures are not imported
  as current prevalence or Dutch passenger distributions.
- [UK Department for Transport guidance](https://www.gov.uk/government/publications/providing-accessible-information-onboard-local-bus-and-coach-services/providing-accessible-information-onboard-local-bus-and-coach-services),
  route-direction triggering options, last updated 17 October 2024. Documents a driver button press as
  an option. It does not measure workload or establish a causal stress/safety effect. Applying that
  task pattern to this next-stop design is an explicit developer-authored hypothesis.

All are UK material; none establishes Dutch legal duties or how Transdev passengers will respond.
Source relevance and transfer to a Dutch route still require review. These excerpts are curated
source context, not automatically verified evidence. No supporting/contradicting human judgment,
quality grade or independent validation is pre-filled. No artificial demographics or testimonials.

## Rules and observable comparison

`data/demos/passenger_information/catalog.json` separates source excerpts, needs, conditional
rules and starting designs. `transdev/passenger_demo.py` validates IDs, references, hashes, supported
states and complete unknown branches. Design features are explicitly selected, not inferred from
free text. The rules select one authored outcome per need:

| Change from A to B | Expected scope of the difference |
| --- | --- |
| Audio remains included | Sight-loss feedback stays unchanged; audibility/timing still need testing |
| Visual information added | Hearing-loss concern changes from missing channel to testing readability, sightlines and message consistency |
| Trigger becomes automatic | Driver concern changes from a routine action to override, faults and fallback responsibilities |

These are developer-authored applicability rules. They produce conditional benefits, concerns,
unknowns and practical next checks, never verified findings, confidence scores or approvals.
Selecting **unknown** must produce uncertainty; it cannot silently choose the beneficial branch.
A single-feature change must not alter unrelated perspectives. A screen does not automatically
resolve hearing access, and automation does not prove reduced overall workload or safer operation.

The unchanged operational engine also runs with audio/accessibility/driver-workload scope. Its
complete safety/operational findings remain in the UI and export. The new source-context feedback
does not replace, suppress or verify those rule findings. Baseline rule text is identified separately.

## Saving and offline exports

**Save this demo review** appends an immutable snapshot to a separate `passenger_demo_reviews`
SQLite table. It freezes the design, full curated catalog/rules/excerpts and original operational
analysis. Identical inputs are idempotent; changed sources/rules create a different ID. Existing
registries, normal runs and evidence-review history are not rewritten. A saved snapshot remains
available under **Previously saved passenger demos**, even after current settings change.

The snapshot is not an EvidenceStore human support/contradiction judgment. Source provenance is
visible directly in this focused demo; no documents are sent to a model and no URL is fetched by
imported data. Source links open only if the user chooses them. No inference service is required.

Generate a standalone pair of Markdown/JSON records and an isolated SQLite file:

```bash
.venv/bin/python -m transdev.passenger_demo --out local/my-new-passenger-demo
```

The output directory must be new; an existing demo cannot be reseeded. Actual initial artifacts:
`local/passenger-demo-20261103/`. Use the UI **Try different design settings** control to explore
missing/unknown channels and trigger choices. There is no automatic persona editing or general
rule-authoring UI in this slice; the earlier organization administration remains available separately.

## Internal verification and remaining limits

Tests compare both variants, isolate single-feature changes, cover unknown inputs, reject corrupt
source hashes/references/extra evidence fields, retain unchanged safety findings and pin old snapshots
when source/rule text changes. AppTest exercises A/B, saving and unknown visual provision while
checking that the registry is untouched. These checks verify authored behavior, not empirical
passenger outcomes or the semantic correctness of every curated interpretation.

Future operational review must assess source applicability, the proposed need interpretations and
whether these checks help actual innovation decisions. The test cases are development cases,
not a held-out accuracy benchmark. No model evaluation criteria are consumed by this workflow.
