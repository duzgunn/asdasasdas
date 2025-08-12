from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required

from ..utils.auth_decorators import permissions_required
from ..services.rbac_service import RBACService


rbac_bp = Blueprint('rbac_bp', __name__, url_prefix='/api/rbac')


# Roles
@rbac_bp.route('/roles', methods=['GET'])
@jwt_required()
@permissions_required('admin:full_access')
def list_roles():
    """List all roles.
    ---
    tags:
      - RBAC
    security:
      - bearerAuth: []
    responses:
      200:
        description: A list of roles
    """
    roles = RBACService.list_roles()
    return jsonify([
        {
            'id': r.id,
            'name': r.name,
            'description': r.description,
            'permissions': [p.name for p in r.permissions],
            'deleted_at': r.deleted_at.isoformat() if r.deleted_at else None,
        } for r in roles
    ]), 200


@rbac_bp.route('/roles/<int:role_id>', methods=['GET'])
@jwt_required()
@permissions_required('admin:full_access')
def get_role(role_id: int):
    """Get a role by ID.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: role_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role details
      404:
        description: Role not found
    """
    role = RBACService.get_role(role_id)
    if not role:
        return jsonify({'error': 'Role not found'}), 404
    return jsonify({
        'id': role.id,
        'name': role.name,
        'description': role.description,
        'permissions': [p.name for p in role.permissions],
        'deleted_at': role.deleted_at.isoformat() if role.deleted_at else None,
        'users': [u.username for u in role.users],
    }), 200


@rbac_bp.route('/roles', methods=['POST'])
@jwt_required()
@permissions_required('admin:full_access')
def create_role():
    """Create a new role.
    ---
    tags:
      - RBAC
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - name
          properties:
            name:
              type: string
            description:
              type: string
    security:
      - bearerAuth: []
    responses:
      201:
        description: Role created successfully
      400:
        description: Invalid input or duplicate
    """
    data = request.get_json()
    role, error = RBACService.create_role(data)
    if error:
        return jsonify({'error': error}), 400
    return jsonify({'id': role.id, 'name': role.name, 'description': role.description}), 201


@rbac_bp.route('/roles/<int:role_id>', methods=['PUT'])
@jwt_required()
@permissions_required('admin:full_access')
def update_role(role_id: int):
    """Update a role.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: role_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            name:
              type: string
            description:
              type: string
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role updated successfully
      404:
        description: Role not found
      400:
        description: Invalid input
    """
    data = request.get_json()
    role, error = RBACService.update_role(role_id, data)
    if error:
        if 'not found' in error.lower():
            return jsonify({'error': error}), 404
        return jsonify({'error': error}), 400
    return jsonify({'id': role.id, 'name': role.name, 'description': role.description}), 200


@rbac_bp.route('/roles/<int:role_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('admin:full_access')
def delete_role(role_id: int):
    """Soft delete a role.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: role_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role soft-deleted successfully
      404:
        description: Role not found
    """
    success, error = RBACService.delete_role(role_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify({'message': 'Role soft-deleted successfully'}), 200


@rbac_bp.route('/roles/<int:role_id>/restore', methods=['PUT'])
@jwt_required()
@permissions_required('admin:full_access')
def restore_role(role_id: int):
    """Restore a soft-deleted role.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: role_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role restored successfully
      400:
        description: Role is not deleted
      404:
        description: Role not found
    """
    role, error = RBACService.restore_role(role_id)
    if error:
        if 'not found' in error.lower():
            return jsonify({'error': error}), 404
        return jsonify({'error': error}), 400
    return jsonify({'id': role.id, 'name': role.name, 'deleted_at': role.deleted_at}), 200


@rbac_bp.route('/roles/<int:role_id>/force', methods=['DELETE'])
@jwt_required()
@permissions_required('admin:full_access')
def force_delete_role(role_id: int):
    """Permanently delete a role.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: role_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role permanently deleted
      404:
        description: Role not found
    """
    success, error = RBACService.force_delete_role(role_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify({'message': 'Role permanently deleted'}), 200


# Permissions
@rbac_bp.route('/permissions', methods=['GET'])
@jwt_required()
@permissions_required('admin:full_access')
def list_permissions():
    """List all permissions.
    ---
    tags:
      - RBAC
    security:
      - bearerAuth: []
    responses:
      200:
        description: A list of permissions
    """
    perms = RBACService.list_permissions()
    return jsonify([
        {
            'id': p.id,
            'name': p.name,
            'description': p.description,
            'deleted_at': p.deleted_at.isoformat() if p.deleted_at else None,
        } for p in perms
    ]), 200


@rbac_bp.route('/permissions/<int:permission_id>', methods=['GET'])
@jwt_required()
@permissions_required('admin:full_access')
def get_permission(permission_id: int):
    """Get a permission by ID.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: permission_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Permission details
      404:
        description: Permission not found
    """
    perm = RBACService.get_permission(permission_id)
    if not perm:
        return jsonify({'error': 'Permission not found'}), 404
    return jsonify({'id': perm.id, 'name': perm.name, 'description': perm.description, 'deleted_at': perm.deleted_at.isoformat() if perm.deleted_at else None}), 200


@rbac_bp.route('/permissions', methods=['POST'])
@jwt_required()
@permissions_required('admin:full_access')
def create_permission():
    """Create a new permission.
    ---
    tags:
      - RBAC
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - name
          properties:
            name:
              type: string
            description:
              type: string
    security:
      - bearerAuth: []
    responses:
      201:
        description: Permission created successfully
      400:
        description: Invalid input or duplicate
    """
    data = request.get_json()
    perm, error = RBACService.create_permission(data)
    if error:
        return jsonify({'error': error}), 400
    return jsonify({'id': perm.id, 'name': perm.name, 'description': perm.description}), 201


@rbac_bp.route('/permissions/<int:permission_id>', methods=['PUT'])
@jwt_required()
@permissions_required('admin:full_access')
def update_permission(permission_id: int):
    """Update a permission.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: permission_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            name:
              type: string
            description:
              type: string
    security:
      - bearerAuth: []
    responses:
      200:
        description: Permission updated successfully
      404:
        description: Permission not found
      400:
        description: Invalid input
    """
    data = request.get_json()
    perm, error = RBACService.update_permission(permission_id, data)
    if error:
        if 'not found' in error.lower():
            return jsonify({'error': error}), 404
        return jsonify({'error': error}), 400
    return jsonify({'id': perm.id, 'name': perm.name, 'description': perm.description}), 200


@rbac_bp.route('/permissions/<int:permission_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('admin:full_access')
def delete_permission(permission_id: int):
    """Soft delete a permission.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: permission_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Permission soft-deleted successfully
      404:
        description: Permission not found
    """
    success, error = RBACService.delete_permission(permission_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify({'message': 'Permission soft-deleted successfully'}), 200


@rbac_bp.route('/permissions/<int:permission_id>/restore', methods=['PUT'])
@jwt_required()
@permissions_required('admin:full_access')
def restore_permission(permission_id: int):
    """Restore a soft-deleted permission.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: permission_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Permission restored successfully
      400:
        description: Permission is not deleted
      404:
        description: Permission not found
    """
    perm, error = RBACService.restore_permission(permission_id)
    if error:
        if 'not found' in error.lower():
            return jsonify({'error': error}), 404
        return jsonify({'error': error}), 400
    return jsonify({'id': perm.id, 'name': perm.name, 'deleted_at': perm.deleted_at}), 200


@rbac_bp.route('/permissions/<int:permission_id>/force', methods=['DELETE'])
@jwt_required()
@permissions_required('admin:full_access')
def force_delete_permission(permission_id: int):
    """Permanently delete a permission.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: permission_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Permission permanently deleted
      404:
        description: Permission not found
    """
    success, error = RBACService.force_delete_permission(permission_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify({'message': 'Permission permanently deleted'}), 200


# User-Role assignment
@rbac_bp.route('/users/<int:user_id>/roles', methods=['GET'])
@jwt_required()
@permissions_required('admin:full_access')
def get_user_roles(user_id: int):
    """List roles of a user.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Roles of the user
      404:
        description: User not found
    """
    roles, error = RBACService.get_user_roles(user_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify([{'id': r.id, 'name': r.name} for r in roles]), 200


@rbac_bp.route('/users/<int:user_id>/roles/<int:role_id>', methods=['POST'])
@jwt_required()
@permissions_required('admin:full_access')
def assign_role_to_user(user_id: int, role_id: int):
    """Assign a role to a user.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
      - in: path
        name: role_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role assigned
      404:
        description: User or role not found
    """
    user, error = RBACService.assign_role_to_user(user_id, role_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify({'id': user.id, 'username': user.username, 'roles': [r.name for r in user.roles]}), 200


@rbac_bp.route('/users/<int:user_id>/roles/<int:role_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('admin:full_access')
def revoke_role_from_user(user_id: int, role_id: int):
    """Revoke a role from a user.
    ---
    tags:
      - RBAC
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
      - in: path
        name: role_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: Role revoked
      404:
        description: User or role not found
    """
    user, error = RBACService.revoke_role_from_user(user_id, role_id)
    if error:
        return jsonify({'error': error}), 404
    return jsonify({'id': user.id, 'username': user.username, 'roles': [r.name for r in user.roles]}), 200


