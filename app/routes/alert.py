from flask import Blueprint, request, jsonify
from ..services.alert_service import AlertService
from ..schemas.alert_schema import AlertRuleSchema
from flask_jwt_extended import jwt_required
from ..utils.auth_decorators import permissions_required

alert_bp = Blueprint('alert_bp', __name__, url_prefix='/api/alert-rules')

alert_rule_schema = AlertRuleSchema()
alert_rules_schema = AlertRuleSchema(many=True)

@alert_bp.route('/', methods=['POST'])
@jwt_required()
@permissions_required('alert_rule:manage')
def create_rule():
    """Create a new alert rule.
    ---
    tags:
      - Alert Rules
    parameters:
      - in: body
        name: body
        required: true
        schema:
          id: AlertRule
          required:
            - metric_name
            - rule_type
          properties:
            metric_name:
              type: string
            rule_type:
              type: string
              enum: ['STATIC', 'DYNAMIC']
            is_enabled:
              type: boolean
            static_threshold_warning:
              type: number
            static_threshold_critical:
              type: number
            dynamic_sensitivity:
              type: string
              enum: ['low', 'medium', 'high']
            override_threshold_warning:
              type: number
            override_threshold_critical:
              type: number
    responses:
      201:
        description: Alert rule created successfully.
      400:
        description: Invalid input or rule already exists.
    """
    data = request.get_json()
    rule, error = AlertService.create_alert_rule(data)
    if error:
        return jsonify({"error": error}), 400
    return jsonify(alert_rule_schema.dump(rule)), 201

@alert_bp.route('/', methods=['GET'])
@jwt_required()
@permissions_required('alert_rule:manage')
def get_rules():
    """Get all alert rules.
    ---
    tags:
      - Alert Rules
    responses:
      200:
        description: A list of alert rules.
        schema:
          type: array
          items:
            $ref: '#/definitions/AlertRule'
    """
    rules = AlertService.get_all_rules()
    return jsonify(alert_rules_schema.dump(rules)), 200

@alert_bp.route('/<int:rule_id>', methods=['GET'])
@jwt_required()
@permissions_required('alert_rule:manage')
def get_rule(rule_id):
    """Get a single alert rule by ID.
    ---
    tags:
      - Alert Rules
    parameters:
      - name: rule_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Alert rule details.
        schema:
          $ref: '#/definitions/AlertRule'
      404:
        description: Rule not found.
    """
    rule = AlertService.get_rule_by_id(rule_id)
    if not rule:
        return jsonify({"error": "Rule not found"}), 404
    return jsonify(alert_rule_schema.dump(rule)), 200

@alert_bp.route('/<int:rule_id>', methods=['PUT'])
@jwt_required()
@permissions_required('alert_rule:manage')
def update_rule(rule_id):
    """Update an existing alert rule.
    ---
    tags:
      - Alert Rules
    parameters:
      - name: rule_id
        in: path
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          $ref: '#/definitions/AlertRule'
    responses:
      200:
        description: Alert rule updated successfully.
      400:
        description: Invalid input.
      404:
        description: Rule not found.
    """
    data = request.get_json()
    rule, error = AlertService.update_alert_rule(rule_id, data)
    if error:
        if "not found" in error:
            return jsonify({"error": error}), 404
        return jsonify({"error": error}), 400
    return jsonify(alert_rule_schema.dump(rule)), 200

@alert_bp.route('/<int:rule_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('alert_rule:manage')
def delete_rule(rule_id):
    """Delete an alert rule.
    ---
    tags:
      - Alert Rules
    parameters:
      - name: rule_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Alert rule deleted successfully.
      404:
        description: Rule not found.
    """
    success, error = AlertService.delete_alert_rule(rule_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": "Alert rule deleted successfully"}), 200