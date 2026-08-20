"""
AI Quiz Generator — Web UI
Serves a single-page app that generates quizzes via OpenRouter / Gemini
and lets you take them in the browser.
"""

from __future__ import annotations

import json
import os
import random
import sys
from pathlib import Path

from flask import Flask, jsonify, render_template, request

sys.path.insert(0, str(Path(__file__).parent))

from config import CONFIG
from providers import ProviderError, get_provider
from quiz import Quiz, build_prompt, parse_quiz_response

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/generate")
def api_generate():
    body = request.get_json(force=True) or {}
    topic = (body.get("topic") or "").strip()
    num_questions = int(body.get("num_questions") or 5)
    difficulty = (body.get("difficulty") or "medium").lower()
    backend = (body.get("backend") or "openrouter").lower()

    if not topic:
        return jsonify({"error": "Topic is required."}), 400
    if num_questions < 1 or num_questions > 20:
        return jsonify({"error": "Number of questions must be between 1 and 20."}), 400
    if difficulty not in {"easy", "medium", "hard"}:
        return jsonify({"error": "Difficulty must be easy, medium, or hard."}), 400
    if backend not in {"openrouter", "gemini"}:
        return jsonify({"error": "Backend must be openrouter or gemini."}), 400

    try:
        provider = get_provider(backend, CONFIG)
    except ProviderError as e:
        return jsonify({"error": str(e)}), 500

    prompt = build_prompt(topic, num_questions, difficulty)

    try:
        raw = provider.generate(prompt)
    except ProviderError as e:
        return jsonify({"error": f"Generation failed: {e}"}), 502

    try:
        quiz = parse_quiz_response(raw, topic, difficulty)
    except ValueError as e:
        return jsonify({"error": f"Could not parse quiz: {e}"}), 502

    # Shuffle questions and options for the play session
    questions = list(quiz.questions)
    random.shuffle(questions)
    for q in questions:
        opts = list(q.options)
        correct = opts[q.correct_index]
        random.shuffle(opts)
        q.options = opts
        q.correct_index = opts.index(correct)

    return jsonify(quiz.to_dict())


@app.post("/api/check")
def api_check():
    """Check a single answer and return whether it's correct + explanation."""
    body = request.get_json(force=True) or {}
    selected = body.get("selected_index")
    correct = body.get("correct_index")
    explanation = body.get("explanation", "")

    if selected is None or correct is None:
        return jsonify({"error": "selected_index and correct_index are required."}), 400

    is_correct = int(selected) == int(correct)
    return jsonify({
        "correct": is_correct,
        "explanation": explanation,
    })


@app.get("/api/config")
def api_config():
    """Expose which backends are available (masked keys)."""
    return jsonify({
        "backends": [
            {
                "id": "openrouter",
                "name": "OpenRouter (free models)",
                "available": bool(CONFIG.openrouter_api_key),
            },
            {
                "id": "gemini",
                "name": "Gemini",
                "available": bool(CONFIG.gemini_api_key),
            },
        ]
    })


if __name__ == "__main__":
    app.run(debug=True, port=5003)
