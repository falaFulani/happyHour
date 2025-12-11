from flask import Blueprint, jsonify

rounds_bp = Blueprint("rounds", __name__)


@rounds_bp.route("/rounds", methods=["GET"])
def list_rounds():
    """Placeholder endpoint for rounds."""
    return jsonify({"message": "Rounds endpoint not yet implemented"}), 501

