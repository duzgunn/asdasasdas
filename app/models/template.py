"""Device Template and Template Metric Models."""
from ..extensions import db

class DeviceTemplate(db.Model):
    """Model for device templates that group metrics."""
    __tablename__ = 'device_templates'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    
    metrics = db.relationship('TemplateMetric', backref='template', lazy='dynamic', cascade="all, delete-orphan")

    def __repr__(self):
        return f'<DeviceTemplate {self.name}>'

class TemplateMetric(db.Model):
    """Model for metrics belonging to a device template."""
    __tablename__ = 'template_metrics'

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('device_templates.id'), nullable=False)
    
    name = db.Column(db.String(100), nullable=False)  # e.g., "CPU Load", "Memory Usage"
    oid = db.Column(db.String(255), nullable=False)   # The actual SNMP OID
    unit = db.Column(db.String(20), nullable=True)    # e.g., "%", "Bytes/sec", "C"
    is_table = db.Column(db.Boolean, default=False, nullable=False) # True if the metric is a table and requires a WALK
    is_counter = db.Column(db.Boolean, default=False, nullable=False) # True if the value is a counter that needs rate calculation
    value_map = db.Column(db.JSON, nullable=True)  # e.g., {"1": "up", "2": "down"}
    notes = db.Column(db.Text, nullable=True)         # Special instructions, e.g., for calculated metrics

    def __repr__(self):
        return f'<TemplateMetric {self.name} ({self.oid})>'
