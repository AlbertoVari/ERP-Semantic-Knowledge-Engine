# ERP Semantic Knowledge Engine

**Ontology-driven GraphRAG and symbolic knowledge engineering for ERP consulting**

Portfolio prototype | Project concept: Alberto Vari (AlbertoVari) | AI-assisted implementation

![Architecture: independent builder, SQLite snapshot, local explorer and privacy boundary](docs/architecture.svg)

An independent research prototype exploring formal representation of ERP functional knowledge and graph-enhanced retrieval. No vendor affiliation. All example facts are synthetic.

## Architecture

The offline Builder and local Explorer have independent lifecycles. The Builder publishes a portable SQLite snapshot; consultants copy it locally from an authorized shared folder and run Python from VS Code. No MCP, central application server or executable packaging is required.

```mermaid
flowchart LR
  A[Synthetic facts] --> B[Knowledge Builder]
  B --> C[(SQLite snapshot)]
  C --> D[Local Explorer]
  Q[ERP question] --> S[Input guard] --> D
  D --> E[Lexical retrieval and graph expansion]
  E --> F[Outbound privacy guard]
  F --> G[Optional OpenAI API]
  E --> H[Offline evidence]
  G --> I[Output guard]
```

The OWL vocabulary defines functionality, parameters and values. The demo graph is populated from curated facts, not automatically derived from the ontology. V0.2 adds local PDF ingestion and page/chunk provenance. Local embeddings, automatic semantic relationship extraction and OWL inference remain planned.

## Quick start

Python 3.10+; from the repository root:

```bash
python builder.py --output demo.db
python explorer.py demo.db "Quale causale ERP usare per la chiusura effetti?"
python -m unittest discover -s tests -v
```

Optional local UI:

```bash
pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Optional cloud generation requires OPENAI_API_KEY and OPENAI_MODEL environment variables and separately billed API access. Set OPENAI_ENABLED=1 explicitly for authorized cloud processing. By default the demo returns retrieved evidence offline.

## V0.2 — private PDF ingestion (Windows / VS Code)

Keep private PDFs outside Git or inside the ignored documenti directory. Never commit private data.

```powershell
python -m pip install -r requirements.txt
Copy-Item config.example.yaml config.local.yaml
python builder.py --config config.local.yaml
python explorer.py kb/TSE_Knowledge_v001.db "Quale causale ERP utilizzare per la chiusura effetti?"
python -m streamlit run app.py --server.address 127.0.0.1
```

Edit config.local.yaml to point to your local PDF folder and a new output filename. Paths are relative to the config file. Existing snapshots are never overwritten. The output must reside on a local filesystem supporting hard links (e.g. NTFS). Copy completed snapshots to an authorized share only after review.

The builder extracts text page by page, deduplicates PDFs by SHA-256, creates overlapping chunks, rejects chunks matching the demo privacy policy, and writes anonymous document/page/chunk IDs into SQLite. The console reports document/page counts, blank pages and rejected chunks. It makes no cloud calls. Scanned pages require OCR (not implemented). Document filenames and physical paths are not stored. Keep a separate private mapping for source IDs; IDs follow sorted file order and can change between builds.

The real-PDF graph currently links pages to chunks; it is not a semantic ERP entity graph yet. Retrieval remains lexical plus graph expansion. Extra legacy configuration sections for OpenAI, embeddings and ontology do not activate features in this release.

Optional consultation via OpenAI (only after company approval):

```powershell
$env:OPENAI_ENABLED = "1"
$env:OPENAI_MODEL = "gpt-4.1-mini"
# Supply OPENAI_API_KEY securely in your local environment.
```

The sample model is configurable; API access is billed separately. Do not send sensitive documents or questions without authorization. The guards are illustrative, not a DLP guarantee.

## Demonstrated capabilities

| Capability | Implementation |
|---|---|
| Portable knowledge base | SQLite, separate builder and read-only explorer |
| Knowledge representation | OWL/RDF vocabulary and instance fixture |
| Graph-enhanced retrieval | Lexical ranking and bounded one-hop expansion |
| Symbolic reasoning | Deterministic configuration precedence rule |
| Source traceability | Synthetic evidence identifiers |
| Privacy | Local input and outbound pattern checks |
| Interface | Local Streamlit UI and CLI |

Example graph: Closure → usesParameter → PostingCode → suggestedValue → DEMO-900. DEMO-900 is fictional, not vendor guidance.

This is a minimal custom graph-enhanced retrieval prototype, not Microsoft's GraphRAG framework or a complete neuro-symbolic inference system.

## Repository map

- [builder.py](builder.py): builds a new SQLite snapshot.
- [explorer.py](explorer.py): read-only retrieval, graph expansion, optional OpenAI generation.
- [app.py](app.py): local interface.
- [security.py](security.py): illustrative input and payload checks.
- [ontology/erp.ttl](ontology/erp.ttl): formal OWL/RDF model.
- [examples/facts.json](examples/facts.json): synthetic graph and evidence.
- [tests/test_demo.py](tests/test_demo.py): offline acceptance tests.

## Privacy and threat model

Do not publish proprietary documents, derived knowledge or client records without permission. Physical paths and credentials are excluded from the database schema and the deliberately constructed outbound payload. Pattern checks are defense-in-depth only and cannot guarantee detection of all sensitive data, profanity or prompt injection. A local client can be modified by its user; anyone with snapshot access can read its full contents. Production requires OS permissions, trusted snapshot signatures, endpoint/network controls and approved individual API credentials. Never commit secrets. store=False does not guarantee zero retention. No API call is needed for offline tests.

## Roadmap — not yet implemented

- OCR and richer PDF layout extraction.
- Automatic entity and semantic relationship extraction.
- Local multilingual embeddings and hybrid ranking.
- OWL-RL inference, SPARQL and SHACL validation.
- Incremental ingestion, signed snapshots and atomic publication.
- Local semantic moderation and comprehensive privacy testing.
- Retrieval recall, groundedness and enterprise deployment evaluation.

## Technical references

[OWL 2](https://www.w3.org/TR/owl2-overview/) · [RDF](https://www.w3.org/RDF/) · [SHACL](https://www.w3.org/TR/shacl/) · [SQLite](https://sqlite.org/) · [OpenAI Python SDK](https://github.com/openai/openai-python)
