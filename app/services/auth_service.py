"""Authentication Service."""
from ..models.user import User
from ..models.token_blacklist import TokenBlacklist
from ..extensions import db

class AuthService:

    def register_user(self, data):
        """Register a new user."""
        if User.find_by_username(data.get('username')):
            return None, 'User with that username already exists.'

        user = User(
            username=data.get('username'),
        )
        user.set_password(data.get('password'))
        db.session.add(user)
        db.session.commit()
        return user, None

    @staticmethod
    def logout_user(jti):
        """Blacklist a JWT token."""
        try:
            blacklisted_token = TokenBlacklist(jti=jti)
            db.session.add(blacklisted_token)
            db.session.commit()
            return {"message": "Successfully logged out."}, None
        except Exception as e:
            # In case of a database error, rollback the session
            db.session.rollback()
            return None, f"Could not blacklist token: {str(e)}"

    @staticmethod
    def find_by_username(username):
        return User.find_by_username(username)

    @staticmethod
    def is_token_blacklisted(jti):
        """Check if a token has been blacklisted."""
        return TokenBlacklist.query.filter_by(jti=jti).first() is not None
