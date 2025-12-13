from flask import Blueprint, jsonify, request
from extensions import db
from sqlalchemy import func, desc, asc, and_, extract
from models import Contribution, Person, Village, Round
from datetime import datetime, timedelta

contributions_bp = Blueprint("contributions", __name__)


@contributions_bp.route("/contributions", methods=["GET"])
def list_contributions():
    """Get all contributions with pagination and filters."""
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=20, type=int) or 20
    per_page = min(per_page, 100)
    
    # Filters
    person_id = request.args.get("person_id", type=int)
    round_id = request.args.get("round_id", type=int)
    village_id = request.args.get("village_id", type=int)
    year = request.args.get("year", type=int)
    min_amount = request.args.get("min_amount", type=float)
    max_amount = request.args.get("max_amount", type=float)
    start_date = request.args.get("start_date", type=str)
    end_date = request.args.get("end_date", type=str)
    sort_by = request.args.get("sort_by", "date", type=str)  # date, amount
    order = request.args.get("order", "desc", type=str)  # asc, desc
    
    query = (
        Contribution.query
        .join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .outerjoin(Village, Person.village_id == Village.id)
    )
    
    # Apply filters
    if person_id:
        query = query.filter(Contribution.person_id == person_id)
    
    if round_id:
        query = query.filter(Contribution.round_id == round_id)
    
    if village_id:
        query = query.filter(Person.village_id == village_id)
    
    if year:
        query = query.filter(Round.year == year)
    
    if min_amount is not None:
        query = query.filter(Contribution.amount >= min_amount)
    
    if max_amount is not None:
        query = query.filter(Contribution.amount <= max_amount)
    
    if start_date:
        try:
            start = datetime.fromisoformat(start_date)
            query = query.filter(Contribution.date >= start)
        except ValueError:
            pass
    
    if end_date:
        try:
            end = datetime.fromisoformat(end_date)
            query = query.filter(Contribution.date <= end)
        except ValueError:
            pass
    
    # Apply sorting
    if sort_by == "amount":
        sort_column = Contribution.amount
    else:
        sort_column = Contribution.date
    
    if order == "asc":
        query = query.order_by(asc(sort_column))
    else:
        query = query.order_by(desc(sort_column))
    
    # Add columns for person and round info
    query = query.add_columns(
        Person.name.label("person_name"),
        Village.name.label("village_name"),
        Round.name.label("round_name"),
        Round.year.label("round_year"),
    )
    
    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    
    results = []
    for contribution, person_name, village_name, round_name, round_year in paginated.items:
        results.append(
            {
                "id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "village": village_name,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
            }
        )
    
    return jsonify(
        {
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


@contributions_bp.route("/contributions/<int:contribution_id>", methods=["GET"])
def get_contribution(contribution_id: int):
    """Get a single contribution with full details."""
    result = (
        Contribution.query
        .join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .outerjoin(Village, Person.village_id == Village.id)
        .filter(Contribution.id == contribution_id)
        .add_columns(
            Person.name.label("person_name"),
            Person.active.label("person_active"),
            Village.id.label("village_id"),
            Village.name.label("village_name"),
            Round.name.label("round_name"),
            Round.year.label("round_year"),
        )
        .first()
    )
    
    if not result:
        return jsonify({"error": "Contribution not found"}), 404
    
    contribution, person_name, person_active, village_id, village_name, round_name, round_year = result
    
    return jsonify(
        {
            "id": contribution.id,
            "amount": float(contribution.amount),
            "date": contribution.date.isoformat() if contribution.date else None,
            "person": {
                "id": contribution.person_id,
                "name": person_name,
                "active": person_active,
                "village_id": village_id,
                "village": village_name,
            },
            "round": {
                "id": contribution.round_id,
                "name": round_name,
                "year": round_year,
            },
        }
    )


@contributions_bp.route("/contributions", methods=["POST"])
def create_contribution():
    """Create a new contribution."""
    data = request.get_json(silent=True) or {}
    
    amount = data.get("amount")
    person_id = data.get("person_id")
    round_id = data.get("round_id")
    date_str = data.get("date")
    
    # Validation
    if amount is None:
        return jsonify({"error": "Amount is required"}), 400
    
    try:
        amount = float(amount)
        if amount <= 0:
            return jsonify({"error": "Amount must be greater than 0"}), 400
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid amount"}), 400
    
    if not person_id:
        return jsonify({"error": "person_id is required"}), 400
    
    if not round_id:
        return jsonify({"error": "round_id is required"}), 400
    
    # Check if person exists
    person = Person.query.get(person_id)
    if not person:
        return jsonify({"error": "Person not found"}), 404
    
    # Check if round exists
    round_obj = Round.query.get(round_id)
    if not round_obj:
        return jsonify({"error": "Round not found"}), 404
    
    # Parse date
    contribution_date = None
    if date_str:
        try:
            contribution_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except ValueError:
            return jsonify({"error": "Invalid date format. Use ISO format (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"}), 400
    else:
        contribution_date = datetime.now()
    
    new_contribution = Contribution(
        amount=amount,
        person_id=person_id,
        round_id=round_id,
        date=contribution_date,
    )
    
    try:
        db.session.add(new_contribution)
        db.session.commit()
        
        village_name = person.village.name if person.village else None
        
        return (
            jsonify(
                {
                    "id": new_contribution.id,
                    "amount": float(new_contribution.amount),
                    "date": new_contribution.date.isoformat() if new_contribution.date else None,
                    "person": {
                        "id": person.id,
                        "name": person.name,
                        "village": village_name,
                    },
                    "round": {
                        "id": round_obj.id,
                        "name": round_obj.name,
                        "year": round_obj.year,
                    },
                }
            ),
            201,
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@contributions_bp.route("/contributions/<int:contribution_id>", methods=["PUT"])
def update_contribution(contribution_id: int):
    """Update a contribution."""
    contribution = Contribution.query.get(contribution_id)
    if not contribution:
        return jsonify({"error": "Contribution not found"}), 404
    
    data = request.get_json(silent=True) or {}
    
    if "amount" in data:
        try:
            amount = float(data["amount"])
            if amount <= 0:
                return jsonify({"error": "Amount must be greater than 0"}), 400
            contribution.amount = amount
        except (ValueError, TypeError):
            return jsonify({"error": "Invalid amount"}), 400
    
    if "person_id" in data:
        person = Person.query.get(data["person_id"])
        if not person:
            return jsonify({"error": "Person not found"}), 404
        contribution.person_id = data["person_id"]
    
    if "round_id" in data:
        round_obj = Round.query.get(data["round_id"])
        if not round_obj:
            return jsonify({"error": "Round not found"}), 404
        contribution.round_id = data["round_id"]
    
    if "date" in data:
        try:
            contribution.date = datetime.fromisoformat(data["date"].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({"error": "Invalid date format"}), 400
    
    try:
        db.session.commit()
        
        # Fetch updated info
        person = Person.query.get(contribution.person_id)
        round_obj = Round.query.get(contribution.round_id)
        village_name = person.village.name if person.village else None
        
        return jsonify(
            {
                "id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person": {
                    "id": person.id,
                    "name": person.name,
                    "village": village_name,
                },
                "round": {
                    "id": round_obj.id,
                    "name": round_obj.name,
                    "year": round_obj.year,
                },
            }
        )
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@contributions_bp.route("/contributions/<int:contribution_id>", methods=["DELETE"])
def delete_contribution(contribution_id: int):
    """Delete a contribution."""
    contribution = Contribution.query.get(contribution_id)
    if not contribution:
        return jsonify({"error": "Contribution not found"}), 404
    
    try:
        db.session.delete(contribution)
        db.session.commit()
        return jsonify({"message": "Contribution deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@contributions_bp.route("/contributions/bulk", methods=["POST"])
def bulk_create_contributions():
    """Create multiple contributions at once."""
    data = request.get_json(silent=True) or {}
    contributions_data = data.get("contributions", [])
    
    if not contributions_data:
        return jsonify({"error": "contributions array is required"}), 400
    
    if not isinstance(contributions_data, list):
        return jsonify({"error": "contributions must be an array"}), 400
    
    new_contributions = []
    errors = []
    
    for idx, contrib_data in enumerate(contributions_data):
        try:
            amount = float(contrib_data.get("amount", 0))
            if amount <= 0:
                errors.append({"index": idx, "error": "Amount must be greater than 0"})
                continue
            
            person_id = contrib_data.get("person_id")
            round_id = contrib_data.get("round_id")
            
            if not person_id or not round_id:
                errors.append({"index": idx, "error": "person_id and round_id are required"})
                continue
            
            # Verify person and round exist
            person = Person.query.get(person_id)
            if not person:
                errors.append({"index": idx, "error": f"Person {person_id} not found"})
                continue
            
            round_obj = Round.query.get(round_id)
            if not round_obj:
                errors.append({"index": idx, "error": f"Round {round_id} not found"})
                continue
            
            # Parse date
            date_str = contrib_data.get("date")
            contribution_date = None
            if date_str:
                try:
                    contribution_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                except ValueError:
                    errors.append({"index": idx, "error": "Invalid date format"})
                    continue
            else:
                contribution_date = datetime.now()
            
            new_contribution = Contribution(
                amount=amount,
                person_id=person_id,
                round_id=round_id,
                date=contribution_date,
            )
            new_contributions.append(new_contribution)
            
        except Exception as e:
            errors.append({"index": idx, "error": str(e)})
    
    if new_contributions:
        try:
            db.session.add_all(new_contributions)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": f"Database error: {str(e)}"}), 500
    
    return jsonify(
        {
            "message": f"Successfully created {len(new_contributions)} contributions",
            "created_count": len(new_contributions),
            "error_count": len(errors),
            "errors": errors if errors else None,
        }
    ), 201 if new_contributions else 400


@contributions_bp.route("/contributions/stats", methods=["GET"])
def get_contributions_stats():
    """Get overall contribution statistics."""
    # Overall stats
    stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.avg(Contribution.amount).label("average"),
            func.max(Contribution.amount).label("max"),
            func.min(Contribution.amount).label("min"),
        )
        .first()
    )
    
    total = stats.total or 0
    count = stats.count or 0
    average = stats.average or 0
    max_amount = stats.max or 0
    min_amount = stats.min or 0
    
    # Unique contributors
    unique_contributors = (
        db.session.query(func.count(func.distinct(Contribution.person_id)))
        .scalar()
    ) or 0
    
    # Contributions by year
    by_year = (
        db.session.query(
            Round.year,
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
        )
        .join(Round, Contribution.round_id == Round.id)
        .group_by(Round.year)
        .order_by(Round.year)
        .all()
    )
    
    year_breakdown = [
        {
            "year": year,
            "total": float(year_total),
            "count": year_count,
        }
        for year, year_total, year_count in by_year
    ]
    
    # Recent contributions (last 30 days)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    recent_stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
        )
        .filter(Contribution.date >= thirty_days_ago)
        .first()
    )
    
    recent_total = recent_stats.total or 0
    recent_count = recent_stats.count or 0
    
    return jsonify(
        {
            "overall": {
                "total_contributions": float(total),
                "contribution_count": count,
                "average_contribution": float(average),
                "largest_contribution": float(max_amount),
                "smallest_contribution": float(min_amount) if count > 0 else 0,
                "unique_contributors": unique_contributors,
            },
            "by_year": year_breakdown,
            "last_30_days": {
                "total": float(recent_total),
                "count": recent_count,
            },
        }
    )


@contributions_bp.route("/contributions/summary", methods=["GET"])
def get_contributions_summary():
    """Get contribution summary with various groupings."""
    group_by = request.args.get("group_by", "month", type=str)  # month, year, round, village, person
    year = request.args.get("year", type=int)
    village_id = request.args.get("village_id", type=int)
    
    base_query = (
        db.session.query(Contribution)
        .join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
    )
    
    # Apply filters
    if year:
        base_query = base_query.filter(Round.year == year)
    
    if village_id:
        base_query = base_query.filter(Person.village_id == village_id)
    
    if group_by == "year":
        results = (
            base_query
            .with_entities(
                Round.year,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
                func.avg(Contribution.amount).label("average"),
            )
            .group_by(Round.year)
            .order_by(Round.year)
            .all()
        )
        
        summary = [
            {
                "year": year,
                "total": float(total),
                "count": count,
                "average": float(average),
            }
            for year, total, count, average in results
        ]
    
    elif group_by == "month":
        results = (
            base_query
            .with_entities(
                extract('year', Contribution.date).label('year'),
                extract('month', Contribution.date).label('month'),
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by('year', 'month')
            .order_by('year', 'month')
            .all()
        )
        
        summary = [
            {
                "year": int(year) if year else None,
                "month": int(month) if month else None,
                "total": float(total),
                "count": count,
            }
            for year, month, total, count in results
        ]
    
    elif group_by == "round":
        results = (
            base_query
            .with_entities(
                Round.id,
                Round.name,
                Round.year,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by(Round.id, Round.name, Round.year)
            .order_by(Round.year, Round.name)
            .all()
        )
        
        summary = [
            {
                "round_id": round_id,
                "round_name": round_name,
                "year": round_year,
                "total": float(total),
                "count": count,
            }
            for round_id, round_name, round_year, total, count in results
        ]
    
    elif group_by == "village":
        results = (
            base_query
            .outerjoin(Village, Person.village_id == Village.id)
            .with_entities(
                Village.id,
                Village.name,
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
                func.count(func.distinct(Person.id)).label("contributors"),
            )
            .group_by(Village.id, Village.name)
            .order_by(desc("total"))
            .all()
        )
        
        summary = [
            {
                "village_id": village_id,
                "village_name": village_name,
                "total": float(total),
                "count": count,
                "contributors": contributors,
            }
            for village_id, village_name, total, count, contributors in results
        ]
    
    elif group_by == "person":
        results = (
            base_query
            .outerjoin(Village, Person.village_id == Village.id)
            .with_entities(
                Person.id,
                Person.name,
                Village.name.label("village_name"),
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by(Person.id, Person.name, Village.name)
            .order_by(desc("total"))
            .all()
        )
        
        summary = [
            {
                "person_id": person_id,
                "person_name": person_name,
                "village": village_name,
                "total": float(total),
                "count": count,
            }
            for person_id, person_name, village_name, total, count in results
        ]
    
    else:
        return jsonify({"error": "Invalid group_by parameter. Use: year, month, round, village, or person"}), 400
    
    return jsonify(
        {
            "grouped_by": group_by,
            "summary": summary,
        }
    )


@contributions_bp.route("/contributions/recent", methods=["GET"])
def get_recent_contributions():
    """Get recent contributions."""
    limit = request.args.get("limit", 20, type=int)
    limit = min(limit, 100)
    days = request.args.get("days", type=int)
    
    query = (
        Contribution.query
        .join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .outerjoin(Village, Person.village_id == Village.id)
    )
    
    if days:
        cutoff = datetime.now() - timedelta(days=days)
        query = query.filter(Contribution.date >= cutoff)
    
    results = (
        query
        .add_columns(
            Person.name.label("person_name"),
            Village.name.label("village_name"),
            Round.name.label("round_name"),
            Round.year.label("round_year"),
        )
        .order_by(desc(Contribution.date))
        .limit(limit)
        .all()
    )
    
    contributions = []
    for contribution, person_name, village_name, round_name, round_year in results:
        contributions.append(
            {
                "id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "village": village_name,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
            }
        )
    
    return jsonify({"recent_contributions": contributions})


@contributions_bp.route("/contributions/largest", methods=["GET"])
def get_largest_contributions():
    """Get largest contributions."""
    limit = request.args.get("limit", 10, type=int)
    limit = min(limit, 100)
    village_id = request.args.get("village_id", type=int)
    year = request.args.get("year", type=int)
    
    query = (
        Contribution.query
        .join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .outerjoin(Village, Person.village_id == Village.id)
    )
    
    if village_id:
        query = query.filter(Person.village_id == village_id)
    
    if year:
        query = query.filter(Round.year == year)
    
    results = (
        query
        .add_columns(
            Person.name.label("person_name"),
            Village.name.label("village_name"),
            Round.name.label("round_name"),
            Round.year.label("round_year"),
        )
        .order_by(desc(Contribution.amount))
        .limit(limit)
        .all()
    )
    
    contributions = []
    for rank, (contribution, person_name, village_name, round_name, round_year) in enumerate(results, 1):
        contributions.append(
            {
                "rank": rank,
                "id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "village": village_name,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
            }
        )
    
    return jsonify({"largest_contributions": contributions})


@contributions_bp.route("/contributions/by-date-range", methods=["GET"])
def get_contributions_by_date_range():
    """Get contributions within a specific date range with stats."""
    start_date = request.args.get("start_date", type=str)
    end_date = request.args.get("end_date", type=str)
    
    if not start_date or not end_date:
        return jsonify({"error": "start_date and end_date are required"}), 400
    
    try:
        start = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)
    except ValueError:
        return jsonify({"error": "Invalid date format. Use ISO format (YYYY-MM-DD)"}), 400
    
    # Get contributions in range
    contributions = (
        Contribution.query
        .filter(and_(Contribution.date >= start, Contribution.date <= end))
        .all()
    )
    
    # Calculate stats
    stats = (
        db.session.query(
            func.sum(Contribution.amount).label("total"),
            func.count(Contribution.id).label("count"),
            func.avg(Contribution.amount).label("average"),
        )
        .filter(and_(Contribution.date >= start, Contribution.date <= end))
        .first()
    )
    
    total = stats.total or 0
    count = stats.count or 0
    average = stats.average or 0
    
    return jsonify(
        {
            "date_range": {
                "start": start_date,
                "end": end_date,
            },
            "statistics": {
                "total": float(total),
                "count": count,
                "average": float(average),
            },
            "contribution_ids": [c.id for c in contributions],
        }
    )


@contributions_bp.route("/contributions/export", methods=["GET"])
def export_contributions():
    """Export contributions data (all fields, for reporting)."""
    village_id = request.args.get("village_id", type=int)
    year = request.args.get("year", type=int)
    round_id = request.args.get("round_id", type=int)
    
    query = (
        Contribution.query
        .join(Person, Contribution.person_id == Person.id)
        .join(Round, Contribution.round_id == Round.id)
        .outerjoin(Village, Person.village_id == Village.id)
    )
    
    if village_id:
        query = query.filter(Person.village_id == village_id)
    
    if year:
        query = query.filter(Round.year == year)
    
    if round_id:
        query = query.filter(Contribution.round_id == round_id)
    
    results = (
        query
        .add_columns(
            Person.name.label("person_name"),
            Person.active.label("person_active"),
            Village.id.label("village_id"),
            Village.name.label("village_name"),
            Round.name.label("round_name"),
            Round.year.label("round_year"),
        )
        .order_by(Contribution.date.desc())
        .all()
    )
    
    export_data = []
    for contribution, person_name, person_active, village_id, village_name, round_name, round_year in results:
        export_data.append(
            {
                "contribution_id": contribution.id,
                "amount": float(contribution.amount),
                "date": contribution.date.isoformat() if contribution.date else None,
                "person_id": contribution.person_id,
                "person_name": person_name,
                "person_active": person_active,
                "village_id": village_id,
                "village_name": village_name,
                "round_id": contribution.round_id,
                "round_name": round_name,
                "round_year": round_year,
            }
        )
    
    return jsonify(
        {
            "total_records": len(export_data),
            "contributions": export_data,
        }
    )


@contributions_bp.route("/contributions/trends", methods=["GET"])
def get_contribution_trends():
    """Get contribution trends over time."""
    period = request.args.get("period", "monthly", type=str)  # daily, weekly, monthly, yearly
    year = request.args.get("year", type=int)
    
    query = Contribution.query.join(Round, Contribution.round_id == Round.id)
    
    if year:
        query = query.filter(Round.year == year)
    
    if period == "daily":
        results = (
            query
            .with_entities(
                func.date(Contribution.date).label("period"),
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by(func.date(Contribution.date))
            .order_by(func.date(Contribution.date))
            .all()
        )
        
        trends = [
            {
                "period": str(period_date),
                "total": float(total),
                "count": count,
            }
            for period_date, total, count in results
        ]
    
    elif period == "weekly":
        results = (
            query
            .with_entities(
                extract('year', Contribution.date).label('year'),
                extract('week', Contribution.date).label('week'),
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by('year', 'week')
            .order_by('year', 'week')
            .all()
        )
        
        trends = [
            {
                "year": int(year) if year else None,
                "week": int(week) if week else None,
                "total": float(total),
                "count": count,
            }
            for year, week, total, count in results
        ]
    
    elif period == "monthly":
        results = (
            query
            .with_entities(
                extract('year', Contribution.date).label('year'),
                extract('month', Contribution.date).label('month'),
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by('year', 'month')
            .order_by('year', 'month')
            .all()
        )
        
        trends = [
            {
                "year": int(year) if year else None,
                "month": int(month) if month else None,
                "total": float(total),
                "count": count,
            }
            for year, month, total, count in results
        ]
    
    elif period == "yearly":
        results = (
            query
            .with_entities(
                extract('year', Contribution.date).label('year'),
                func.sum(Contribution.amount).label("total"),
                func.count(Contribution.id).label("count"),
            )
            .group_by('year')
            .order_by('year')
            .all()
        )
        
        trends = [
            {
                "year": int(year) if year else None,
                "total": float(total),
                "count": count,
            }
            for year, total, count in results
        ]
    
    else:
        return jsonify({"error": "Invalid period. Use: daily, weekly, monthly, or yearly"}), 400
    
    return jsonify(
        {
            "period": period,
            "trends": trends,
        }
    )
