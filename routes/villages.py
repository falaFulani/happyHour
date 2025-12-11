from flask import Blueprint, jsonify

from models import Village

villages_bp = Blueprint("villages", __name__)


@villages_bp.route("/villages", methods=["GET"])
def list_villages():
    """Return all villages."""
    villages = Village.query.all()
    results = []
    for village in villages:
        results.append(
            {
                "id": village.id,
                "name": village.name,
            }
        )

    return jsonify(results)

