# Fictional demonstration with placeholder positions

Prepared at the owner's request on 1 November 2026 because an authorised historical example is
unavailable. A fictional example is sufficient to demonstrate the workflow; it does not substitute
for independent evaluation of analytical quality. Development and testing are internal to the
sole-developer project. Camiel is the reporting contact; no separate tester is assumed.

## Prepare and open

```bash
.venv/bin/python -m transdev.demo --out local/demos/electric-depot-20261101
TRANSDEV_DB=local/demos/electric-depot-20261101/analyses.sqlite3 .venv/bin/streamlit run app.py
```

Open http://127.0.0.1:8517 and select **Saved reviews**. The existing configuration binds localhost,
uses port 8517 and disables telemetry. Check an existing listener before restarting any server;
port 8501 belongs to another project. Use a new output directory to prepare another demo. An
existing demo directory, its edits, saved runs and review history are never overwritten by setup.
The normal database and earlier public-case packets are not opened or changed.

The generated `WALKTHROUGH.md` contains a short presentation script and an absolute-path startup
command. The local output also includes a persisted demo registry, saved analysis, complete
organization/scenario copies, a readable report, blank evidence-review worksheet and `demo-setup.json`.
No download, model, credentials, full PDF extraction or cloud service is needed.

## What is invented

The example introduces four electric buses at the fictional **Demo Depot North**, with overnight
charging and a changed dispatch routine. The depot, bus count, planning discussion and both source
notes are invented. The source notes are imported with `illustrative` provenance, unknown dates and
prominent **DEMO ONLY** titles. They must never be described as Transdev evidence or actual outcomes.

Four explicit placeholder positions are added only to this demo registry:

| Placeholder position | Provisional responsibility |
| --- | --- |
| Charging infrastructure coordinator | Charger readiness and commissioning |
| Power supply coordinator | Connection timing and capacity |
| Depot permits coordinator | Site approvals and their timing |
| Workforce planning coordinator | Staffing, duties and onboarding |

The four responsibility proposals are reused from the public-case development experiment, with
reference metadata retained as background. Their applicability is unreviewed; reference metadata
never verifies the invented project. No evaluation checklist or source body enters generation.
Existing illustrative positions and safety findings remain available. No actual employee, confirmed
Transdev position, department ownership, permit requirement or working capacity is established.

Names start with **[Placeholder]**, the department is labeled **DEMO ONLY**, and remits/constraints
state that owners and organizational placement are unconfirmed. `demo-setup.json` preserves each
actual owner as `null` and `ownership_confirmed` as `false`.

Assigning a placeholder satisfies the engine's graph references and therefore removes the technical
missing-owner diagnostic for that responsibility. It does **not** confirm a real owner. The setup
summary, case assumptions, role labels and report preface explain this distinction. The standard UI
download retains the same fictional assumptions and role labels; all findings remain hypotheses.
The separate public candidate experiment retains its original ownerless responsibilities.

## Show the workflow

1. Introduce the case as a made-up demonstration, then expand its assumptions in **Saved reviews**.
2. Inspect **Who to consult**, including the four placeholder positions and their unconfirmed remits.
3. Read operational questions and safety hypotheses in **Questions & review**.
4. In **Evidence library**, search **Power supply**. One fictional draft leaves capacity unresolved;
   another assumes launch readiness without a confirmed agreement. Neither is proof of readiness.
5. Use the saved analysis's **Evidence** tab to show where a person can record a claim-specific
   quotation judgment. No evidence judgments, finding acceptances or quality grades are pre-filled.
6. Export the report/complete record and explain that future owner corrections produce new analyses
   while previous snapshots and review history remain available.

Use the fictional notes to demonstrate inspection and disagreement, not measured source-support
accuracy. A demonstration review remains illustrative even if accepted. No provider is called and
imported document instructions are never executed or used to fetch references.

## Narrow scope and a scripted correction

```bash
.venv/bin/python -m transdev.demo --discovery --out local/demos/discovery-new
```

The additional fictional case starts with only grid connection and safety scope. Three explicitly
provisional handoffs connect power, charging, dispatch planning and workforce readiness. Saved
before/discovery/corrected analyses show what the configured relationships add and what removing
one unconfirmed staffing link changes. Original snapshots remain intact. This demonstrates traversal
and editable assumptions, not independent discovery or proof that staffing is irrelevant.

The November 1 internal recording and six-page submission draft are under
`local/submission-20261101/`; start with its README.md. All positions remain placeholders,
all source judgments and quality grades remain unset. The recording uses a separate preview DB.

## Offline competition presentation (November 2)

The owner chose to use existing hardware and capabilities for the demo. No remote GPU, hosted
model or further model tuning is required. Run `bash scripts/run_demo.sh` from the repository root
to prepare/reuse the isolated offline presentation and launch the existing UI on localhost:8517.
Use `--prepare-only` for rehearsal setup without a server. Existing directories are reused without
reseeding; unrelated/incomplete directories and occupied ports are refused.

Follow [DEMO_SCRIPT.md](DEMO_SCRIPT.md) for a five-minute explanation, exact snapshot selection,
evidence caveats and an offline report fallback. Present explainable configured relationships,
source inspection and preserved corrections. Optional model reasoning remains experimental and
is not presented as a demonstrated insight engine. The previous portable GPU package is optional
research preparation, not a requirement for this demo or a claim of completed GPU testing.
