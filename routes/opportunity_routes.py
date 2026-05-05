from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from extensions import db
from models import Opportunity

opportunity_bp = Blueprint("opportunity", __name__)

ALLOWED_CATEGORIES = [
    "Technology",
    "Business",
    "Design",
    "Marketing",
    "Data Science",
    "Other"
]


def validate_opportunity_data(data):
    required_fields = [
        "opportunity_name",
        "duration",
        "start_date",
        "description",
        "skills_to_gain",
        "category",
        "future_opportunities"
    ]

    for field in required_fields:
        value = str(data.get(field, "")).strip()
        if not value:
            return f"{field} is required."

    category = str(data.get("category", "")).strip()
    if category not in ALLOWED_CATEGORIES:
        return "Invalid category selected."

    max_applicants = data.get("maximum_applicants")
    if max_applicants not in [None, ""]:
        try:
            max_applicants = int(max_applicants)
            if max_applicants < 0:
                return "Maximum applicants cannot be negative."
        except ValueError:
            return "Maximum applicants must be a number."

    return None


@opportunity_bp.route("/api/opportunities", methods=["GET"])
@login_required
def get_opportunities():
    opportunities = Opportunity.query.filter_by(admin_id=current_user.id).order_by(Opportunity.created_at.desc()).all()

    return jsonify({
        "success": True,
        "data": [op.to_dict() for op in opportunities],
        "message": "No opportunities found." if not opportunities else "Opportunities loaded successfully."
    }), 200


@opportunity_bp.route("/api/opportunities", methods=["POST"])
@login_required
def create_opportunity():
    data = request.get_json() or request.form

    error = validate_opportunity_data(data)
    if error:
        return jsonify({"success": False, "message": error}), 400

    maximum_applicants = data.get("maximum_applicants")
    maximum_applicants = int(maximum_applicants) if str(maximum_applicants).strip() else None

    opportunity = Opportunity(
        opportunity_name=data.get("opportunity_name", "").strip(),
        duration=data.get("duration", "").strip(),
        start_date=data.get("start_date", "").strip(),
        description=data.get("description", "").strip(),
        skills_to_gain=data.get("skills_to_gain", "").strip(),
        category=data.get("category", "").strip(),
        future_opportunities=data.get("future_opportunities", "").strip(),
        maximum_applicants=maximum_applicants,
        admin_id=current_user.id
    )

    db.session.add(opportunity)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity created successfully.",
        "data": opportunity.to_dict()
    }), 201


@opportunity_bp.route("/api/opportunities/<int:opportunity_id>", methods=["GET"])
@login_required
def get_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(id=opportunity_id, admin_id=current_user.id).first()

    if not opportunity:
        return jsonify({"success": False, "message": "Opportunity not found."}), 404

    return jsonify({
        "success": True,
        "data": opportunity.to_dict()
    }), 200


@opportunity_bp.route("/api/opportunities/<int:opportunity_id>", methods=["PUT"])
@login_required
def update_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(id=opportunity_id, admin_id=current_user.id).first()

    if not opportunity:
        return jsonify({"success": False, "message": "Opportunity not found."}), 404

    data = request.get_json() or request.form

    error = validate_opportunity_data(data)
    if error:
        return jsonify({"success": False, "message": error}), 400

    maximum_applicants = data.get("maximum_applicants")
    maximum_applicants = int(maximum_applicants) if str(maximum_applicants).strip() else None

    opportunity.opportunity_name = data.get("opportunity_name", "").strip()
    opportunity.duration = data.get("duration", "").strip()
    opportunity.start_date = data.get("start_date", "").strip()
    opportunity.description = data.get("description", "").strip()
    opportunity.skills_to_gain = data.get("skills_to_gain", "").strip()
    opportunity.category = data.get("category", "").strip()
    opportunity.future_opportunities = data.get("future_opportunities", "").strip()
    opportunity.maximum_applicants = maximum_applicants

    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity updated successfully.",
        "data": opportunity.to_dict()
    }), 200


@opportunity_bp.route("/api/opportunities/<int:opportunity_id>", methods=["DELETE"])
@login_required
def delete_opportunity(opportunity_id):
    opportunity = Opportunity.query.filter_by(id=opportunity_id, admin_id=current_user.id).first()

    if not opportunity:
        return jsonify({"success": False, "message": "Opportunity not found."}), 404

    db.session.delete(opportunity)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity deleted successfully."
    }), 200