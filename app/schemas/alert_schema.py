
from marshmallow import Schema, fields, validate
from ..models.alert import RuleType, AlertSeverity

class AlertRuleSchema(Schema):
    id = fields.Int(dump_only=True)
    metric_name = fields.Str(required=True)
    rule_type = fields.Enum(RuleType, required=True, description="STATIC or DYNAMIC")
    is_enabled = fields.Bool(missing=True)

    static_threshold_warning = fields.Float(allow_none=True)
    static_threshold_critical = fields.Float(allow_none=True)
    
    dynamic_sensitivity = fields.Str(validate=validate.OneOf(["low", "medium", "high"]), allow_none=True)
    calculated_threshold_warning = fields.Float(dump_only=True) # Calculated by the system
    calculated_threshold_critical = fields.Float(dump_only=True) # Calculated by the system

    override_threshold_warning = fields.Float(allow_none=True)
    override_threshold_critical = fields.Float(allow_none=True)

class AlertSchema(Schema):
    id = fields.Int(dump_only=True)
    rule_id = fields.Int(required=True)
    server_id = fields.Int(required=True)
    metric_name = fields.Str(required=True)
    triggered_value = fields.Str(required=True)
    severity = fields.Enum(AlertSeverity, required=True)
    timestamp = fields.DateTime(dump_only=True)
    is_resolved = fields.Bool(missing=False)
    resolved_at = fields.DateTime(allow_none=True)
