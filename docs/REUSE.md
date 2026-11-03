# Reuse decisions — 2026-10-28

No starter source or archive was available; this foundation was reconstructed. No proprietary source copied.

| Component | Version / license | Decision and source |
| --- | --- | --- |
| Pydantic | 2.14.1 / MIT | Selected: strict schemas and JSON validation avoid custom infrastructure. Python 3.12 installed successfully. [Package](https://pypi.org/project/pydantic/), [license](https://github.com/pydantic/pydantic/blob/main/LICENSE). |
| SQLite, unittest, argparse, hashlib | Python 3.12.3 standard library / Python distribution licenses; SQLite public domain | Selected: local transactions, tests, CLI and reproducible identities without services. [SQLite](https://www.sqlite.org/copyright.html), [Python](https://docs.python.org/3/library/). |
| Streamlit | 1.66.1 / Apache-2.0 | Selected as an optional local UI: native forms, downloads, charts and AppTest avoid custom web infrastructure. Python 3.12 installation and form tests pass. [Repository](https://github.com/streamlit/streamlit), [terms](https://streamlit.io/terms-of-use). |
| pip-audit | 2.10.1 / Apache-2.0 | Development-only dependency auditor, not an application dependency. [Repository](https://github.com/pypa/pip-audit). |
| NetworkX, boto3, vector databases | Not installed or version-selected | Deferred: simple adjacency traversal is enough; no model/cloud access needed. License/maintenance review required before introducing them. |
| TopicGPT, RAGChecker | Not installed or version-selected | Deferred: no evidence corpus or RAG yet. No code reused; full license/security/compatibility review remains pending. [TopicGPT](https://github.com/chtmp223/topicGPT), [RAGChecker](https://github.com/amazon-science/RAGChecker). |
| Concordia, GATSim, Polis | Not installed or version-selected | Outside initial slice: no agent/population simulation or public participation platform needed. No code reused; license review pending if scope changes. [Concordia](https://github.com/google-deepmind/concordia), [GATSim](https://github.com/qiliuchn/gatsim), [Polis](https://github.com/compdemocracy/polis). |

Runtime pins including Pydantic's four transitive dependencies are recorded in `requirements.lock`.
Pydantic parses local data and does not require a network service. SQLite keeps data on the workstation.
No AGPL/noncommercial source, cloud SDK, telemetry service or commercial persona platform code was imported.
Upstream release/installation/license checks support selecting Pydantic; they are not a complete supply-chain audit.
Build dependencies use normal isolated setuptools packaging. Review and refresh pins deliberately, with regression tests.

## Milestone 2 additions

Streamlit remains optional (`.[ui]`); the CLI still uses only Pydantic plus the standard library.
Its larger dependency footprint is justified by self-service editing and review: 39 UI/runtime packages (including core),
pinned in `requirements-ui.lock`. Native Graphviz rendering accepts quoted DOT text without another Python graph library.
No external UI components, model service, image uploads, custom JavaScript or public hosting were added.

The first Streamlit 1.66.0 resolution installed Pillow 12.3.0. `pip-audit` reported 39 advisories in that image-library version.
Upgraded through normal resolution to Streamlit 1.66.1 and Pillow 13.0.0 (compatible with its upstream dependency constraints);
`pip check` and a fresh audit then passed. The UI extra explicitly pins the patched Pillow minimum version in this snapshot.
Pillow is a transitive UI dependency, not a feature added to process customer images.
[Pillow package and license](https://pypi.org/project/pillow/), [Streamlit package metadata](https://pypi.org/project/streamlit/).
Installed dependency metadata provides individual licenses; no source was copied or noncommercial/AGPL artifact imported.

Official [form API](https://docs.streamlit.io/develop/api-reference/execution-flow/st.form) and
[AppTest API](https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest) informed the implementation and tests.
No browser automation dependency is introduced; tests simulate the app, not browser rendering.

## Visual design assets — 2026-10-28

- Official unmodified Transdev logo SVG: https://brandguide.transdev.nl/files/transdev-logo-fc-1.svg .
  Use governed by Transdev's brand rules, not an open-source license. Retained locally for this private challenge prototype;
  do not imply endorsement or redistribute as an independently licensed asset.
  Guidelines: https://brandguide.transdev.nl/files/en-transdev-brandbook-2024-lettertype.pdf .
- Manrope variable font: https://github.com/google/fonts/tree/main/ofl/manrope . SIL Open Font License 1.1,
  bundled unmodified with the required copyright/license in `transdev/assets/Manrope-OFL.txt`.
  This is a compatible open font choice, not Transdev's proprietary Karbon/Move typefaces.
- Custom CSS and escaped presentation fragments: project-authored; no third-party template, UI kit or external script.
  Logo and font are local; the application does not fetch fonts or brand assets during use.
- Playwright 1.64.1 (Apache-2.0) was installed as development-only tooling for real browser checks,
  using an existing cached Chromium binary. It is not an application or CI dependency in this milestone.

Asset snapshot SHA-256 (downloaded 2026-10-28):
- `Manrope.ttf`: `3ae11c49db0455a3cc33e37d380f20fdb8c7f8b41dc07625c177e3d87a9d6ae6`
- `transdev-logo.svg`: `d6b016a52a83d884d083e7bf9d710020c04d2f91525829838134ae757c5f1fae`

Upstream logo/license formatting is retained byte-for-byte (including trailing spacing); `.gitattributes`
exempts only these two files from whitespace warnings. Project source and CSS retain normal whitespace checks.

## Model reasoning (milestone 3, 2026-10-28)

- Evaluated the [official Ollama Python client](https://github.com/ollama/ollama-python) (MIT; version not selected).
  For this fixed, local-only JSON endpoint, selected the existing Python urllib/json stack rather than adding a client dependency.
  The adapter is bounded, rejects redirects/cloud routing and does not recreate streaming, tool execution or SDK infrastructure.
  If transport/provider needs expand, prefer the maintained SDK instead of growing a custom HTTP framework.
- Ollama server **0.40.11** was already installed and running. Initially no models were available.
  [Structured output](https://docs.ollama.com/capabilities/structured-outputs) and [chat API](https://docs.ollama.com/api/chat)
  documentation informed the schema format and explicit generation settings.
- Explicitly downloaded [qwen3:0.6b](https://ollama.com/library/qwen3:0.6b), approximately 523 MB, Q4_K_M; Apache-2.0.
  [Qwen model source/card](https://huggingface.co/Qwen/Qwen3-0.6B). The installed full digest is captured in generation records.
  Selected for CPU/memory-constrained integration tests, not as a demonstrated quality winner or a PoC model recommendation.
  At inspection the laptop had 7.4 GiB total RAM and about 2.1 GiB available; larger models were not downloaded.
- No model weights are committed or bundled with the app. Installations and inference are explicit local actions.
- No new Python runtime dependencies or cloud SDKs were introduced; core/UI lock files are unchanged.
- Deferred Bedrock/boto3: no credentials, enabled models or AWS configuration were found; no AWS calls attempted.

## Quality assessment — 2026-10-29

- Reused Pydantic, SQLite and native Streamlit forms/data editing; no additional runtime dependency or LLM judge framework.
  Criteria validation and append-only assessment storage are small project-specific business logic.
- Tested local [qwen3:1.7b](https://ollama.com/library/qwen3:1.7b), approximately 1.4 GB, Q4_K_M, Apache-2.0.
  [Upstream card/license](https://huggingface.co/Qwen/Qwen3-1.7B). The default is unchanged after its structured call timed out.
  Context/output controls follow [Ollama context guidance](https://docs.ollama.com/context-length); using a larger context increases memory needs.
- [NIST ARIA evaluation planning](https://www.nist.gov/publications/aria-evaluation-planning-manual-elements-aria-style-ai-evaluations)
  and [NIST's sequestered evaluation rationale](https://pages.nist.gov/ai-technology-evaluation/) informed separation of
  reference criteria, generation and user assessment. No NIST code, certification or formal compliance claim is involved.
- A source link, self-declared independent reviewer or completed form does not establish external validation.

## Evidence / design increment (29 October 2026)

- SQLite FTS5 (bundled SQLite 3.45.1 locally, public domain): selected for small local corpora;
  [official FTS5 documentation](https://www.sqlite.org/fts5.html). Available in local Python;
  no external service, embeddings, network calls or new package. CI exercises the same schema.
- Native Streamlit 1.66.1 controls retained, including file upload; application validates UTF-8,
  extensions and byte limits independently. No PDF parser introduced.
- [Vercel guidelines](https://vercel.com/design/guidelines),
  [no-slop-ui](https://github.com/LeoStehlik/no-slop-ui) (MIT reference, no code imported),
  and [Primer data-table patterns](https://primer.style/product/components/data-table/)
  inform hierarchy and accessible interactions. React component packages rejected for this slice:
  the existing Python UI already provides working forms and tests. See DESIGN.md.
- Vector databases / RAG frameworks deferred: literal search plus explicit human source judgment
  is inspectable and sufficient to test this workflow. Automated citation entailment is not claimed.

## Public-case development preparation (30 October 2026)

`transdev.public_benchmark` invokes the already installed Poppler `pdftotext` command only for two
explicitly supplied local PDFs, using fixed subprocess arguments without a shell or network calls.
This is a repository development utility, not a bundled Python dependency or product PDF importer.
Public URLs, dates, representations and limitations are in `docs/public_cases/sources.json`.
Original PDFs and normalized full-text snapshots remain ignored local artifacts. Three web-source
entries are short attributed developer paraphrases; they must not be quoted as original wording.
No proprietary application code, new Python package, model download or cloud service was added.

## Local recording tool (November 1)

Playwright's FFmpeg v1013 development binary was downloaded to ignored
`local/tools/playwright/` for internal browser recordings. It is not an application dependency,
not included in runtime lockfiles and not distributed with the application. No model downloaded,
cloud service purchased or runtime dependency introduced for this increment.

## Compact reasoning experiment (November 2)

Reused the existing Pydantic schemas, reviewed-scope validation, deterministic analysis, provider
boundary, SQLite audit and report exports. No framework, retrieval stack, agent system or runtime
dependency added. General inspiration: Anthropic's simple workflow decomposition and Microsoft's
graph-local context. Primary links and application-specific limits are in COMPACT_REASONING.md.

## Passenger-information source excerpts (November 3)

Used short attributed excerpts from RNIB Cymru research recommendations, an Action on Hearing Loss
(now RNID) consultation response and UK Department for Transport guidance. Full URLs, exact selected
text, locations, date uncertainty and scope caveats are in the catalog and PASSENGER_DEMO.md.
No full reports, survey microdata, proprietary code or third-party persona datasets were copied.
UK context is not a Dutch legal requirement. Source implications and rules are developer-authored
hypotheses. No dependency, scraping framework, model download or cloud service added.
