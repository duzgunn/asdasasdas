"""Server routes."""
from flask import Blueprint, request, jsonify
from ..services.server_service import ServerService
from flask_jwt_extended import jwt_required
from ..utils.auth_decorators import permissions_required

server_bp = Blueprint('server_bp', __name__)

@server_bp.route('/', methods=['GET'])
@jwt_required()
@permissions_required('server:read')
def get_servers():
    """Get all servers.
    ---
    tags:
      - Server
    responses:
      200:
        description: A list of servers.
    """
    servers = ServerService.get_all_servers()
    return jsonify([{'id': server.id, 'hostname': server.hostname} for server in servers])

@server_bp.route('/', methods=['POST'])
@jwt_required()
@permissions_required('server:create')
def create_server():
    """Create a new server.
    ---
    tags:
      - Server
    parameters:
      - in: body
        name: body
        schema:
          id: ServerCreate
          required:
            - hostname
            - ip_address
            - snmp_version
          properties:
            hostname:
              type: string
            ip_address:
              type: string
            snmp_version:
              type: string
              enum: ['v1', 'v2c', 'v3']
            snmp_port:
              type: integer
              default: 161
            snmp_community:
              type: string
    responses:
      201:
        description: Server created successfully.
      409:
        description: Conflict, a server with the same hostname or IP already exists.
    """
    data = request.get_json()
    server, error = ServerService().create_server(data)
    if error:
        return jsonify({"error": error}), 409
    return jsonify({'id': server.id, 'hostname': server.hostname}), 201

@server_bp.route('/<int:server_id>', methods=['PUT'])
@jwt_required()
@permissions_required('server:update')
def update_server(server_id):
    """Update a server.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
      - in: body
        name: body
        schema:
          id: ServerUpdate
          properties:
            hostname:
              type: string
            ip_address:
              type: string
            snmp_community:
              type: string
    responses:
      200:
        description: Server updated successfully.
      404:
        description: Server not found.
    """
    data = request.get_json()
    server, error = ServerService().update_server(server_id, data)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({'id': server.id, 'hostname': server.hostname}), 200

@server_bp.route('/<int:server_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('server:delete')
def delete_server(server_id):
    """Soft delete a server.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
    responses:
      200:
        description: Server soft-deleted successfully.
      404:
        description: Server not found.
    """
    server, error = ServerService().delete_server(server_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": f"Server '{server.hostname}' has been deleted."}), 200

@server_bp.route('/<int:server_id>/force', methods=['DELETE'])
@jwt_required()
@permissions_required('server:delete')
def force_delete_server(server_id):
    """Permanently delete a server.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
    responses:
      200:
        description: Server permanently deleted.
      404:
        description: Server not found.
    """
    success, error = ServerService().force_delete_server(server_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": "Server permanently deleted."}), 200

@server_bp.route('/<int:server_id>/restore', methods=['PUT'])
@jwt_required()
@permissions_required('server:update')
def restore_server(server_id):
    """Restore a soft-deleted server.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
    responses:
      200:
        description: Server restored successfully.
      400:
        description: Server is not deleted.
      404:
        description: Server not found.
    """
    server, error = ServerService().restore_server(server_id)
    if error:
        if "not found" in error:
            return jsonify({"error": error}), 404
        else:
            return jsonify({"error": error}), 400
    return jsonify({"message": f"Server '{server.hostname}' has been restored."}), 200

@server_bp.route('/<int:server_id>/test-snmp', methods=['GET'])
@jwt_required()
@permissions_required('server:read')
def test_snmp(server_id):
    """Test SNMP connection to a server.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
    responses:
      200:
        description: SNMP connection successful.
      404:
        description: Server not found.
      500:
        description: SNMP connection failed.
    """
    from ..services.snmp_service import SNMPService, SNMPTimeoutError, SNMPAuthError, SNMPNoSuchNameError, SNMPError
    server = ServerService.get_server_by_id(server_id)
    if not server:
        return jsonify({"error": "Server not found"}), 404

    try:
        snmp_service = SNMPService()
        # The new get_sys_descr expects the whole server object
        sys_descr = snmp_service.get_sys_descr(server)
        return jsonify({"status": "success", "sysDescr": sys_descr}), 200
    except SNMPTimeoutError as e:
        return jsonify({"status": "error", "message": "SNMP request timed out.", "details": str(e)}), 408
    except SNMPAuthError as e:
        return jsonify({"status": "error", "message": "SNMP authentication failed. Check community string or v3 credentials.", "details": str(e)}), 401
    except SNMPNoSuchNameError as e:
        return jsonify({"status": "error", "message": "The requested OID was not found on the device.", "details": str(e)}), 400
    except SNMPError as e:
        # Catch-all for other specific SNMP errors
        return jsonify({"status": "error", "message": "An SNMP error occurred.", "details": str(e)}), 400
    except Exception as e:
        # Catch-all for non-SNMP errors (e.g., programming errors)
        # It's good to log these for debugging
        # current_app.logger.error(f"Unexpected error during SNMP test for server {server_id}: {e}", exc_info=True)
        return jsonify({"status": "error", "message": "An unexpected internal error occurred.", "details": str(e)}), 500

@server_bp.route('/<int:server_id>/template', methods=['PUT'])
@jwt_required()
@permissions_required('server:update')
def assign_template(server_id):
    """Assign a device template to a server.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
        description: The ID of the server to update.
      - in: body
        name: body
        required: true
        schema:
          id: TemplateAssign
          required:
            - template_id
          properties:
            template_id:
              type: integer
              description: The ID of the device template to assign.
    responses:
      200:
        description: Template assigned successfully.
      400:
        description: Invalid input, e.g., missing template_id.
      404:
        description: Server or Template not found.
    """
    data = request.get_json()
    template_id = data.get('template_id')

    if not template_id:
        return jsonify({"error": "template_id is required"}), 400

    server, error = ServerService().assign_template_to_server(server_id, template_id)

    if error:
        if "not found" in error.lower():
            return jsonify({"error": error}), 404
        return jsonify({"error": error}), 400 # Generic error for other issues

    return jsonify({"message": f"Template '{server.template.name}' assigned to server '{server.hostname}' successfully."}), 200

@server_bp.route('/<int:server_id>/collect-metrics', methods=['POST'])
@jwt_required()
@permissions_required('server:update') # Collecting metrics is an update operation on the server's state
def collect_metrics(server_id):
    """Collects metrics for a server based on its assigned device template.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
        description: The ID of the server for which to collect metrics.
    responses:
      200:
        description: Metric collection initiated successfully.
      404:
        description: Server not found.
      500:
        description: An error occurred during metric collection.
    """
    from ..services.snmp_service import SNMPService, SNMPError, SNMPTimeoutError, SNMPAuthError, SNMPNoSuchNameError
    from ..services.server_service import ServerService

    server = ServerService.get_server_by_id(server_id)
    if not server:
        return jsonify({"error": "Server not found"}), 404

    if not server.template:
        return jsonify({"error": f"Server {server.hostname} (ID: {server_id}) has no assigned device template. Cannot collect metrics."}), 400

    try:
        snmp_service = SNMPService()
        snmp_service.collect_template_metrics(server_id)
        return jsonify({"status": "success", "message": f"Metric collection initiated for server {server.hostname}."}), 200
    except (SNMPError, SNMPTimeoutError, SNMPAuthError, SNMPNoSuchNameError) as e:
        return jsonify({"status": "error", "message": "An SNMP error occurred during metric collection.", "details": str(e)}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": "An unexpected internal error occurred during metric collection.", "details": str(e)}), 500

@server_bp.route('/<int:server_id>/check-metrics', methods=['GET'])
@jwt_required()
@permissions_required('server:read')
def check_live_metrics(server_id):
    """Get live SNMP metrics for a server based on its template.
    ---
    tags:
      - Server
    parameters:
      - in: path
        name: server_id
        type: integer
        required: true
        description: The ID of the server to check.
    responses:
      200:
        description: Live metrics retrieved successfully.
        schema:
          type: object
          example:
            Fan_1_Status: "OK"
            Fan_2_Status: "OK"
            Power_Supply_1_Status: "Good, In Use"
            System_Uptime: "1234567"
      400:
        description: Bad request, e.g., server has no template.
      404:
        description: Server not found.
      500:
        description: An SNMP or other internal error occurred.
    """
    server_service = ServerService()
    live_metrics, error = server_service.check_live_metrics(server_id)

    if error:
        if "not found" in error.lower():
            return jsonify({"error": error}), 404
        if "template" in error.lower():
            return jsonify({"error": error}), 400
        # For SNMP or other internal errors
        return jsonify({"error": error}), 500

    return jsonify(live_metrics), 200