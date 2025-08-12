"""OID Model."""
from ..extensions import db

class OID(db.Model):
    __tablename__ = 'oids'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    oid_string = db.Column(db.String(255), nullable=False)
    server_id = db.Column(db.Integer, db.ForeignKey('servers.id'), nullable=False)
