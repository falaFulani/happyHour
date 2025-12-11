from flask import Blueprint, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.route("/health", methods=["GET"])
def health_check():
    """Lightweight health endpoint."""
    return jsonify({"status": "ok"})

