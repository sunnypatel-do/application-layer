"""
Application-layer AI demo: a tiny RAG chatbot for DigitalOcean.

Layers you can point at during the session:
  1. Model layer        -> DigitalOcean Serverless Inference (foundation model)
  2. Data layer         -> DigitalOcean Knowledge Base (embeddings + OpenSearch)
  3. Orchestration      -> knowledge_base_retrieval tool (or a Managed Agent)
  4. Application layer  -> THIS app: UI, prompt, citations, "RAG on/off" switch

Two modes (chosen by environment variables):
  * Agent mode      : set AGENT_ENDPOINT + AGENT_ACCESS_KEY
                      (agent with an attached knowledge base, built in the control panel)
  * Serverless mode : set MODEL_ACCESS_KEY + KNOWLEDGE_BASE_ID
                      (one API call; the inference API does the retrieval for you)
"""
import json
import os

import requests
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static", static_url_path="/static")

INFERENCE_URL = os.getenv("INFERENCE_URL", "https://inference.do-ai.run/v1/chat/completions")
MODEL_ACCESS_KEY = os.getenv("MODEL_ACCESS_KEY", "")
KNOWLEDGE_BASE_ID = os.getenv("KNOWLEDGE_BASE_ID", "")
MODEL = os.getenv("MODEL", "openai-gpt-4o")  # any model ID from the Model Catalog

AGENT_ENDPOINT = os.getenv("AGENT_ENDPOINT", "").rstrip("/")
AGENT_ACCESS_KEY = os.getenv("AGENT_ACCESS_KEY", "")

SYSTEM_PROMPT = (
    "You are a friendly teaching assistant. Answer using the knowledge base when it is "
    "relevant and say so if the knowledge base does not contain the answer. "
    "Keep answers short (3-5 sentences) and written for beginners."
)
PLAIN_SYSTEM_PROMPT = "You are a friendly assistant. Keep answers short (3-5 sentences)."

TIMEOUT = 60


def mode() -> str:
    if AGENT_ENDPOINT and AGENT_ACCESS_KEY:
        return "agent"
    if MODEL_ACCESS_KEY and KNOWLEDGE_BASE_ID:
        return "serverless"
    return "unconfigured"


def sources_from_serverless(message: dict) -> list[str]:
    """Pull file/URL names out of the knowledge_base_retrieval tool annotation."""
    found: list[str] = []
    for ann in message.get("annotations") or []:
        if ann.get("type") != "tool_use":
            continue
        output = (ann.get("tool_use") or {}).get("output")
        try:
            data = json.loads(output) if isinstance(output, str) else (output or {})
        except json.JSONDecodeError:
            continue
        for item in data.get("results", []):
            name = (item.get("metadata") or {}).get("item_name")
            if name and name not in found:
                found.append(name)
    return found


def sources_from_agent(body: dict) -> list[str]:
    found: list[str] = []
    for item in (body.get("retrieval") or {}).get("retrieved_data", []):
        name = item.get("filename")
        if name and name not in found:
            found.append(name)
    return found


def ask_agent(question: str) -> dict:
    resp = requests.post(
        f"{AGENT_ENDPOINT}/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {AGENT_ACCESS_KEY}"},
        json={
            "messages": [{"role": "user", "content": question}],
            "stream": False,
            "include_retrieval_info": True,
        },
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    body = resp.json()
    return {
        "answer": body["choices"][0]["message"]["content"],
        "sources": sources_from_agent(body),
    }


def ask_serverless(question: str, use_rag: bool) -> dict:
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT if use_rag else PLAIN_SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "stream": False,
        "max_tokens": 600,
    }
    if use_rag:
        payload["tools"] = [
            {"type": "knowledge_base_retrieval", "knowledge_base_id": KNOWLEDGE_BASE_ID}
        ]
        payload["tool_choice"] = "auto"
    resp = requests.post(
        INFERENCE_URL,
        headers={"Authorization": f"Bearer {MODEL_ACCESS_KEY}"},
        json=payload,
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    message = resp.json()["choices"][0]["message"]
    return {
        "answer": message.get("content") or "",
        "sources": sources_from_serverless(message) if use_rag else [],
    }


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/health")
def health():
    return jsonify(status="ok", mode=mode())


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    use_rag = bool(data.get("use_rag", True))
    if not question:
        return jsonify(error="Please type a question."), 400

    current = mode()
    if current == "unconfigured":
        return (
            jsonify(
                error="App is not configured. Set MODEL_ACCESS_KEY + KNOWLEDGE_BASE_ID "
                "or AGENT_ENDPOINT + AGENT_ACCESS_KEY."
            ),
            503,
        )

    try:
        if current == "agent" and use_rag:
            result = ask_agent(question)
        elif current == "agent" and not use_rag and MODEL_ACCESS_KEY:
            result = ask_serverless(question, use_rag=False)
        elif current == "agent":
            return jsonify(error="RAG-off comparison needs MODEL_ACCESS_KEY as well."), 400
        else:
            result = ask_serverless(question, use_rag)
    except requests.HTTPError as exc:
        detail = exc.response.text[:300] if exc.response is not None else str(exc)
        return jsonify(error=f"Upstream error: {detail}"), 502
    except requests.RequestException as exc:
        return jsonify(error=f"Network error: {exc}"), 502

    result.update(mode=current, used_rag=use_rag)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8080")))
