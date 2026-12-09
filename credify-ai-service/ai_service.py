"""
Credify AI REST Microservice
Provides real-time machine learning inference for consumer reviews:
- /analyze (POST): Predicts Authenticity, Credibility Score, Quality, Sentiment & Heuristics
- /health (GET): Service health check and model loading status
- /metrics (GET): Validation metrics from training
- /batch-analyze (POST): Bulk inference
Runs on port 8000 (standard port configured in Spring Boot application.properties)
Zero external web dependencies: Uses Python standard library http.server with multithreading.
"""

import os
import sys
import json
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn

import joblib
from linguistic_features import LinguisticFeatureExtractor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("credify-ai")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
PORT = int(os.environ.get("PORT", 8000))

# Load models into memory
logger.info("Initializing Credify AI Engine...")
auth_path = os.path.join(MODELS_DIR, "authenticity_pipeline.joblib")
qual_path = os.path.join(MODELS_DIR, "quality_pipeline.joblib")
sent_path = os.path.join(MODELS_DIR, "sentiment_pipeline.joblib")
metrics_path = os.path.join(MODELS_DIR, "metrics.json")

if not all(os.path.exists(p) for p in [auth_path, qual_path, sent_path]):
    logger.error("Model artifacts not found! Please run train_models.py before starting the service.")
    sys.exit(1)

auth_model = joblib.load(auth_path)
qual_model = joblib.load(qual_path)
sent_model = joblib.load(sent_path)
feature_extractor = LinguisticFeatureExtractor()

metrics_cache = {}
if os.path.exists(metrics_path):
    with open(metrics_path, "r", encoding="utf-8") as f:
        metrics_cache = json.load(f)

logger.info("Models loaded successfully into memory.")

def predict_single(text):
    text = (text or "").strip()
    if not text:
        return {
            "authenticityScore": 0.0,
            "credibilityScore": 0.0,
            "authenticityStatus": "PENDING",
            "qualityCategory": "LOW",
            "qualityScore": 0.0,
            "sentiment": "UNKNOWN",
            "diagnostics": {}
        }

    # 1. Authenticity
    probs = auth_model.predict_proba([text])[0]
    classes = list(auth_model.classes_)
    auth_idx = classes.index(1) if 1 in classes else 0
    auth_prob = float(probs[auth_idx])
    credibility_score = round(auth_prob * 100.0, 1)

    if auth_prob >= 0.70:
        auth_status = "VERIFIED"
    elif auth_prob >= 0.40:
        auth_status = "NEEDS_REVIEW"
    else:
        auth_status = "FLAGGED"

    # 2. Quality
    qual_label = str(qual_model.predict([text])[0])
    qual_probs = qual_model.predict_proba([text])[0]
    qual_classes = list(qual_model.classes_)
    prob_dict = {c: float(p) for c, p in zip(qual_classes, qual_probs)}
    qual_score = round(
        (prob_dict.get("HIGH", 0.0) * 1.0 + prob_dict.get("MEDIUM", 0.0) * 0.55 + prob_dict.get("LOW", 0.0) * 0.15) * 100.0,
        1
    )

    # 3. Sentiment
    sent_label = str(sent_model.predict([text])[0])
    sent_probs = sent_model.predict_proba([text])[0]
    sent_classes = list(sent_model.classes_)
    sent_prob_dict = {c: float(p) for c, p in zip(sent_classes, sent_probs)}

    # 4. Diagnostics
    feat_vector = feature_extractor.extract_single(text)
    feature_names = feature_extractor.get_feature_names_out()
    diagnostics = {name: round(float(val), 3) for name, val in zip(feature_names, feat_vector)}

    return {
        "authenticityScore": round(auth_prob, 4),
        "credibilityScore": credibility_score,
        "authenticityStatus": auth_status,
        "qualityCategory": qual_label,
        "qualityScore": qual_score,
        "sentiment": sent_label,
        "sentimentProbabilities": sent_prob_dict,
        "diagnostics": diagnostics
    }

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True

class CredifyAIRequestHandler(BaseHTTPRequestHandler):
    def send_json(self, status_code, data):
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path == "" or path == "/health":
            self.send_json(200, {
                "status": "UP",
                "service": "credify-ai-engine",
                "version": "1.0.0",
                "modelsLoaded": True,
                "endpoints": ["/health", "/metrics", "/analyze", "/batch-analyze"]
            })
        elif path == "/metrics":
            self.send_json(200, metrics_cache)
        else:
            self.send_json(404, {"error": "Endpoint not found"})

    def do_POST(self):
        path = self.path.split("?")[0].rstrip("/")
        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length)

        try:
            body = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except Exception:
            self.send_json(400, {"error": "Invalid JSON payload"})
            return

        if path == "/analyze":
            # Supports both {"text": "..."} and {"reviewText": "..."}
            text = body.get("text") or body.get("reviewText") or ""
            result = predict_single(text)
            self.send_json(200, result)

        elif path == "/batch-analyze":
            items = body.get("reviews", [])
            results = []
            for item in items:
                if isinstance(item, str):
                    results.append(predict_single(item))
                elif isinstance(item, dict):
                    t = item.get("text") or item.get("reviewText") or ""
                    res = predict_single(t)
                    if "id" in item:
                        res["id"] = item["id"]
                    results.append(res)
            self.send_json(200, {"results": results, "count": len(results)})

        else:
            self.send_json(404, {"error": "Endpoint not found"})

    def log_message(self, format, *args):
        # Clean logging
        logger.info(f"{self.client_address[0]} - {args[0]}")

def run_server():
    server_address = ("0.0.0.0", PORT)
    httpd = ThreadedHTTPServer(server_address, CredifyAIRequestHandler)
    logger.info(f"Credify AI Microservice is running at http://localhost:{PORT}")
    logger.info("Ready to accept review analysis requests from Spring Boot backend.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Stopping AI Microservice...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()

