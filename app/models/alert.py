
from ..extensions import db
from sqlalchemy.dialects.postgresql import JSONB
import enum

class AlertSeverity(enum.Enum):
    WARNING = 'warning'
    CRITICAL = 'critical'

class RuleType(enum.Enum):
    STATIC = 'static'
    DYNAMIC = 'dynamic'

class Alert(db.Model):
    """Model to store triggered alerts."""
    __tablename__ = 'alerts'

    id = db.Column(db.Integer, primary_key=True)
    rule_id = db.Column(db.Integer, db.ForeignKey('alert_rules.id'), nullable=False)
    server_id = db.Column(db.Integer, db.ForeignKey('servers.id'), nullable=False)
    metric_name = db.Column(db.String(100), nullable=False)
    triggered_value = db.Column(db.String(255), nullable=False)
    severity = db.Column(db.Enum(AlertSeverity), nullable=False)
    timestamp = db.Column(db.DateTime, server_default=db.func.now())
    is_resolved = db.Column(db.Boolean, default=False, nullable=False)
    resolved_at = db.Column(db.DateTime, nullable=True)

    server = db.relationship('Server', backref=db.backref('alerts', lazy=True))

    def __repr__(self):
        return f'<Alert {self.metric_name} on {self.server.hostname} ({self.severity.value})>'

class AlertRule(db.Model):
    """Model for defining alert rules, supporting static and dynamic thresholds."""
    __tablename__ = 'alert_rules'

    id = db.Column(db.Integer, primary_key=True)
    metric_name = db.Column(db.String(100), nullable=False, unique=True) # One rule per metric type for simplicity
    rule_type = db.Column(db.Enum(RuleType), nullable=False, default=RuleType.STATIC)
    is_enabled = db.Column(db.Boolean, default=True, nullable=False)

    # --- Static Thresholds ---
    static_threshold_warning = db.Column(db.Float, nullable=True)
    static_threshold_critical = db.Column(db.Float, nullable=True)
    # Operator could be '>', '<', '='. For now, we assume '>'

    # --- Dynamic Thresholds ---
    # These would be calculated and updated periodically by a Celery task
    dynamic_sensitivity = db.Column(db.String(50), nullable=True) # e.g., 'medium'
    calculated_threshold_warning = db.Column(db.Float, nullable=True)
    calculated_threshold_critical = db.Column(db.Float, nullable=True)

    # --- User Override ---
    override_threshold_warning = db.Column(db.Float, nullable=True)
    override_threshold_critical = db.Column(db.Float, nullable=True)

    alerts = db.relationship('Alert', backref='rule', lazy='dynamic')

    def __repr__(self):
        return f'<AlertRule for {self.metric_name} ({self.rule_type.value})>'
