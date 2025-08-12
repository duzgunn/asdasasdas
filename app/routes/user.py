"""User routes."""
from flask import Blueprint, jsonify
from ..services.user_service import UserService
from flask_jwt_extended import jwt_required
from ..utils.auth_decorators import permissions_required

user_bp = Blueprint('user_bp', __name__)

@user_bp.route('/', methods=['GET'])
@jwt_required()
@permissions_required('user:read')
def get_users():
    """Get all non-deleted users.
    ---
    tags:
      - User
    security:
      - bearerAuth: []
    responses:
      200:
        description: A list of users.
    """
    users = UserService.get_all_users()
    return jsonify([
        {
            'id': user.id,
            'username': user.username,
            'roles': [role.name for role in user.roles]
        }
        for user in users
    ])

@user_bp.route('/<int:user_id>', methods=['GET'])
@jwt_required()
@permissions_required('user:read')
def get_user(user_id):
    """Get a single non-deleted user by their ID.
    ---
    tags:
      - User
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
    security:
      - bearerAuth: []
    responses:
      200:
        description: User details.
      404:
        description: User not found.
    """
    user = UserService.get_user_by_id(user_id)
    if user:
        return jsonify({
            'id': user.id,
            'username': user.username,
            'roles': [role.name for role in user.roles]
        })
    return jsonify({'error': 'User not found'}), 404

@user_bp.route('/<int:user_id>', methods=['DELETE'])
@jwt_required()
@permissions_required('user:delete')
def delete_user(user_id):
    """Soft delete a user.
    ---
    tags:
      - User
    security:
      - bearerAuth: []
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
    responses:
      200:
        description: User soft-deleted successfully.
      404:
        description: User not found.
    """
    user, error = UserService().delete_user(user_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": f"User '{user.username}' has been deleted."}), 200

@user_bp.route('/<int:user_id>/force', methods=['DELETE'])
@jwt_required()
@permissions_required('user:delete')
def force_delete_user(user_id):
    """Permanently delete a user.
    ---
    tags:
      - User
    security:
      - bearerAuth: []
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
    responses:
      200:
        description: User permanently deleted.
      404:
        description: User not found.
    """
    success, error = UserService().force_delete_user(user_id)
    if error:
        return jsonify({"error": error}), 404
    return jsonify({"message": "User permanently deleted."}), 200

@user_bp.route('/<int:user_id>/restore', methods=['PUT'])
@jwt_required()
@permissions_required('user:update')
def restore_user(user_id):
    """Restore a soft-deleted user.
    ---
    tags:
      - User
    security:
      - bearerAuth: []
    parameters:
      - in: path
        name: user_id
        type: integer
        required: true
    responses:
      200:
        description: User restored successfully.
      400:
        description: User is not deleted.
      404:
        description: User not found.
    """
    user, error = UserService().restore_user(user_id)
    if error:
        if "not found" in error:
            return jsonify({"error": error}), 404
        else:
            return jsonify({"error": error}), 400
    return jsonify({"message": f"User '{user.username}' has been restored."}), 200
