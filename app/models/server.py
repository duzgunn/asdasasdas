"""Server Model."""
from ..extensions import db

class Server(db.Model):
    __tablename__ = 'servers'

    id = db.Column(db.Integer, primary_key=True)
    hostname = db.Column(db.String(100), unique=True, nullable=False)
    ip_address = db.Column(db.String(45), unique=True, nullable=False)
    
    # Foreign key to link to the DeviceTemplate
    template_id = db.Column(db.Integer, db.ForeignKey('device_templates.id'), nullable=True)
    template = db.relationship('DeviceTemplate', backref='servers')

    # SNMP Credentials - Kept on the server for individual overrides if needed
    snmp_version = db.Column(db.String(10), nullable=False, default='v2c')
    snmp_port = db.Column(db.Integer, nullable=True, default=161)
    snmp_community = db.Column(db.String(50), nullable=True, default='public')
    snmp_username = db.Column(db.String(50), nullable=True)
    snmp_auth_key = db.Column(db.String(50), nullable=True)
    snmp_priv_key = db.Column(db.String(50), nullable=True)

    # Soft delete column
    deleted_at = db.Column(db.DateTime, nullable=True, default=None)

    def __repr__(self):
        return f'<Server {self.hostname}>'