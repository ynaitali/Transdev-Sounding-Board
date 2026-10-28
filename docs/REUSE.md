# Reuse decisions — 2026-10-28

No starter source or archive was available; this foundation was reconstructed. No proprietary source copied.

| Component | Version / license | Decision and source |
| --- | --- | --- |
| Pydantic | 2.14.1 / MIT | Selected: strict schemas and JSON validation avoid custom infrastructure. Python 3.12 installed successfully. [Package](https://pypi.org/project/pydantic/), [license](https://github.com/pydantic/pydantic/blob/main/LICENSE). |
| SQLite, unittest, argparse, hashlib | Python 3.12.3 standard library / Python distribution licenses; SQLite public domain | Selected: local transactions, tests, CLI and reproducible identities without services. [SQLite](https://www.sqlite.org/copyright.html), [Python](https://docs.python.org/3/library/). |
| Streamlit | Version not selected / Apache-2.0 | Evaluated public project and license; deferred until persistent editing workflow is ready. Larger installation/UI surface is unnecessary for this CLI slice. [Repository](https://github.com/streamlit/streamlit), [terms](https://streamlit.io/terms-of-use). |
| pip-audit | 2.10.1 / Apache-2.0 | Development-only dependency auditor, not an application dependency. [Repository](https://github.com/pypa/pip-audit). |
| NetworkX, boto3, vector databases | Not installed or version-selected | Deferred: simple adjacency traversal is enough; no model/cloud access needed. License/maintenance review required before introducing them. |
| TopicGPT, RAGChecker | Not installed or version-selected | Deferred: no evidence corpus or RAG yet. No code reused; full license/security/compatibility review remains pending. [TopicGPT](https://github.com/chtmp223/topicGPT), [RAGChecker](https://github.com/amazon-science/RAGChecker). |
| Concordia, GATSim, Polis | Not installed or version-selected | Outside initial slice: no agent/population simulation or public participation platform needed. No code reused; license review pending if scope changes. [Concordia](https://github.com/google-deepmind/concordia), [GATSim](https://github.com/qiliuchn/gatsim), [Polis](https://github.com/compdemocracy/polis). |

Runtime pins including Pydantic's four transitive dependencies are recorded in `requirements.lock`.
Pydantic parses local data and does not require a network service. SQLite keeps data on the workstation.
No AGPL/noncommercial source, cloud SDK, telemetry service or commercial persona platform code was imported.
Upstream release/installation/license checks support selecting Pydantic; they are not a complete supply-chain audit.
Build dependencies use normal isolated setuptools packaging. Review and refresh pins deliberately, with regression tests.
