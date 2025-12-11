from flask import Blueprint, jsonify

from models import Person, Village, Contribution, Round

members_bp = Blueprint("members", __name__)


@members_bp.route("/members", methods=["GET"])
def list_members():
    """Return all members with their village info."""
    people = (
        Person.query.outerjoin(Village, Person.village_id == Village.id)
        .add_columns(Village.name.label("village_name"))
        .all()
    )

    results = []
    for person, village_name in people:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "village_id": person.village_id,
                "village_name": village_name,
                "active": person.active,
            }
        )

    return jsonify(results)


@members_bp.route("/members/<int:member_id>", methods=["GET"])
def get_member(member_id: int):
    """Return a single member with village and rounds (via contributions)."""
    person = (
        Person.query.outerjoin(Village, Person.village_id == Village.id)
        .add_columns(Village.name.label("village_name"))
        .filter(Person.id == member_id)
        .first()
    )
    if not person:
        return jsonify({"error": "Member not found"}), 404

    person_obj, village_name = person

    rounds = [
        {"id": rnd.id, "name": rnd.name, "year": rnd.year, "village_id": rnd.village_id}
        for rnd in person_obj.rounds
    ]

    return jsonify(
        {
            "id": person_obj.id,
            "name": person_obj.name,
            "village_id": person_obj.village_id,
            "village_name": village_name,
            "active": person_obj.active,
            "rounds": rounds,
        }
    )


@members_bp.route("/members/<int:member_id>/contributions", methods=["GET"])
def get_member_contributions(member_id: int):
    """Return a member's contributions with round info."""
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404

    items = (
        Contribution.query.filter_by(person_id=member_id)
        .join(Round, Contribution.round_id == Round.id)
        .add_columns(Round.name.label("round_name"), Round.year.label("round_year"))
        .all()
    )

    results = []
    for contribution, round_name, round_year in items:
        results.append(
            {
                "id": contribution.id,
                "amount": contribution.amount,
                "date": contribution.date.isoformat() if contribution.date else None,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
            }
        )

    return jsonify(
        {
            "member": {
                "id": person.id,
                "name": person.name,
                "village_id": person.village_id,
                "active": person.active,
            },
            "contributions": results,
        }
    )

