import json
import random
import re
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

INTENTS_PATH = Path(__file__).resolve().parent / "intents.json"


def load_intents():
    with INTENTS_PATH.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if "intents" not in data or not isinstance(data["intents"], list):
        raise ValueError("intents.json must contain an 'intents' list")
    return data["intents"]


INTENTS = load_intents()


def normalize(text):
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def score_intent(text, words, intent):
    best = 0
    for pattern in intent.get("patterns", []):
        cleaned = normalize(pattern)
        if not cleaned:
            continue
        if re.search(rf"\b{re.escape(cleaned)}\b", text):
            best = max(best, 10 + len(cleaned.split()))
            continue
        pattern_words = cleaned.split()
        overlap = sum(1 for word in pattern_words if word in words)
        if overlap == len(pattern_words):
            best = max(best, 6 + overlap)
        elif overlap:
            best = max(best, overlap)
    return best


def match_intent(message):
    text = normalize(message)
    if not text:
        return None

    words = set(text.split())
    ranked = sorted(
        ((score_intent(text, words, intent), intent) for intent in INTENTS),
        key=lambda item: item[0],
        reverse=True,
    )
    score, winner = ranked[0]
    if score < 1 or winner.get("tag") == "fallback":
        return next((intent for intent in INTENTS if intent.get("tag") == "fallback"), None)
    return winner


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Type a message first."}), 400
    if len(message) > 500:
        return jsonify({"error": "Please keep your question under 500 characters."}), 400

    intent = match_intent(message)
    if intent is None or not intent.get("responses"):
        reply = "I can help with syllabus, exams, placements, fees, and the timetable."
        tag = "fallback"
    else:
        reply = random.choice(intent["responses"])
        tag = intent.get("tag", "unknown")

    return jsonify({"reply": reply, "tag": tag})


if __name__ == "__main__":
    app.run(debug=True)
