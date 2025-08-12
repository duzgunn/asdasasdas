"""Metric routes."""
from flask import Blueprint, jsonify
from ..models import Server, Metric
from flask_jwt_extended import jwt_required
from ..utils.auth_decorators import permissions_required

metric_bp = Blueprint('metric_bp', __name__)

@metric_bp.route('/servers/<int:server_id>/metrics', methods=['GET'])
@jwt_required()
@permissions_required('server:read')
def get_server_metrics(server_id):
    """Get all metrics for a specific server.
    ---
    tags:
      - Metric
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
        description: ID of the server to retrieve metrics for.
    responses:
      200:
        description: A list of metrics for the specified server.
        schema:
          type: object
          properties:
            metrics:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                    description: Metric ID
                  metric_type:
                    type: string
                    description: Type of the metric (e.g., 'cpu_usage', 'memory_usage')
                  value:
                    type: number
                    format: float
                    description: Value of the metric
                  timestamp:
                    type: string
                    format: date-time
                    description: Timestamp of when the metric was recorded
      404:
        description: Server not found.
    security:
      - bearerAuth: []
    """
    server = Server.query.get_or_404(server_id)
    metrics = server.metrics

    output = []
    for metric in metrics:
        metric_data = {
            'id': metric.id,
            'metric_type': metric.metric_type,
            'value': metric.value,
            'timestamp': metric.timestamp.isoformat()
        }
        output.append(metric_data)

    return jsonify({'metrics': output})
