"""Template routes."""
from flask import Blueprint, jsonify
from ..services.template_service import TemplateService
from flask_jwt_extended import jwt_required
from ..utils.auth_decorators import permissions_required

template_bp = Blueprint('template_bp', __name__)

@template_bp.route('/', methods=['GET'])
@jwt_required()
@permissions_required('template:read')
def get_templates():
    """Get all device templates.
    ---
    tags:
      - Template
    security:
      - bearerAuth: []
    responses:
      200:
        description: A list of available device templates.
    """
    templates = TemplateService.get_all_templates()
    return jsonify([{'id': t.id, 'name': t.name} for t in templates])

@template_bp.route('/<int:template_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('template:delete')
def delete_template(template_id):
    """Permanently delete a device template.
    ---
    tags:
      - Template
    security:
      - bearerAuth: []
    parameters:
      - in: path
        name: template_id
        type: integer
        required: true
    responses:
      200:
        description: Template and its metrics permanently deleted.
      404:
        description: Template not found.
    """
    success, error = TemplateService().delete_template(template_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": "Template permanently deleted."}), 200

@template_bp.route('/metrics/<int:metric_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('template:delete')
def delete_template_metric(metric_id):
    """Permanently delete a single metric from any template.
    ---
    tags:
      - Template
    security:
      - bearerAuth: []
    parameters:
      - in: path
        name: metric_id
        type: integer
        required: true
    responses:
      200:
        description: The metric was permanently deleted from the template.
      404:
        description: Metric not found.
    """
    success, error = TemplateService().delete_metric_from_template(metric_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": "Template metric permanently deleted."}), 200
