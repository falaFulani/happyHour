from datetime import date, datetime

from flask import Blueprint, jsonify, request

from extensions import db
from models import Contribution, Person, Round

contributions_bp = Blueprint("contributions", __name__)


def _parse_date(value):
    if value in (None, "", False):
        return date.today()
    try:
        return datetime.fromisoformat(str(value)).date()
    except (ValueError, TypeError):
        return None


@contributions_bp.route("/contributions", methods=["GET"])
def list_contributions():
    """List contributions with person and round info."""
    items = (
        Contribution.query.join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .add_columns(Person.name.label("person_name"), Round.name.label("round_name"), Round.year.label("round_year"))
        .all()
    )
    results = []
    for contribution, person_name, round_name, round_year in items:
        results.append(
            {
                "id": contribution.id,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
                "amount": contribution.amount,
                "date": contribution.date.isoformat() if contribution.date else None,
            }
        )
    return jsonify(results)


@contributions_bp.route("/contributions", methods=["POST"])
def create_contribution():
    """Create a single contribution."""
    payload = request.get_json(force=True, silent=True) or {}
    person_id = payload.get("person_id")
    round_id = payload.get("round_id")
    amount = payload.get("amount")
    contrib_date = _parse_date(payload.get("date"))

    if person_id is None or round_id is None or amount is None:
        return jsonify({"error": "person_id, round_id, and amount are required"}), 400

    try:
        amount_val = float(amount)
    except (TypeError, ValueError):
        return jsonify({"error": "amount must be numeric"}), 400

    if amount_val <= 0:
        return jsonify({"error": "amount must be greater than zero"}), 400

    if contrib_date is None:
        return jsonify({"error": "date must be ISO-8601 (YYYY-MM-DD)"}), 400

    person = Person.query.get(person_id)
    round_obj = Round.query.get(round_id)
    if not person:
        return jsonify({"error": "person not found"}), 404
    if not round_obj:
        return jsonify({"error": "round not found"}), 404

    contribution = Contribution(
        person_id=person_id,
        round_id=round_id,
        amount=amount_val,
        date=contrib_date,
    )
    db.session.add(contribution)
    db.session.commit()

    return jsonify({"id": contribution.id}), 201


@contributions_bp.route("/contributions/bulk", methods=["POST"])
def create_contributions_bulk():
    """Create multiple contributions; returns successes and errors."""
    payload = request.get_json(force=True, silent=True) or {}
    items = payload.get("items") or []
    results = []

    for entry in items:
        person_id = entry.get("person_id")
        round_id = entry.get("round_id")
        amount = entry.get("amount")
        contrib_date = _parse_date(entry.get("date"))

        if person_id is None or round_id is None or amount is None:
            results.append({"ok": False, "error": "person_id, round_id, amount required", "item": entry})
            continue
        try:
            amount_val = float(amount)
        except (TypeError, ValueError):
            results.append({"ok": False, "error": "amount must be numeric", "item": entry})
            continue
        if amount_val <= 0:
            results.append({"ok": False, "error": "amount must be greater than zero", "item": entry})
            continue
        if contrib_date is None:
            results.append({"ok": False, "error": "date must be ISO-8601 (YYYY-MM-DD)", "item": entry})
            continue

        person = Person.query.get(person_id)
        round_obj = Round.query.get(round_id)
        if not person or not round_obj:
            results.append({"ok": False, "error": "person or round not found", "item": entry})
            continue

        contribution = Contribution(
            person_id=person_id,
            round_id=round_id,
            amount=amount_val,
            date=contrib_date,
        )
        db.session.add(contribution)
        db.session.flush()
        results.append({"ok": True, "id": contribution.id})

    db.session.commit()
    return jsonify(results), 207  # Multi-Status-style response


@contributions_bp.route("/contributions/<int:contribution_id>", methods=["PUT"])
def update_contribution(contribution_id: int):
    """Update a contribution's amount/date/round/person."""
    contribution = Contribution.query.get(contribution_id)
    if not contribution:
        return jsonify({"error": "Contribution not found"}), 404

    payload = request.get_json(force=True, silent=True) or {}

    if "amount" in payload:
        try:
            amount_val = float(payload["amount"])
        except (TypeError, ValueError):
            return jsonify({"error": "amount must be numeric"}), 400
        if amount_val <= 0:
            return jsonify({"error": "amount must be greater than zero"}), 400
        contribution.amount = amount_val

    if "date" in payload:
        parsed = _parse_date(payload["date"])
        if parsed is None:
            return jsonify({"error": "date must be ISO-8601 (YYYY-MM-DD)"}), 400
        contribution.date = parsed

    if "person_id" in payload:
        person = Person.query.get(payload["person_id"])
        if not person:
            return jsonify({"error": "person not found"}), 404
        contribution.person_id = payload["person_id"]

    if "round_id" in payload:
        round_obj = Round.query.get(payload["round_id"])
        if not round_obj:
            return jsonify({"error": "round not found"}), 404
        contribution.round_id = payload["round_id"]

    db.session.commit()
    return jsonify({"id": contribution.id})

