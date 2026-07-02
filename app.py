"""Provenance Guard — Flask app.

Production layer: multi-signal detection, confidence scoring, transparency labels,
appeals workflow, rate limiting, and a structured audit log.
"""

import uuid

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

import audit_log
import labels
import scoring
import signal_a
import signal_b

load_dotenv()

app = Flask(__name__)
audit_log.init_db()

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri="memory://",
)


@app.route("/submit", methods=["POST"])
@limiter.limit("10 per minute;100 per day")
def submit():
    """Run the detection pipeline on a piece of text and return the attribution result."""
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    creator_id = (payload.get("creator_id") or "").strip()

    if not text:
        return jsonify({"error": "Field 'text' is required and must be non-empty."}), 400
    if not creator_id:
        return jsonify({"error": "Field 'creator_id' is required and must be non-empty."}), 400

    content_id = str(uuid.uuid4())

    # Multi-signal detection pipeline.
    signal_a_result = signal_a.analyze(text)
    signal_b_result = signal_b.analyze(text)

    # Combine both signals into a single verdict, combined score, and confidence.
    verdict = scoring.score(
        signal_a_result["ai_likelihood"], signal_b_result["ai_likelihood"]
    )
    attribution = verdict["result"]
    confidence = verdict["confidence"]

    # Transparency label — varies by verdict and confidence band (planning.md §2/§3).
    label = labels.generate_label(attribution, confidence)

    audit_log.record_decision(
        content_id=content_id,
        creator_id=creator_id,
        attribution=attribution,
        confidence=confidence,
        label=label,
        signals={
            "signal_a": signal_a_result,
            "signal_b": signal_b_result,
            "combined_score": verdict["combined_score"],
        },
    )

    return jsonify(
        {
            "content_id": content_id,
            "creator_id": creator_id,
            "attribution": attribution,
            "confidence": confidence,
            "combined_score": verdict["combined_score"],
            "label": label,
            "signal_a": signal_a_result,
            "signal_b": signal_b_result,
        }
    )


@app.route("/appeal", methods=["POST"])
def appeal():
    """Accept a creator's appeal, set the content 'under_review', and log it."""
    payload = request.get_json(silent=True) or {}
    content_id = (payload.get("content_id") or "").strip()
    creator_reasoning = (payload.get("creator_reasoning") or "").strip()

    if not content_id:
        return jsonify({"error": "Field 'content_id' is required."}), 400
    if not creator_reasoning:
        return jsonify({"error": "Field 'creator_reasoning' is required."}), 400

    decision = audit_log.record_appeal(content_id, creator_reasoning)
    if decision is None:
        return jsonify({"error": f"No submission found for content_id '{content_id}'."}), 404

    return jsonify(
        {
            "content_id": content_id,
            "status": "under_review",
            "message": "Appeal received. This content is now under review.",
        }
    )


@app.route("/log", methods=["GET"])
def log():
    """Return the most recent audit log entries as JSON."""
    return jsonify({"entries": audit_log.get_log()})


if __name__ == "__main__":
    app.run(debug=True, port=5001)
