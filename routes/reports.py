from flask import Blueprint, jsonify

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/reports/summary", methods=["GET"])
def reports_summary():
    """Placeholder: overall summary report."""
    return jsonify({"message": "Reports summary not yet implemented"}), 501


@reports_bp.route("/reports/village/<string:name>", methods=["GET"])
def reports_village(name: str):
    """Placeholder: village-specific report."""
    return jsonify({"message": f"Reports for village '{name}' not yet implemented"}), 501


@reports_bp.route("/reports/export/excel", methods=["GET"])
def reports_export_excel():
    """Placeholder: export to Excel."""
    return jsonify({"message": "Reports export not yet implemented"}), 501


@reports_bp.route("/dashboard/overview", methods=["GET"])
def dashboard_overview():
    """Placeholder: dashboard data."""
    return jsonify({"message": "Dashboard overview not yet implemented"}), 501

