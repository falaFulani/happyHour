from flask import Blueprint, jsonify, request
from extensions import db

from sqlalchemy import func, desc, asc

from models import Person, Village, Contribution, Round

from datetime import datetime
members_bp = Blueprint("members", __name__)


@members_bp.route("/members", methods=["GET"])
def list_members():
    """Return all members with their village info."""
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=20, type=int) or 20
    per_page = min(per_page, 100)

    paginated = (
        Person.query.outerjoin(Village, Person.village_id == Village.id)
        .add_columns(Village.name.label("village_name"))
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    results = []
    for person, village_name in paginated.items:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "village_name": village_name,
                "active": person.active,
            }
        )

    return jsonify(
        {
            "members": results,
            "pagination": {
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            },
        }
    )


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
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=20, type=int) or 20
    per_page = min(per_page, 5) 
    paginated = (
        Contribution.query.filter_by(person_id=member_id)
        .join(Round, Contribution.round_id == Round.id)
        .add_columns(Round.name.label("round_name"), Round.year.label("round_year"))
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    # items = (
    #     Contribution.query.filter_by(person_id=member_id)
    #     .join(Round, Contribution.round_id == Round.id)
    #     .add_columns(Round.name.label("round_name"), Round.year.label("round_year"))
    #     .all()
    # )

    results = []
    for contribution, round_name, round_year in paginated.items:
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
    village_name = person.village.name if person.village else None
    return jsonify(
        {
            "member": {
                "id": person.id,
                "name": person.name,
                "village_name": village_name,
                "active": person.active,
            },
            "contributions": results,
            "pagination": {
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            }
        }
    )

@members_bp.route("/members/<int:member_id>/total", methods=["GET"])
def get_member_total_contributions(member_id: int):
    """This returns the total contributions for a member"""
    # from sqlalchemy import func
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404
    
    total =(
        Contribution.query
        .with_entities(func.sum(Contribution.amount))
        .filter_by(person_id=member_id)
        .scalar()
    )
    village_name = person.village.name if person.village else None
    return jsonify(
        {
            "member":{
                "id": person.id,
                "name": person.name,
                "village_name": village_name,
                "active": person.active,
            },
            "total_contributions":float(total) 
            
        })

@members_bp.route("/members/totals", methods=["GET"])
def get_total_contributions():
    """This returns the total contributions for all members"""
    # from sqlalchemy import func 
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=20, type=int) or 20
    per_page = min(per_page, 100) 
    paginated = (
        Person.query
        .outerjoin(Contribution, Person.id == Contribution.person_id)
        .outerjoin(Village, Person.village_id == Village.id)
        .with_entities(
            Person.id,
            Person.name,
            Village.name.label("village_name"),
            Person.active,
            func.coalesce(func.sum(Contribution.amount), 0).label("total_contributions")
        )
        .group_by(Person.id, Village.name)
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    # rows = (
    #     Person.query
    #     .outerjoin(Contribution, Person.id == Contribution.person_id)
    #     .outerjoin(Village, Person.village_id == Village.id)
    #     .with_entities(
    #         Person.id,
    #         Person.name,
    #         Village.name.label("village_name"),
    #         Person.active,
    #         func.coalesce(func.sum(Contribution.amount), 0).label("total_contributions"),
    #     )
    #     .group_by(Person.id, Person.name, Village.name, Person.active)
    #     .all()
    # )

    members = []
    for person_id, name, village_name, active, total_contributions in paginated.items:
        members.append(
            {
                "id": person_id,
                "name": name,
                "village_name": village_name,
                "active": active,
                "total_contributions": float(total_contributions),
            }
        )

    return jsonify(
        {
            "members": members,
            "pagination": {
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            }
        }
    )

@members_bp.route("/members", methods=["POST"])
def create_member():
    """create new member"""
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    village_id = data.get("village_id")
    active = bool(data.get("active", True))

    if not name:
        return jsonify({"error": "Name is required"}), 400

    if village_id is None:
        return jsonify({"error": "village_id is required"}), 400

    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 400

    # Optional: prevent duplicate names within the same village
    existing = Person.query.filter_by(name=name, village_id=village_id).first()
    if existing:
        return jsonify({"error": "Member already exists in this village"}), 409

    new_member = Person(
        name=name,
        village_id=village_id,
        active=active,
    )
    try:
        db.session.add(new_member)
        db.session.commit()
        village_name = new_member.village.name if new_member.village else None

        return (
            jsonify(
                {
                    "id": new_member.id,
                    "name": new_member.name,
                    "village": village_name,
                    "active": new_member.active,
                }
            ),
            201,
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@members_bp.route("/members/by-village/<int:village_id>", methods=["GET"])
def get_members_by_village(village_id: int):
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404

    page = request.args.get ('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)
    active_only = request.args.get('active_only', 'false', type=str).lower() == 'true'
    query = Person.query.filter_by(village_id = village_id)
    if active_only:
        query = query.filter(Person.active == True)
    paginated = query.paginate(page=page, per_page=per_page, error_out =False)
    results = []
    for person in paginated.items: 
        results.append({
            "id": person.id,
            "name": person.name,
            "village": village.name,
            "active": person.active
        })
    return jsonify(
        {
            "village":{
                "id": village.id,
                "name": village.name
            },
            "members": results, 
            "pagination":{
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            }
        }
    )
@members_bp.route("/members/<int:member_id>/contribution/summary", methods= ["GET"])
def get_member_contribution_summary(member_id:int):
    """Get contributions summary grouped by round or year."""
    person = Person.query.get(member_id)
    if not person: 
        return jsonify({"error": "Member not found"}), 404
    group_by = request.args.get('group_by', 'round', type=str) # 'round or 'year' here works okay, note round is contriubtion times 

    if group_by == 'year':
        results = (
            Contribution.query
            .join(Round, Contribution.round_id == Round.id)
            .filter(Contribution.person_id == member_id)
            .with_entitites(
                Round.year,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count")
            )
            .group_by(Round.year)
            .order_by(Round.year)
            .all()
        )
        summary = [
            {
                "year": year, 
                "total_contributions": float(total),
                "contribution_count": count,
            }
            for year, total, count in results
        ]

    else: #grouping by round 
         results = (
            Contribution.query
            .join(Round, Contribution.round_id == Round.id)
            .filter(Contribution.person_id == member_id)
            .with_entities(
                Round.id,
                Round.name,
                Round.year,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count")
            )
            .group_by(Round.id, Round.name, Round.year)
            .order_by(Round.year, Round.name)
            .all()
        )
    summary = [
            {
                "round_id": round_id,
                "round_name": round_name,
                "year": year,
                "total_contributions": float(total),
                "contribution_count": count,
            }
            for round_id, round_name, year, total, count in results
        ]
    
    village_name = person.village.name if person.village else None
    
    return jsonify(
        {
            "member": {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            },
            "grouped_by": group_by,
            "summary": summary,
        }
    )
@members_bp.route("/members/<int:member_id>/activate", methods=["POST"])
def activate_member(member_id: int):
    """Reactivate an inactive member."""
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404
    
    person.active = True
    
    try:
        db.session.commit()
        village_name = person.village.name if person.village else None
        
        return jsonify(
            {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@members_bp.route("/members/inactive", methods=["GET"])
def get_inactive_members():
    """Get all inactive members."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)
    
    paginated = (
        Person.query
        .filter(Person.active == False)
        .outerjoin(Village, Person.village_id == Village.id)
        .add_columns(Village.name.label("village_name"))
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    
    results = []
    for person, village_name in paginated.items:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            }
        )
    
    return jsonify(
        {
            "members": results,
            "pagination": {
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            }
        }
    )
@members_bp.route("/members/top-contributors", methods=["GET"])
def get_top_contributors():
    """Get top contributing members."""
    from sqlalchemy import func
    
    limit = request.args.get('limit', 10, type=int)
    limit = min(limit, 100)
    
    village_id = request.args.get('village_id', type=int)
    
    query = (
        Person.query
        .join(Contribution, Person.id == Contribution.person_id)
        .outerjoin(Village, Person.village_id == Village.id)
        .with_entities(
            Person.id,
            Person.name,
            Village.name.label("village_name"),
            Person.active,
            func.sum(Contribution.amount).label("total_contributions"),
            func.count(Contribution.id).label("contribution_count")
        )
        .group_by(Person.id, Village.name)
    )
    
    # Filter by village if provided
    if village_id:
        query = query.filter(Person.village_id == village_id)
    
    results = query.order_by(desc("total_contributions")).limit(limit).all()
    
    top_contributors = []
    for rank, (person_id, name, village_name, active, total, count) in enumerate(results, 1):
        top_contributors.append(
            {
                "rank": rank,
                "id": person_id,
                "name": name,
                "village": village_name,
                "active": active,
                "total_contributions": float(total),
                "contribution_count": count,
            }
        )
    
    return jsonify({"top_contributors": top_contributors})

@members_bp.route("/members/<int:member_id>/stats", methods=["GET"])
def get_member_stats(member_id: int):
    """Get detailed statistics for a member."""
    from sqlalchemy import func
    
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404
    
    # Total contributions
    total = (
        Contribution.query
        .with_entities(func.sum(Contribution.amount))
        .filter_by(person_id=member_id)
        .scalar()
    ) or 0
    
    # Number of contributions
    count = Contribution.query.filter_by(person_id=member_id).count()
    
    # Average contribution
    avg = (
        Contribution.query
        .with_entities(func.avg(Contribution.amount))
        .filter_by(person_id=member_id)
        .scalar()
    ) or 0
    
    # Largest contribution
    max_contrib = (
        Contribution.query
        .with_entities(func.max(Contribution.amount))
        .filter_by(person_id=member_id)
        .scalar()
    ) or 0
    
    # Smallest contribution
    min_contrib = (
        Contribution.query
        .with_entities(func.min(Contribution.amount))
        .filter_by(person_id=member_id)
        .scalar()
    ) or 0
    
    # Last contribution date
    last_contribution = (
        Contribution.query
        .filter_by(person_id=member_id)
        .order_by(desc(Contribution.date))
        .first()
    )
    
    # Number of rounds participated
    rounds_count = len(person.rounds)
    
    village_name = person.village.name if person.village else None
    
    return jsonify(
        {
            "member": {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            },
            "statistics": {
                "total_contributions": float(total),
                "contribution_count": count,
                "average_contribution": float(avg),
                "largest_contribution": float(max_contrib),
                "smallest_contribution": float(min_contrib) if count > 0 else 0,
                "rounds_participated": rounds_count,
                "last_contribution_date": last_contribution.date.isoformat() if last_contribution and last_contribution.date else None,
            }
        }
    )
@members_bp.route("/members/search", methods=["GET"])
def search_members():
    """Search members by name or village."""
    query = request.args.get('q', '', type=str)
    village_id = request.args.get('village_id', type=int)
    active_only = request.args.get('active_only', 'true', type=str).lower() == 'true'
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)
    
    search_query = Person.query.outerjoin(Village, Person.village_id == Village.id)
    
    # Filter by search term
    if query:
        search_query = search_query.filter(
            Person.name.ilike(f'%{query}%')
        )
    
    # Filter by village
    if village_id:
        search_query = search_query.filter(Person.village_id == village_id)
    
    # Filter by active status
    if active_only:
        search_query = search_query.filter(Person.active == True)
    
    paginated = (
        search_query
        .add_columns(Village.name.label("village_name"))
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    
    results = []
    for person, village_name in paginated.items:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            }
        )
    
    return jsonify(
        {
            "members": results,
            "pagination": {
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            }
        }
    )


@members_bp.route("/members/<int:member_id>", methods=["DELETE"])
def delete_member(member_id: int):
    """Delete a member (soft delete by setting active=False)."""
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404
    
    # Soft delete
    person.active = False
    
    try:
        db.session.commit()
        return jsonify({"message": "Member deactivated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
@members_bp.route("/members/no-contributions", methods=["GET"])
def get_members_without_contributions():
    """Get members who have never made contributions."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    per_page = min(per_page, 100)
    
    # Members with no contributions
    subquery = db.session.query(Contribution.person_id).distinct()
    
    paginated = (
        Person.query
        .filter(~Person.id.in_(subquery))
        .outerjoin(Village, Person.village_id == Village.id)
        .add_columns(Village.name.label("village_name"))
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    
    results = []
    for person, village_name in paginated.items:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            }
        )
    
    return jsonify(
        {
            "members": results,
            "pagination": {
                "page": paginated.page,
                "per_page": paginated.per_page,
                "total": paginated.total,
                "pages": paginated.pages,
                "has_next": paginated.has_next,
                "has_prev": paginated.has_prev,
            }
        }
    )
@members_bp.route("/members/<int:member_id>/transfer", methods=["POST"])
def transfer_member(member_id: int):
    """Transfer a member to a different village."""
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404
    
    data = request.get_json(silent=True) or {}
    new_village_id = data.get('village_id')
    
    if new_village_id is None:
        return jsonify({"error": "village_id is required"}), 400
    
    new_village = Village.query.get(new_village_id)
    if not new_village:
        return jsonify({"error": "Village not found"}), 404
    
    old_village_name = person.village.name if person.village else None
    person.village_id = new_village_id
    
    try:
        db.session.commit()
        
        return jsonify({
            "message": "Member transferred successfully",
            "member": {
                "id": person.id,
                "name": person.name,
                "old_village": old_village_name,
                "new_village": new_village.name,
                "active": person.active,
            }
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
@members_bp.route("/members/report", methods=["GET"])
def get_members_report():
    """Get comprehensive report of all members with their contribution stats."""
    village_id = request.args.get('village_id', type=int)
    active_only = request.args.get('active_only', 'false', type=str).lower() == 'true'
    
    query = (
        Person.query
        .outerjoin(Contribution, Person.id == Contribution.person_id)
        .outerjoin(Village, Person.village_id == Village.id)
        .with_entities(
            Person.id,
            Person.name,
            Village.name.label("village_name"),
            Person.active,
            func.coalesce(func.sum(Contribution.amount), 0).label("total"),
            func.count(Contribution.id).label("count"),
            func.coalesce(func.avg(Contribution.amount), 0).label("avg"),
            func.max(Contribution.date).label("last_contribution_date")
        )
        .group_by(Person.id, Village.name)
    )
    
    if village_id:
        query = query.filter(Person.village_id == village_id)
    
    if active_only:
        query = query.filter(Person.active == True)
    
    results = query.order_by(desc("total")).all()
    
    report = []
    for person_id, name, village_name, active, total, count, avg, last_date in results:
        report.append(
            {
                "id": person_id,
                "name": name,
                "village": village_name,
                "active": active,
                "total_contributions": float(total),
                "contribution_count": count,
                "average_contribution": float(avg),
                "last_contribution_date": last_date.isoformat() if last_date else None,
            }
        )
    
    return jsonify({"report": report, "total_members": len(report)})
@members_bp.route("/members/bulk-activate", methods=["POST"])
def bulk_activate_members():
    """Activate multiple members at once."""
    data = request.get_json(silent=True) or {}
    member_ids = data.get('member_ids', [])
    
    if not member_ids:
        return jsonify({"error": "member_ids is required"}), 400
    
    try:
        updated = Person.query.filter(Person.id.in_(member_ids)).update(
            {Person.active: True}, synchronize_session=False
        )
        db.session.commit()
        
        return jsonify({
            "message": f"Successfully activated {updated} members",
            "updated_count": updated
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@members_bp.route("/members/bulk-deactivate", methods=["POST"])
def bulk_deactivate_members():
    """Deactivate multiple members at once."""
    data = request.get_json(silent=True) or {}
    member_ids = data.get('member_ids', [])
    
    if not member_ids:
        return jsonify({"error": "member_ids is required"}), 400
    
    try:
        updated = Person.query.filter(Person.id.in_(member_ids)).update(
            {Person.active: False}, synchronize_session=False
        )
        db.session.commit()
        
        return jsonify({
            "message": f"Successfully deactivated {updated} members",
            "updated_count": updated
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
@members_bp.route("/members/<int:member_id>", methods=["PUT"])
def update_member(member_id: int):
    """Update a member's information."""
    person = Person.query.get(member_id)
    if not person:
        return jsonify({"error": "Member not found"}), 404
    
    data = request.get_json(silent=True) or {}
    
    if 'name' in data:
        name = (data['name'] or "").strip()
        if not name:
            return jsonify({"error": "Name cannot be empty"}), 400
        person.name = name
    
    if 'village_id' in data:
        village_id = data['village_id']
        if village_id is not None:
            village = Village.query.get(village_id)
            if not village:
                return jsonify({"error": "Village not found"}), 404
        person.village_id = village_id
    
    if 'active' in data:
        person.active = bool(data['active'])
    
    try:
        db.session.commit()
        village_name = person.village.name if person.village else None
        
        return jsonify(
            {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
@members_bp.route("/members/recent-activity", methods=["GET"])
def get_recent_member_activity():
    """Get members with recent contributions."""
    days = request.args.get('days', 30, type=int)
    limit = request.args.get('limit', 20, type=int)
    limit = min(limit, 100)
    
    from datetime import timedelta
    cutoff_date = datetime.now() - timedelta(days=days)
    
    results = (
        Person.query
        .join(Contribution, Person.id == Contribution.person_id)
        .outerjoin(Village, Person.village_id == Village.id)
        .filter(Contribution.date >= cutoff_date)
        .with_entities(
            Person.id,
            Person.name,
            Village.name.label("village_name"),
            func.count(Contribution.id).label("recent_count"),
            func.sum(Contribution.amount).label("recent_total"),
            func.max(Contribution.date).label("last_contribution")
        )
        .group_by(Person.id, Village.name)
        .order_by(desc("last_contribution"))
        .limit(limit)
        .all()
    )
    
    activity = []
    for person_id, name, village_name, count, total, last_date in results:
        activity.append(
            {
                "id": person_id,
                "name": name,
                "village": village_name,
                "recent_contributions_count": count,
                "recent_contributions_total": float(total),
                "last_contribution_date": last_date.isoformat() if last_date else None,
            }
        )
    
    return jsonify({
        "recent_activity": activity,
        "days": days,
        "total_active_members": len(activity)
    })