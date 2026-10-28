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
