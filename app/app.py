# app.py
import os
import time
import json
from typing import Any, Dict, Tuple

from flask import Flask, jsonify, render_template_string
from azure.storage.blob import BlobServiceClient
import yaml

# -------------------------
# Configuration
# -------------------------

AZURE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
AZURE_CONTAINER_NAME = os.getenv("AZURE_BLOB_CONTAINER_NAME", "content")

# Noms de blobs attendus dans le container
BLOB_FILES = {
    "events": "events.json",
    "news": "news.json",
    "faq": "faq.yaml",
}

CACHE_TTL_SECONDS = 60

app = Flask(__name__)

# -------------------------
# Client Azure Blob
# -------------------------

blob_service_client = None
container_client = None

if AZURE_CONNECTION_STRING:
    try:
        blob_service_client = BlobServiceClient.from_connection_string(
            AZURE_CONNECTION_STRING
        )
        container_client = blob_service_client.get_container_client(
            AZURE_CONTAINER_NAME
        )
    except Exception as e:
        # On ne fait pas planter l'app, mais readyz reflètera l'erreur
        print(f"[WARN] Impossible d'initialiser Azure Blob: {e}")


# -------------------------
# Cache mémoire simple
# -------------------------
# cache = {
#   "events": (timestamp, data),
#   "news": (timestamp, data),
#   "faq": (timestamp, data),
# }

cache: Dict[str, Tuple[float, Any]] = {}


def get_from_cache(key: str):
    """Retourne la valeur du cache si non expirée, sinon None."""
    entry = cache.get(key)
    if not entry:
        return None
    ts, data = entry
    if time.time() - ts > CACHE_TTL_SECONDS:
        # Expiré
        cache.pop(key, None)
        return None
    return data


def set_in_cache(key: str, value: Any):
    cache[key] = (time.time(), value)


# -------------------------
# Lecture depuis Azure Blob
# -------------------------


def load_blob_content(name: str) -> Any:
    """
    Charge le contenu d'un blob (JSON ou YAML) et le retourne
    sous forme de structure Python.
    """
    if container_client is None:
        raise RuntimeError("Azure Blob Storage non initialisé")

    blob_name = BLOB_FILES[name]
    blob_client = container_client.get_blob_client(blob_name)
    content = blob_client.download_blob().readall().decode("utf-8")

    if blob_name.endswith(".json"):
        return json.loads(content)
    elif blob_name.endswith(".yaml") or blob_name.endswith(".yml"):
        return yaml.safe_load(content)
    else:
        raise ValueError(f"Format de fichier non supporté: {blob_name}")


def get_data(name: str) -> Any:
    """
    Récupère les données soit depuis le cache, soit depuis Azure Blob.
    """
    cached = get_from_cache(name)
    if cached is not None:
        return cached

    data = load_blob_content(name)
    set_in_cache(name, data)
    return data


# -------------------------
# Endpoints API
# -------------------------


@app.route("/api/events", methods=["GET"])
def api_events():
    try:
        data = get_data("events")
        # On impose une structure stable : {"items": [...]}
        return jsonify({"items": data}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/news", methods=["GET"])
def api_news():
    try:
        data = get_data("news")
        return jsonify({"items": data}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/faq", methods=["GET"])
def api_faq():
    try:
        data = get_data("faq")
        # FAQ YAML -> on s'assure aussi d'une clé items
        if isinstance(data, dict) and "items" in data:
            payload = data
        else:
            payload = {"items": data}
        return jsonify(payload), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# -------------------------
# Health & readiness
# -------------------------


@app.route("/healthz", methods=["GET"])
def healthz():
    """
    Vérifie que le process Flask est vivant.
    Ne dépend pas d'Azure.
    """
    return jsonify({"status": "ok", "service": "flask-backend"}), 200


@app.route("/readyz", methods=["GET"])
def readyz():
    """
    Vérifie que l'application est prête :
    - Config Azure présente
    - Accès au container et à un blob test
    """
    if container_client is None:
        return jsonify({"status": "not_ready", "reason": "no_container_client"}), 503

    try:
        # Test minimal : lister un blob ou lire un petit fichier
        blob_name = BLOB_FILES["events"]
        blob_client = container_client.get_blob_client(blob_name)
        blob_client.get_blob_properties()
        return jsonify({"status": "ready"}), 200
    except Exception as e:
        return jsonify({"status": "not_ready", "reason": str(e)}), 503


# -------------------------
# interface web
# -------------------------

INDEX_HTML = """
<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <title>Plateforme de contenu statique</title>
  <style>
    body { font-family: sans-serif; margin: 2rem; }
    h1 { margin-bottom: 0.5rem; }
    .section { margin-top: 2rem; }
    pre { background: #f4f4f4; padding: 1rem; overflow-x: auto; }
    .status-ok { color: green; }
    .status-bad { color: red; }
  </style>
</head>
<body>
  <h1>Plateforme de contenu statique</h1>
  <p>Backend Flask - Azure Blob Storage - API REST</p>

  <div class="section">
    <h2>Statut du service</h2>
    <p>Health: <span id="health-status">...</span></p>
    <p>Ready: <span id="ready-status">...</span></p>
  </div>

  <div class="section">
    <h2>Événements</h2>
    <button onclick="loadData('events')">Recharger</button>
    <pre id="events-output">Clique sur "Recharger" pour charger les événements.</pre>
  </div>

  <div class="section">
    <h2>Actualités</h2>
    <button onclick="loadData('news')">Recharger</button>
    <pre id="news-output">Clique sur "Recharger" pour charger les actualités.</pre>
  </div>

  <div class="section">
    <h2>FAQ</h2>
    <button onclick="loadData('faq')">Recharger</button>
    <pre id="faq-output">Clique sur "Recharger" pour charger la FAQ.</pre>
  </div>

<script>
async function checkStatus() {
  try {
    const h = await fetch('/healthz');
    const hJson = await h.json();
    const healthSpan = document.getElementById('health-status');
    if (h.ok) {
      healthSpan.textContent = hJson.status || 'ok';
      healthSpan.className = 'status-ok';
    } else {
      healthSpan.textContent = 'error';
      healthSpan.className = 'status-bad';
    }
  } catch (e) {
    document.getElementById('health-status').textContent = 'error';
  }

  try {
    const r = await fetch('/readyz');
    const rJson = await r.json();
    const readySpan = document.getElementById('ready-status');
    if (r.ok) {
      readySpan.textContent = rJson.status || 'ready';
      readySpan.className = 'status-ok';
    } else {
      readySpan.textContent = rJson.status || 'not_ready';
      readySpan.className = 'status-bad';
    }
  } catch (e) {
    document.getElementById('ready-status').textContent = 'error';
  }
}

async function loadData(type) {
  let url = '';
  let outputId = '';
  if (type === 'events') {
    url = '/api/events';
    outputId = 'events-output';
  } else if (type === 'news') {
    url = '/api/news';
    outputId = 'news-output';
  } else if (type === 'faq') {
    url = '/api/faq';
    outputId = 'faq-output';
  }

  const pre = document.getElementById(outputId);
  pre.textContent = 'Chargement...';

  try {
    const res = await fetch(url);
    const json = await res.json();
    pre.textContent = JSON.stringify(json, null, 2);
  } catch (e) {
    pre.textContent = 'Erreur: ' + e;
  }
}

checkStatus();
</script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    return render_template_string(INDEX_HTML)


# -------------------------
# Entrée principale
# -------------------------

if __name__ == "__main__":
    # Pour le dev local
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)
