"""RBAC Service: Roles, Permissions, and User-Role assignments."""
from typing import Optional, Tuple, List

from ..extensions import db
from ..models import Role, Permission, User


class RBACService:
    """Service layer for RBAC operations."""

    # Roles
    @staticmethod
    def list_roles(include_deleted: bool = False) -> List[Role]:
        query = Role.query
        if not include_deleted:
            query = query.filter(Role.deleted_at.is_(None))
        return query.all()

    @staticmethod
    def get_role(role_id: int, include_deleted: bool = False) -> Optional[Role]:
        query = Role.query
        if not include_deleted:
            query = query.filter(Role.deleted_at.is_(None))
        return query.filter_by(id=role_id).first()

    @staticmethod
    def create_role(data: dict) -> Tuple[Optional[Role], Optional[str]]:
        name: Optional[str] = (data or {}).get("name")
        description: Optional[str] = (data or {}).get("description")
        if not name:
            return None, "'name' is required"
        existing = Role.query.filter_by(name=name).first()
        if existing:
            return None, "Role with this name already exists"
        role = Role(name=name, description=description)
        db.session.add(role)
        db.session.commit()
        return role, None

    @staticmethod
    def update_role(role_id: int, data: dict) -> Tuple[Optional[Role], Optional[str]]:
        role = RBACService.get_role(role_id)
        if not role:
            return None, "Role not found"
        name = (data or {}).get("name")
        description = (data or {}).get("description")
        if name and name != role.name:
            exists = Role.query.filter(Role.name == name, Role.id != role.id).first()
            if exists:
                return None, "Another role with this name already exists"
            role.name = name
        if description is not None:
            role.description = description
        db.session.commit()
        return role, None

    @staticmethod
    def delete_role(role_id: int) -> Tuple[bool, Optional[str]]:
        """Soft delete: mark role as deleted by setting deleted_at."""
        from datetime import datetime
        role = RBACService.get_role(role_id)
        if not role:
            return False, "Role not found"
        if role.deleted_at:
            return True, None
        role.deleted_at = datetime.utcnow()
        db.session.commit()
        return True, None

    @staticmethod
    def restore_role(role_id: int) -> Tuple[Optional[Role], Optional[str]]:
        role = RBACService.get_role(role_id, include_deleted=True)
        if not role:
            return None, "Role not found"
        if not role.deleted_at:
            return None, "Role is not deleted"
        role.deleted_at = None
        db.session.commit()
        return role, None

    @staticmethod
    def force_delete_role(role_id: int) -> Tuple[bool, Optional[str]]:
        role = RBACService.get_role(role_id, include_deleted=True)
        if not role:
            return False, "Role not found"
        role.permissions.clear()
        role.users.clear()
        db.session.commit()
        db.session.delete(role)
        db.session.commit()
        return True, None

    # Permissions
    @staticmethod
    def list_permissions(include_deleted: bool = False) -> List[Permission]:
        query = Permission.query
        if not include_deleted:
            query = query.filter(Permission.deleted_at.is_(None))
        return query.all()

    @staticmethod
    def get_permission(permission_id: int, include_deleted: bool = False) -> Optional[Permission]:
        query = Permission.query
        if not include_deleted:
            query = query.filter(Permission.deleted_at.is_(None))
        return query.filter_by(id=permission_id).first()

    @staticmethod
    def create_permission(data: dict) -> Tuple[Optional[Permission], Optional[str]]:
        name: Optional[str] = (data or {}).get("name")
        description: Optional[str] = (data or {}).get("description")
        if not name:
            return None, "'name' is required"
        existing = Permission.query.filter_by(name=name).first()
        if existing:
            return None, "Permission with this name already exists"
        perm = Permission(name=name, description=description)
        db.session.add(perm)
        db.session.commit()
        return perm, None

    @staticmethod
    def update_permission(permission_id: int, data: dict) -> Tuple[Optional[Permission], Optional[str]]:
        perm = RBACService.get_permission(permission_id)
        if not perm:
            return None, "Permission not found"
        name = (data or {}).get("name")
        description = (data or {}).get("description")
        if name and name != perm.name:
            exists = Permission.query.filter(Permission.name == name, Permission.id != perm.id).first()
            if exists:
                return None, "Another permission with this name already exists"
            perm.name = name
        if description is not None:
            perm.description = description
        db.session.commit()
        return perm, None

    @staticmethod
    def delete_permission(permission_id: int) -> Tuple[bool, Optional[str]]:
        """Soft delete: mark permission as deleted by setting deleted_at."""
        from datetime import datetime
        perm = RBACService.get_permission(permission_id)
        if not perm:
            return False, "Permission not found"
        if perm.deleted_at:
            return True, None
        perm.deleted_at = datetime.utcnow()
        db.session.commit()
        return True, None

    @staticmethod
    def restore_permission(permission_id: int) -> Tuple[Optional[Permission], Optional[str]]:
        perm = RBACService.get_permission(permission_id, include_deleted=True)
        if not perm:
            return None, "Permission not found"
        if not perm.deleted_at:
            return None, "Permission is not deleted"
        perm.deleted_at = None
        db.session.commit()
        return perm, None

    @staticmethod
    def force_delete_permission(permission_id: int) -> Tuple[bool, Optional[str]]:
        perm = RBACService.get_permission(permission_id, include_deleted=True)
        if not perm:
            return False, "Permission not found"
        # Remove from any roles then hard delete
        for role in list(perm.roles):
            role.permissions.remove(perm)
        db.session.commit()
        db.session.delete(perm)
        db.session.commit()
        return True, None

    # User-Role assignment
    @staticmethod
    def get_user_roles(user_id: int) -> Tuple[Optional[List[Role]], Optional[str]]:
        user = User.query.get(user_id)
        if not user:
            return None, "User not found"
        return list(user.roles), None

    @staticmethod
    def assign_role_to_user(user_id: int, role_id: int) -> Tuple[Optional[User], Optional[str]]:
        user = User.query.get(user_id)
        if not user:
            return None, "User not found"
        role = Role.query.get(role_id)
        if not role:
            return None, "Role not found"
        if role not in user.roles:
            user.roles.append(role)
            db.session.commit()
        return user, None

    @staticmethod
    def revoke_role_from_user(user_id: int, role_id: int) -> Tuple[Optional[User], Optional[str]]:
        user = User.query.get(user_id)
        if not user:
            return None, "User not found"
        role = Role.query.get(role_id)
        if not role:
            return None, "Role not found"
        if role in user.roles:
            user.roles.remove(role)
            db.session.commit()
        return user, None


