# Application Layer in AI: RAG Chatbot Demo on DigitalOcean

A beginner-friendly demo for a session on the **application layer** of AI. You build a chatbot that answers questions from your own documents, then flip a switch to show the same model answering with and without a knowledge base.

**What the audience sees:** the model alone says "I don't know" about a fictional club. With the knowledge base on, it answers correctly and cites the source file.

## The layers this demo maps to

| Layer | In this demo | DigitalOcean product |
|---|---|---|
| Model | Foundation model that writes the answer | Inference (serverless) |
| Data | Sample docs, chunked and embedded | Knowledge Bases (stored in managed OpenSearch) |
| Orchestration | Retrieval before answering | `knowledge_base_retrieval` tool, or an Agent |
| **Application** | Web UI, system prompt, RAG on/off switch, source citations, server-side keys | App Platform (this Flask app) |

## Before the session (about 30-40 minutes, do it a day ahead)

Indexing takes five minutes or longer, so prepare in advance.

1. **Create a DigitalOcean account** and add a payment method or credit. Inference is usage-based, so a demo costs very little, but the OpenSearch database behind the knowledge base is billed while it exists (see Cost and cleanup).
2. **Create the knowledge base.** Control panel: DATA & LEARNING > Knowledge Bases > Create Knowledge Base.
   - Embeddings model: pick any listed option (it cannot be changed later).
   - Data source: *Upload a file*, then add both files from `sample-docs/`.
   - Leave chunking on the default (section-based).
   - Database: *Create new*, default region.
   - Wait for indexing to show Completed (Activity tab).
3. **Test retrieval** in the knowledge base's *Retrieve* tab or the RAG Playground. Search "When does the club meet?" and confirm the handbook chunk comes back. Copy the **knowledge base ID** from the knowledge base page.
4. **Create a model access key.** Control panel: INFERENCE > Serverless Inference (Model Access Keys) > Create key. Copy it once; it is not shown again.
5. **Deploy the app** (two options):
   - *Quick local run:* `pip install -r requirements.txt`, then
     `MODEL_ACCESS_KEY=... KNOWLEDGE_BASE_ID=... python app.py` and open http://localhost:8080.
   - *On DigitalOcean App Platform:* push this folder to GitHub, edit `github.repo` in `.do/app.yaml`, run `doctl apps create --spec .do/app.yaml`, then set `MODEL_ACCESS_KEY` and `KNOWLEDGE_BASE_ID` under the app's environment variables. If you create the app in the control panel instead, set the Run Command to `gunicorn --worker-tmp-dir /dev/shm --bind 0.0.0.0:8080 --workers 2 --timeout 90 app:app`. The app serves a health check at `/health`.
6. **Do a dry run** with the three sample questions and keep the app URL handy.

## Live session script (about 20 minutes)

1. **Frame it (3 min).** Show the layer diagram. Say: "Models are the engine. The application layer is the car."
2. **Plain model (3 min).** Untick *Use knowledge base*. Ask "When does the Northwind AI Club meet?" The model cannot know and will say so or guess. This is the problem RAG solves.
3. **Turn RAG on (3 min).** Tick the box and ask again. The answer is now correct and lists `northwind-ai-club-handbook.md` as the source.
4. **Look under the hood (4 min).** In the control panel open the knowledge base, show the indexed data source and the Retrieve tab with the returned chunks. Then show `app.py`: one request to the inference API with a `knowledge_base_retrieval` tool.
5. **Show what the application layer adds (4 min).** Point at the system prompt in `app.py`, the citations in the UI, the toggle, and the fact that the key lives on the server. Ask the audience: what guardrails would you add?
6. **Optional extension (3 min).** Open the control panel's Agent Platform, create an agent, attach the same knowledge base, and try it in the Agent Playground. Set `AGENT_ENDPOINT` and `AGENT_ACCESS_KEY` to run the app in agent mode.

## Questions to try

- "When does the Northwind AI Club meet?" (only the knowledge base knows)
- "Who is the club's faculty advisor and how do I join?"
- "What is the application layer in an AI system?" (answered from the primer)
- "What is the weather on Mars?" (shows what happens when the knowledge base has nothing relevant)

## Configuration

| Variable | Needed for | Notes |
|---|---|---|
| `MODEL_ACCESS_KEY` | Serverless mode | Model access key from the control panel |
| `KNOWLEDGE_BASE_ID` | Serverless mode | Shown on the knowledge base page |
| `MODEL` | Optional | A model ID from the Model Catalog. Defaults to `openai-gpt-4o`; if it is retired, pick a current ID from the catalog |
| `AGENT_ENDPOINT`, `AGENT_ACCESS_KEY` | Agent mode | From the agent's Overview and Settings tabs |

## Troubleshooting

- **Answer ignores the documents:** check the knowledge base finished indexing, and test the same question in the Retrieve tab.
- **App Platform: "No application module specified" / health check fails on port 8080:** App Platform does not read a Procfile for Python. Its auto-detected run command is bare `gunicorn`, which exits immediately. In the app, open the web component > Settings > Commands > Run Command > Edit, and enter:
  `gunicorn --worker-tmp-dir /dev/shm --bind 0.0.0.0:8080 --workers 2 --timeout 90 app:app`
  Also confirm HTTP port is `8080`, and that `requirements.txt` and `app.py` are at the **root** of the repo (not inside a subfolder), then redeploy. (DigitalOcean also requires `--worker-tmp-dir /dev/shm` for gunicorn.)
- **502 "Upstream error":** the message shows the API response. Usually a wrong or expired key, an unavailable model ID, or the provider's terms not yet accepted in the control panel.
- **No sources shown:** the model chose not to call retrieval. Ask a more specific question or make the system prompt stricter.

## Cost and cleanup

Delete resources after the session so nothing keeps billing: destroy the app, destroy the knowledge base, **and separately destroy its OpenSearch database** (destroying the knowledge base does not remove it), then delete the model access key.

## Files

- `app.py`: Flask backend, both modes
- `static/index.html`: chat UI
- `sample-docs/`: documents to upload to the knowledge base
- `Procfile`: the same start command, for reference
- `.do/app.yaml`: App Platform spec
