from flask import Blueprint, jsonify, request
from extensions import db
from sqlalchemy import func, desc, asc, and_
from models import Round, Village, Person, Contribution
from datetime import datetime

rounds_bp = Blueprint("rounds", __name__)


@rounds_bp.route("/rounds", methods=["GET"])
def list_rounds():
    """Get all rounds with pagination and filters."""
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=20, type=int) or 20
    per_page = min(per_page, 100)
    
    # Filters
    village_id = request.args.get("village_id", type=int)
    year = request.args.get("year", type=int)
    sort_by = request.args.get("sort_by", "year", type=str)  # year, name
    order = request.args.get("order", "desc", type=str)  # asc, desc
    
    query = Round.query.outerjoin(Village, Round.village_id == Village.id)
    
    # Apply filters
    if village_id:
        query = query.filter(Round.village_id == village_id)
    
    if year:
        query = query.filter(Round.year == year)
    
    # Apply sorting
    if sort_by == "name":
        sort_column = Round.name
    else:
        sort_column = Round.year
    
    if order == "asc":
        query = query.order_by(asc(sort_column), asc(Round.name))
    else:
        query = query.order_by(desc(sort_column), asc(Round.name))
    
    query = query.add_columns(Village.name.label("village_name"))
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for round_obj, village_name in paginated.items:
        # Get stats for each round
        round_stats = (
            db.session.query(
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
                func.count(func.distinct(Contribution.person_id)).label("contributors"),
            )
            .filter(Contribution.round_id == round_obj.id)
            .first()
        )
        
        results.append(
            {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village_id": round_obj.village_id,
                "village": village_name,
                "total_contributions": float(round_stats.total or 0),
                "contribution_count": round_stats.count or 0,
                "contributors": round_stats.contributors or 0,
            }
        )
    
    return jsonify(
        {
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


@rounds_bp.route("/rounds/<int:round_id>", methods=["GET"])
def get_round(round_id: int):
    """Get a single round with detailed information."""
    result = (
        Round.query
        .outerjoin(Village, Round.village_id == Village.id)
        .filter(Round.id == round_id)
        .add_columns(Village.name.label("village_name"))
        .first()
    )
    
    if not result:
        return jsonify({"error": "Round not found"}), 404
    
    round_obj, village_name = result
    
    # Get contribution statistics
    stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.avg(Contribution.amount).label("average"),
            func.max(Contribution.amount).label("max"),
            func.min(Contribution.amount).label("min"),
            func.count(func.distinct(Contribution.person_id)).label("contributors"),
        )
        .filter(Contribution.round_id == round_id)
        .first()
    )
    
    # Get top contributors for this round
    top_contributors = (
        Person.query
        .join(Contribution, Person.id == Contribution.person_id)
        .filter(Contribution.round_id == round_id)
        .with_entities(
            Person.id,
            Person.name,
            func.sum(Contribution.amount).label("total"),
        )
        .group_by(Person.id, Person.name)
        .order_by(desc("total"))
        .limit(5)
        .all()
    )
    
    top_contributors_data = [
        {
            "id": person_id,
            "name": name,
            "total": float(total),
        }
        for person_id, name, total in top_contributors
    ]
    
    return jsonify(
        {
            "id": round_obj.id,
            "name": round_obj.name,
            "year": round_obj.year,
            "village_id": round_obj.village_id,
            "village": village_name,
            "statistics": {
                "total_contributions": float(stats.total or 0),
                "contribution_count": stats.count or 0,
                "average_contribution": float(stats.average or 0),
                "largest_contribution": float(stats.max or 0),
                "smallest_contribution": float(stats.min or 0) if stats.count > 0 else 0,
                "unique_contributors": stats.contributors or 0,
            },
            "top_contributors": top_contributors_data,
        }
    )


@rounds_bp.route("/rounds", methods=["POST"])
def create_round():
    """Create a new round."""
    data = request.get_json(silent=True) or {}
    
    name = (data.get("name") or "").strip()
    year = data.get("year")
    village_id = data.get("village_id")
    
    # Validation
    if not name:
        return jsonify({"error": "Name is required"}), 400
    
    if not year:
        return jsonify({"error": "Year is required"}), 400
    
    try:
        year = int(year)
        if year < 1900 or year > 2100:
            return jsonify({"error": "Year must be between 1900 and 2100"}), 400
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid year"}), 400
    
    if not village_id:
        return jsonify({"error": "village_id is required"}), 400
    
    # Check if village exists
    village = Village.query.get(village_id)
    if not village:
        return jsonify({"error": "Village not found"}), 404
    
    # Check for duplicate round (same name and year in same village)
    existing = Round.query.filter_by(
        name=name, year=year, village_id=village_id
    ).first()
    if existing:
        return jsonify(
            {"error": "Round with this name and year already exists in this village"}
        ), 409
    
    new_round = Round(
        name=name,
        year=year,
        village_id=village_id,
    )
    
    try:
        db.session.add(new_round)
        db.session.commit()
        
        return (
            jsonify(
                {
                    "id": new_round.id,
                    "name": new_round.name,
                    "year": new_round.year,
                    "village_id": new_round.village_id,
                    "village": village.name,
                    "total_contributions": 0,
                    "contribution_count": 0,
                }
            ),
            201,
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@rounds_bp.route("/rounds/<int:round_id>", methods=["PUT"])
def update_round(round_id: int):
    """Update a round."""
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    data = request.get_json(silent=True) or {}
    
    if "name" in data:
        name = (data["name"] or "").strip()
        if not name:
            return jsonify({"error": "Name cannot be empty"}), 400
        round_obj.name = name
    
    if "year" in data:
        try:
            year = int(data["year"])
            if year < 1900 or year > 2100:
                return jsonify({"error": "Year must be between 1900 and 2100"}), 400
            round_obj.year = year
        except (ValueError, TypeError):
            return jsonify({"error": "Invalid year"}), 400
    
    if "village_id" in data:
        village = Village.query.get(data["village_id"])
        if not village:
            return jsonify({"error": "Village not found"}), 404
        round_obj.village_id = data["village_id"]
    
    # Check for duplicate after update
    existing = Round.query.filter(
        Round.name == round_obj.name,
        Round.year == round_obj.year,
        Round.village_id == round_obj.village_id,
        Round.id != round_id,
    ).first()
    if existing:
        return jsonify(
            {"error": "Round with this name and year already exists in this village"}
        ), 409
    
    try:
        db.session.commit()
        
        village = Village.query.get(round_obj.village_id)
        village_name = village.name if village else None
        
        return jsonify(
            {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village_id": round_obj.village_id,
                "village": village_name,
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@rounds_bp.route("/rounds/<int:round_id>", methods=["DELETE"])
def delete_round(round_id: int):
    """Delete a round (only if it has no contributions)."""
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    # Check if round has any contributions
    contribution_count = Contribution.query.filter_by(round_id=round_id).count()
    if contribution_count > 0:
        return jsonify(
            {
                "error": f"Cannot delete round with {contribution_count} contributions. "
                "Please delete contributions first."
            }
        ), 400
    
    try:
        db.session.delete(round_obj)
        db.session.commit()
        return jsonify({"message": "Round deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@rounds_bp.route("/rounds/<int:round_id>/contributions", methods=["GET"])
def get_round_contributions(round_id: int):
    """Get all contributions for a specific round."""
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    sort_by = request.args.get("sort_by", "date", type=str)  # date, amount, name
    order = request.args.get("order", "desc", type=str)
    
    query = (
        Contribution.query
        .filter_by(round_id=round_id)
        .join(Person, Contribution.person_id == Person.id)
        .outerjoin(Village, Person.village_id == Village.id)
    )
    
    # Apply sorting
    if sort_by == "amount":
        sort_column = Contribution.amount
    elif sort_by == "name":
        sort_column = Person.name
    else:
        sort_column = Contribution.date
    
    if order == "asc":
        query = query.order_by(asc(sort_column))
    else:
        query = query.order_by(desc(sort_column))
    
    query = query.add_columns(
        Person.name.label("person_name"),
        Village.name.label("village_name"),
    )
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for contribution, person_name, village_name in paginated.items:
        results.append(
            {
                "id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "village": village_name,
            }
        )
    
    village = Village.query.get(round_obj.village_id)
    
    return jsonify(
        {
            "round": {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village": village.name if village else None,
            },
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


@rounds_bp.route("/rounds/<int:round_id>/stats", methods=["GET"])
def get_round_stats(round_id: int):
    """Get detailed statistics for a round."""
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    # Overall stats
    stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.avg(Contribution.amount).label("average"),
            func.max(Contribution.amount).label("max"),
            func.min(Contribution.amount).label("min"),
            func.count(func.distinct(Contribution.person_id)).label("contributors"),
        )
        .filter(Contribution.round_id == round_id)
        .first()
    )
    
    # Top contributors
    top_contributors = (
        Person.query
        .join(Contribution, Person.id == Contribution.person_id)
        .outerjoin(Village, Person.village_id == Village.id)
        .filter(Contribution.round_id == round_id)
        .with_entities(
            Person.id,
            Person.name,
            Village.name.label("village_name"),
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
        )
        .group_by(Person.id, Person.name, Village.name)
        .order_by(desc("total"))
        .limit(10)
        .all()
    )
    
    top_contributors_data = [
        {
            "rank": rank,
            "id": person_id,
            "name": name,
            "village": village_name,
            "total": float(total),
            "contribution_count": count,
        }
        for rank, (person_id, name, village_name, total, count) in enumerate(
            top_contributors, 1
        )
    ]
    
    # Contributions by village
    by_village = (
        db.session.query(
            Village.id,
            Village.name,
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.count(func.distinct(Person.id)).label("contributors"),
        )
        .join(Person, Village.id == Person.village_id)
        .join(Contribution, Person.id == Contribution.person_id)
        .filter(Contribution.round_id == round_id)
        .group_by(Village.id, Village.name)
        .order_by(desc("total"))
        .all()
    )
    
    village_breakdown = [
        {
            "village_id": village_id,
            "village_name": village_name,
            "total": float(total),
            "count": count,
            "contributors": contributors,
        }
        for village_id, village_name, total, count, contributors in by_village
    ]
    
    village = Village.query.get(round_obj.village_id)
    
    return jsonify(
        {
            "round": {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village": village.name if village else None,
            },
            "statistics": {
                "total_contributions": float(stats.total or 0),
                "contribution_count": stats.count or 0,
                "average_contribution": float(stats.average or 0),
                "largest_contribution": float(stats.max or 0),
                "smallest_contribution": float(stats.min or 0) if stats.count > 0 else 0,
                "unique_contributors": stats.contributors or 0,
            },
            "top_contributors": top_contributors_data,
            "by_village": village_breakdown,
        }
    )


@rounds_bp.route("/rounds/<int:round_id>/participants", methods=["GET"])
def get_round_participants(round_id: int):
    """Get all participants (members) who contributed to this round."""
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    
    # Get distinct participants with their contribution totals
    subquery = (
        db.session.query(
            Contribution.person_id,
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
        )
        .filter(Contribution.round_id == round_id)
        .group_by(Contribution.person_id)
        .subquery()
    )
    
    query = (
        Person.query
        .join(subquery, Person.id == subquery.c.person_id)
        .outerjoin(Village, Person.village_id == Village.id)
        .add_columns(
            Village.name.label("village_name"),
            subquery.c.total,
            subquery.c.count,
        )
        .order_by(desc(subquery.c.total))
    )
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for person, village_name, total, count in paginated.items:
        results.append(
            {
                "id": person.id,
                "name": person.name,
                "village": village_name,
                "active": person.active,
                "total_contributed": float(total),
                "contribution_count": count,
            }
        )
    
    village = Village.query.get(round_obj.village_id)
    
    return jsonify(
        {
            "round": {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village": village.name if village else None,
            },
            "participants": results,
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


@rounds_bp.route("/rounds/by-year/<int:year>", methods=["GET"])
def get_rounds_by_year(year: int):
    """Get all rounds for a specific year."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    village_id = request.args.get("village_id", type=int)
    
    query = Round.query.filter_by(year=year).outerjoin(
        Village, Round.village_id == Village.id
    )
    
    if village_id:
        query = query.filter(Round.village_id == village_id)
    
    query = query.add_columns(Village.name.label("village_name"))
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for round_obj, village_name in paginated.items:
        # Get stats
        stats = (
            db.session.query(
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .filter(Contribution.round_id == round_obj.id)
            .first()
        )
        
        results.append(
            {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village_id": round_obj.village_id,
                "village": village_name,
                "total_contributions": float(stats.total or 0),
                "contribution_count": stats.count or 0,
            }
        )
    
    return jsonify(
        {
            "year": year,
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


@rounds_bp.route("/rounds/search", methods=["GET"])
def search_rounds():
    """Search rounds by name."""
    query_text = request.args.get("q", "", type=str).strip()
    year = request.args.get("year", type=int)
    village_id = request.args.get("village_id", type=int)
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    per_page = min(per_page, 100)
    
    query = Round.query.outerjoin(Village, Round.village_id == Village.id)
    
    if query_text:
        query = query.filter(Round.name.ilike(f"%{query_text}%"))
    
    if year:
        query = query.filter(Round.year == year)
    
    if village_id:
        query = query.filter(Round.village_id == village_id)
    
    query = query.add_columns(Village.name.label("village_name"))
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for round_obj, village_name in paginated.items:
        stats = (
            db.session.query(
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .filter(Contribution.round_id == round_obj.id)
            .first()
        )
        
        results.append(
            {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village_id": round_obj.village_id,
                "village": village_name,
                "total_contributions": float(stats.total or 0),
                "contribution_count": stats.count or 0,
            }
        )
    
    return jsonify(
        {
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


@rounds_bp.route("/rounds/top-performing", methods=["GET"])
def get_top_performing_rounds():
    """Get top performing rounds by total contributions."""
    limit = request.args.get("limit", 10, type=int)
    limit = min(limit, 100)
    year = request.args.get("year", type=int)
    village_id = request.args.get("village_id", type=int)
    
    query = (
        db.session.query(
            Round.id,
            Round.name,
            Round.year,
            Village.id.label("village_id"),
            Village.name.label("village_name"),
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.count(func.distinct(Contribution.person_id)).label("contributors"),
        )
        .join(Contribution, Round.id == Contribution.round_id)
        .outerjoin(Village, Round.village_id == Village.id)
        .group_by(Round.id, Round.name, Round.year, Village.id, Village.name)
    )
    
    if year:
        query = query.filter(Round.year == year)
    
    if village_id:
        query = query.filter(Round.village_id == village_id)
    
    results = query.order_by(desc("total")).limit(limit).all()
    
    top_rounds = []
    for rank, (
        round_id,
        name,
        year,
        v_id,
        village_name,
        total,
        count,
        contributors,
    ) in enumerate(results, 1):
        top_rounds.append(
            {
                "rank": rank,
                "id": round_id,
                "name": name,
                "year": year,
                "village_id": v_id,
                "village": village_name,
                "total_contributions": float(total),
                "contribution_count": count,
                "unique_contributors": contributors,
            }
        )
    
    return jsonify({"top_rounds": top_rounds})


@rounds_bp.route("/rounds/report", methods=["GET"])
def get_rounds_report():
    """Get comprehensive report of all rounds."""
    year = request.args.get("year", type=int)
    village_id = request.args.get("village_id", type=int)
    
    query = (
        db.session.query(
            Round.id,
            Round.name,
            Round.year,
            Village.id.label("village_id"),
            Village.name.label("village_name"),
            func.coalesce(func.sum(Contribution.amount), 0).label("total"),
            func.count(Contribution.id).label("count"),
            func.count(func.distinct(Contribution.person_id)).label("contributors"),
        )
        .outerjoin(Contribution, Round.id == Contribution.round_id)
        .outerjoin(Village, Round.village_id == Village.id)
        .group_by(Round.id, Round.name, Round.year, Village.id, Village.name)
    )
    
    if year:
        query = query.filter(Round.year == year)
    
    if village_id:
        query = query.filter(Round.village_id == village_id)
    
    results = query.order_by(Round.year.desc(), Round.name).all()
    
    report = []
    for round_id, name, year, v_id, village_name, total, count, contributors in results:
        report.append(
            {
                "id": round_id,
                "name": name,
                "year": year,
                "village_id": v_id,
                "village": village_name,
                "total_contributions": float(total),
                "contribution_count": count,
                "unique_contributors": contributors,
                "average_per_contributor": (
                    float(total) / contributors if contributors > 0 else 0
                ),
            }
        )
    
    return jsonify({"report": report, "total_rounds": len(report)})


@rounds_bp.route("/rounds/<int:round_id>/comparison", methods=["GET"])
def compare_round(round_id: int):
    """Compare a round's performance against average."""
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    # Round stats
    round_stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.count(func.distinct(Contribution.person_id)).label("contributors"),
        )
        .filter(Contribution.round_id == round_id)
        .first()
    )
    
    # Average stats across all rounds in same year
    year_avg = (
        db.session.query(
            func.avg(func.sum(Contribution.amount)).label("avg_total"),
            func.avg(func.count(Contribution.id)).label("avg_count"),
        )
        .join(Round, Contribution.round_id == Round.id)
        .filter(Round.year == round_obj.year)
        .group_by(Round.id)
        .all()
    )
    
    # Calculate averages
    if year_avg:
        avg_total = sum(r.avg_total or 0 for r in year_avg) / len(year_avg)
        avg_count = sum(r.avg_count or 0 for r in year_avg) / len(year_avg)
    else:
        avg_total = 0
        avg_count = 0
    
    round_total = float(round_stats.total or 0)
    round_count = round_stats.count or 0
    round_contributors = round_stats.contributors or 0
    
    village = Village.query.get(round_obj.village_id)
    
    return jsonify(
        {
            "round": {
                "id": round_obj.id,
                "name": round_obj.name,
                "year": round_obj.year,
                "village": village.name if village else None,
                "total_contributions": round_total,
                "contribution_count": round_count,
                "unique_contributors": round_contributors,
            },
            "year_average": {
                "year": round_obj.year,
                "average_total": float(avg_total),
                "average_count": float(avg_count),
            },
            "comparison": {
                "total_vs_average": (
                    (round_total / avg_total * 100) if avg_total > 0 else 0
                ),
                "count_vs_average": (
                    (round_count / avg_count * 100) if avg_count > 0 else 0
                ),
                "performance_index": (
                    ((round_total / avg_total) * 100) if avg_total > 0 else 0
                ),
            },
        }
    )


@rounds_bp.route("/rounds/years", methods=["GET"])
def get_available_years():
    """Get all years that have rounds."""
    results = (
        db.session.query(Round.year, func.count(Round.id).label("count"))
        .group_by(Round.year)
        .order_by(Round.year.desc())
        .all()
    )
    
    years = [
        {
            "year": year,
            "round_count": count,
        }
        for year, count in results
    ]
    
    return jsonify({"years": years, "total_years": len(years)})
