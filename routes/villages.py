from flask import Blueprint, jsonify, request
from extensions import db
from sqlalchemy import func, desc, case
from models import Village, Person, Contribution, Round
from datetime import datetime

villages_bp = Blueprint("villages", __name__)


@villages_bp.route("/villages", methods=["GET"])
def list_villages():
    """Get all villages with pagination."""
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=20, type=int) or 20
    per_page = min(per_page, 100)
    
    paginated = Village.query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for village in paginated.items:
        # Count members in each village
        member_count = Person.query.filter_by(village_id=village.id).count()
        active_member_count = Person.query.filter_by(
            village_id=village.id, active=True
        ).count()
        
        results.append(
            {
                "id": village.id,
                "name": village.name,
                "member_count": member_count,
                "active_member_count": active_member_count,
            }
        )
    
    return jsonify(
        {
            "villages": results,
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


@villages_bp.route("/villages/<int:village_id>", methods=["GET"])
def get_village(village_id: int):
    """Get a single village with detailed information."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    # Get member counts
    total_members = Person.query.filter_by(village_id=village_id).count()
    active_members = Person.query.filter_by(
        village_id=village_id, active=True
    ).count()
    
    # Get total contributions from this village
    total_contributions = (
        db.session.query(func.sum(Contribution.amount))
        .join(Person, Contribution.person_id == Person.id)
        .filter(Person.village_id == village_id)
        .scalar()
    ) or 0
    
    # Get rounds associated with this village
    rounds = Round.query.filter_by(village_id=village_id).all()
    rounds_data = [
        {
            "id": rnd.id,
            "name": rnd.name,
            "year": rnd.year,
        }
        for rnd in rounds
    ]
    
    return jsonify(
        {
            "id": village.id,
            "name": village.name,
            "member_count": total_members,
            "active_member_count": active_members,
            "inactive_member_count": total_members - active_members,
            "total_contributions": float(total_contributions),
            "rounds": rounds_data,
        }
    )


@villages_bp.route("/villages", methods=["POST"])
def create_village():
    """Create a new village."""
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    
    if not name:
        return jsonify({"error": "Name is required"}), 400
    
    # Check if village with same name already exists
    existing = Village.query.filter_by(name=name).first()
    if existing:
        return jsonify({"error": "Village with this name already exists"}), 409
    
    new_village = Village(name=name)
    
    try:
        db.session.add(new_village)
        db.session.commit()
        
        return (
            jsonify(
                {
                    "id": new_village.id,
                    "name": new_village.name,
                    "member_count": 0,
                    "active_member_count": 0,
                }
            ),
            201,
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@villages_bp.route("/villages/<int:village_id>", methods=["PUT"])
def update_village(village_id: int):
    """Update a village's information."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    data = request.get_json(silent=True) or {}
    
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            return jsonify({"error": "Name cannot be empty"}), 400
        
        # Check if another village has this name
        existing = Village.query.filter(
            Village.name == name, Village.id != village_id
        ).first()
        if existing:
            return jsonify({"error": "Village with this name already exists"}), 409
        
        village.name = name
    
    try:
        db.session.commit()
        
        member_count = Person.query.filter_by(village_id=village_id).count()
        active_member_count = Person.query.filter_by(
            village_id=village_id, active=True
        ).count()
        
        return jsonify(
            {
                "id": village.id,
                "name": village.name,
                "member_count": member_count,
                "active_member_count": active_member_count,
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@villages_bp.route("/villages/<int:village_id>", methods=["DELETE"])
def delete_village(village_id: int):
    """Delete a village (only if it has no members)."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    # Check if village has any members
    member_count = Person.query.filter_by(village_id=village_id).count()
    if member_count > 0:
        return jsonify(
            {
                "error": f"Cannot delete village with {member_count} members. "
                "Please transfer or remove members first."
            }
        ), 400
    
    # Check if village has any rounds
    round_count = Round.query.filter_by(village_id=village_id).count()
    if round_count > 0:
        return jsonify(
            {
                "error": f"Cannot delete village with {round_count} rounds. "
                "Please remove rounds first."
            }
        ), 400
    
    try:
        db.session.delete(village)
        db.session.commit()
        return jsonify({"message": "Village deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@villages_bp.route("/villages/<int:village_id>/members", methods=["GET"])
def get_village_members(village_id: int):
    """Get all members from a specific village."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    active_only = request.args.get("active_only", "false", type=str).lower() == "true"
    
    query = Person.query.filter_by(village_id=village_id)
    
    if active_only:
        query = query.filter(Person.active == True)
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for person in paginated.items:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "active": person.active,
            }
        )
    
    return jsonify(
        {
            "village": {"id": village.id, "name": village.name},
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


@villages_bp.route("/villages/<int:village_id>/stats", methods=["GET"])
def get_village_stats(village_id: int):
    """Get detailed statistics for a village."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    # Member statistics
    total_members = Person.query.filter_by(village_id=village_id).count()
    active_members = Person.query.filter_by(village_id=village_id, active=True).count()
    
    # Contribution statistics
    contribution_stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.avg(Contribution.amount).label("average"),
            func.max(Contribution.amount).label("max"),
            func.min(Contribution.amount).label("min"),
        )
        .join(Person, Contribution.person_id == Person.id)
        .filter(Person.village_id == village_id)
        .first()
    )
    
    total = contribution_stats.total or 0
    count = contribution_stats.count or 0
    average = contribution_stats.average or 0
    max_contrib = contribution_stats.max or 0
    min_contrib = contribution_stats.min or 0
    
    # Top contributors from this village
    top_contributors = (
        Person.query.join(Contribution, Person.id == Contribution.person_id)
        .filter(Person.village_id == village_id)
        .with_entities(
            Person.id,
            Person.name,
            func.sum(Contribution.amount).label("total_contributions"),
        )
        .group_by(Person.id, Person.name)
        .order_by(desc("total_contributions"))
        .limit(5)
        .all()
    )
    
    top_contributors_data = [
        {
            "id": person_id,
            "name": name,
            "total_contributions": float(total_contrib),
        }
        for person_id, name, total_contrib in top_contributors
    ]
    
    # Number of rounds
    rounds_count = Round.query.filter_by(village_id=village_id).count()
    
    return jsonify(
        {
            "village": {"id": village.id, "name": village.name},
            "statistics": {
                "total_members": total_members,
                "active_members": active_members,
                "inactive_members": total_members - active_members,
                "total_contributions": float(total),
                "contribution_count": count,
                "average_contribution": float(average),
                "largest_contribution": float(max_contrib),
                "smallest_contribution": float(min_contrib) if count > 0 else 0,
                "rounds_count": rounds_count,
                "top_contributors": top_contributors_data,
            },
        }
    )


@villages_bp.route("/villages/<int:village_id>/contributions", methods=["GET"])
def get_village_contributions(village_id: int):
    """Get all contributions from members of a specific village."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    
    paginated = (
        Contribution.query.join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .filter(Person.village_id == village_id)
        .add_columns(
            Person.name.label("person_name"),
            Round.name.label("round_name"),
            Round.year.label("round_year"),
        )
        .order_by(desc(Contribution.date))
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    
    results = []
    for contribution, person_name, round_name, round_year in paginated.items:
        results.append(
            {
                "id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
            }
        )
    
    return jsonify(
        {
            "village": {"id": village.id, "name": village.name},
            "contributions": results,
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


@villages_bp.route("/villages/<int:village_id>/contributions/summary", methods=["GET"])
def get_village_contributions_summary(village_id: int):
    """Get contribution summary for a village grouped by year or round."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    group_by = request.args.get("group_by", "year", type=str)  # 'year' or 'round'
    
    if group_by == "year":
        results = (
            db.session.query(
                Round.year,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .join(Contribution, Round.id == Contribution.round_id)
            .join(Person, Contribution.person_id == Person.id)
            .filter(Person.village_id == village_id)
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
    else:  # group by round
        results = (
            db.session.query(
                Round.id,
                Round.name,
                Round.year,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .join(Contribution, Round.id == Contribution.round_id)
            .join(Person, Contribution.person_id == Person.id)
            .filter(Person.village_id == village_id)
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
    
    return jsonify(
        {
            "village": {"id": village.id, "name": village.name},
            "grouped_by": group_by,
            "summary": summary,
        }
    )


@villages_bp.route("/villages/search", methods=["GET"])
def search_villages():
    """Search villages by name."""
    query = request.args.get("q", "", type=str).strip()
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    
    search_query = Village.query
    
    if query:
        search_query = search_query.filter(Village.name.ilike(f"%{query}%"))
    
    paginated = search_query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for village in paginated.items:
        member_count = Person.query.filter_by(village_id=village.id).count()
        active_member_count = Person.query.filter_by(
            village_id=village.id, active=True
        ).count()
        
        results.append(
            {
                "id": village.id,
                "name": village.name,
                "member_count": member_count,
                "active_member_count": active_member_count,
            }
        )
    
    return jsonify(
        {
            "villages": results,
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


@villages_bp.route("/villages/top-contributing", methods=["GET"])
def get_top_contributing_villages():
    """Get villages ranked by total contributions."""
    limit = request.args.get("limit", 10, type=int)
    limit = min(limit, 100)
    
    results = (
        db.session.query(
            Village.id,
            Village.name,
            func.sum(Contribution.amount).label("total_contributions"),
            func.count(Contribution.id).label("contribution_count"),
            func.count(func.distinct(Person.id)).label("member_count"),
        )
        .join(Person, Village.id == Person.village_id)
        .join(Contribution, Person.id == Contribution.person_id)
        .group_by(Village.id, Village.name)
        .order_by(desc("total_contributions"))
        .limit(limit)
        .all()
    )
    
    top_villages = []
    for rank, (village_id, name, total, count, members) in enumerate(results, 1):
        top_villages.append(
            {
                "rank": rank,
                "id": village_id,
                "name": name,
                "total_contributions": float(total),
                "contribution_count": count,
                "contributing_members": members,
            }
        )
    
    return jsonify({"top_villages": top_villages})


@villages_bp.route("/villages/<int:village_id>/rounds", methods=["GET"])
def get_village_rounds(village_id: int):
    """Get all rounds associated with a village."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    
    paginated = Round.query.filter_by(village_id=village_id).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    results = []
    for rnd in paginated.items:
        # Get contribution stats for this round
        round_stats = (
            db.session.query(
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .filter(Contribution.round_id == rnd.id)
            .first()
        )
        
        results.append(
            {
                "id": rnd.id,
                "name": rnd.name,
                "year": rnd.year,
                "total_contributions": float(round_stats.total or 0),
                "contribution_count": round_stats.count or 0,
            }
        )
    
    return jsonify(
        {
            "village": {"id": village.id, "name": village.name},
            "rounds": results,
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


@villages_bp.route("/villages/report", methods=["GET"])
def get_villages_report():
    """Get comprehensive report of all villages."""
    results = (
        db.session.query(
            Village.id,
            Village.name,
            func.count(func.distinct(Person.id)).label("total_members"),
            func.sum(
                case((Person.active == True, 1), else_=0)
            ).label("active_members"),
            func.coalesce(func.sum(Contribution.amount), 0).label("total_contributions"),
            func.count(Contribution.id).label("contribution_count"),
        )
        .outerjoin(Person, Village.id == Person.village_id)
        .outerjoin(Contribution, Person.id == Contribution.person_id)
        .group_by(Village.id, Village.name)
        .order_by(Village.name)
        .all()
    )
    
    report = []
    for village_id, name, total_members, active_members, total, count in results:
        report.append(
            {
                "id": village_id,
                "name": name,
                "total_members": total_members or 0,
                "active_members": active_members or 0,
                "inactive_members": (total_members or 0) - (active_members or 0),
                "total_contributions": float(total),
                "contribution_count": count or 0,
                "average_per_member": (
                    float(total) / total_members if total_members > 0 else 0
                ),
            }
        )
    
    return jsonify({"report": report, "total_villages": len(report)})


@villages_bp.route("/villages/<int:village_id>/comparison", methods=["GET"])
def compare_village(village_id: int):
    """Compare a village's performance against overall averages."""
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    # Village stats
    village_stats = (
        db.session.query(
            func.count(func.distinct(Person.id)).label("members"),
            func.coalesce(func.sum(Contribution.amount), 0).label("total"),
            func.count(Contribution.id).label("count"),
        )
        .outerjoin(Person, Village.id == Person.village_id)
        .outerjoin(Contribution, Person.id == Contribution.person_id)
        .filter(Village.id == village_id)
        .first()
    )
    
    # Overall stats
    overall_stats = (
        db.session.query(
            func.count(func.distinct(Person.id)).label("members"),
            func.coalesce(func.sum(Contribution.amount), 0).label("total"),
            func.count(Contribution.id).label("count"),
        )
        .outerjoin(Contribution, Person.id == Contribution.person_id)
        .first()
    )
    
    village_members = village_stats.members or 0
    village_total = float(village_stats.total or 0)
    village_count = village_stats.count or 0
    
    overall_members = overall_stats.members or 1
    overall_total = float(overall_stats.total or 0)
    overall_count = overall_stats.count or 1
    
    return jsonify(
        {
            "village": {
                "id": village.id,
                "name": village.name,
                "total_members": village_members,
                "total_contributions": village_total,
                "contribution_count": village_count,
                "average_per_member": village_total / village_members if village_members > 0 else 0,
            },
            "overall": {
                "total_members": overall_members,
                "total_contributions": overall_total,
                "contribution_count": overall_count,
                "average_per_member": overall_total / overall_members,
            },
            "comparison": {
                "member_percentage": (village_members / overall_members * 100) if overall_members > 0 else 0,
                "contribution_percentage": (village_total / overall_total * 100) if overall_total > 0 else 0,
                "performance_index": (
                    (village_total / village_members) / (overall_total / overall_members) * 100
                    if village_members > 0 and overall_members > 0 and overall_total > 0
                    else 0
                ),
            },
        }
    )

