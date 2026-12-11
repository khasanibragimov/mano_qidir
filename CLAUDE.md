# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project

Semantic search over Uzbek PDF documents (Django 5.2, SQLite, local open-source models, UI in Uzbek). Interview task; requirements are in `docs/PROJECT_PLAN.md`.

## Commands

```bash
make up / down / logs                     # Docker stack (docker/docker-compose.yml): web + worker on :8000
pip install -r requirements/dev.txt       # local setup
python src/manage.py migrate
python src/manage.py run_indexer          # worker
python src/manage.py runserver            # web
python -m pytest                          # tests, with fake models; -m model uses the real ones
python scripts/evaluate.py --details      # search quality (Recall@k, MRR)
```

## Architecture

- `src/apps/documents/`: upload, status, deletion and indexing (`services/`: extract -> normalize -> chunking -> indexer).
- `src/apps/search/`: `engine.py` (embedding + BM25 -> RRF -> reranker), `embeddings.py` (e5), `reranker.py` (int8 ONNX).
- `web` and `worker` communicate only through the database: `Document.status` is the queue and `IndexState.version` invalidates the in-memory index. Anything that changes searchable chunks must call `IndexState.bump()`.
- `normalize()` must be applied identically to queries and documents. Changing it, the chunk size or the embedding model requires re-indexing.
- Settings: one file per concern in `src/config/settings/`; env vars come from `.envs/.env` (all optional).

## Conventions

Line length 120 (black, isort, flake8). User-facing text, comments and docs are in Uzbek.
