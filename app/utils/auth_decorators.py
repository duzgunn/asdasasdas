
from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from ..models import User, Role, Permission

def roles_required(*roles):
    """
    Decorator to restrict access to an endpoint based on user roles.
    Example: @roles_required('admin', 'editor')
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request() # Ensure JWT is present and valid
            current_user_id = get_jwt_identity()
            try:
                current_user_id = int(current_user_id)
            except (TypeError, ValueError):
                return jsonify({"message": "Invalid token identity"}), 401
            user = User.query.get(current_user_id)

            if not user:
                return jsonify({"message": "User not found"}), 404

            user_roles = {role.name for role in user.roles if role.deleted_at is None}
            
            if not user_roles.intersection(set(roles)):
                return jsonify({"message": "Insufficient role permissions"}), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator

def permissions_required(*permissions):
    """
    Decorator to restrict access to an endpoint based on specific permissions.
    Example: @permissions_required('server:create', 'server:delete')
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request() # Ensure JWT is present and valid
            current_user_id = get_jwt_identity()
            try:
                current_user_id = int(current_user_id)
            except (TypeError, ValueError):
                return jsonify({"message": "Invalid token identity"}), 401
            user = User.query.get(current_user_id)

            if not user:
                return jsonify({"message": "User not found"}), 404

            # Get all permissions for the user through their roles
            user_permissions = set()
            for role in user.roles:
                if role.deleted_at is not None:
                    continue
                for perm in role.permissions:
                    if perm.deleted_at is not None:
                        continue
                    user_permissions.add(perm.name)
            
            if not user_permissions.issuperset(set(permissions)):
                return jsonify({"message": "Insufficient permissions"}), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator
