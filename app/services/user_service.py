"""User Service."""
from datetime import datetime
from ..models.user import User
from ..extensions import db

class UserService:

    @staticmethod
    def get_all_users(include_deleted=False):
        """Gets all users, optionally including soft-deleted ones."""
        query = User.query
        if not include_deleted:
            query = query.filter(User.deleted_at.is_(None))
        return query.all()

    @staticmethod
    def get_user_by_id(user_id, include_deleted=False):
        """Gets a user by their ID, optionally including a soft-deleted one."""
        query = User.query
        if not include_deleted:
            query = query.filter(User.deleted_at.is_(None))
        return query.filter_by(id=user_id).first()

    def delete_user(self, user_id):
        """Soft deletes a user by setting the deleted_at timestamp."""
        user = self.get_user_by_id(user_id)
        if not user:
            return None, "User not found"
        
        user.deleted_at = datetime.utcnow()
        db.session.commit()
        return user, None

    def restore_user(self, user_id):
        """Restores a soft-deleted user by setting deleted_at to None."""
        user = self.get_user_by_id(user_id, include_deleted=True)
        if not user:
            return None, "User not found"
        
        if not user.deleted_at:
            return None, "User is not deleted"

        user.deleted_at = None
        db.session.commit()
        return user, None

    def force_delete_user(self, user_id):
        """Permanently deletes a user from the database."""
        user = self.get_user_by_id(user_id, include_deleted=True)
        if not user:
            return None, "User not found"
            
        db.session.delete(user)
        db.session.commit()
        return True, None
