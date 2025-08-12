"""
TokenBlacklist Model

This model stores the JTI (JWT ID) of tokens that have been blacklisted,
effectively invalidating them.
"""
from ..extensions import db
import datetime

class TokenBlacklist(db.Model):
    """Token Blacklist model for storing invalidated JWT tokens."""
    __tablename__ = 'token_blacklist'

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(36), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.datetime.utcnow)

    def __repr__(self):
        return f'<TokenBlacklist jti={self.jti}>'
