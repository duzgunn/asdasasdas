
from ..models.alert import AlertRule
from ..extensions import db
from sqlalchemy.exc import IntegrityError

class AlertService:

    @staticmethod
    def get_all_rules():
        """Gets all alert rules."""
        return AlertRule.query.all()

    @staticmethod
    def get_rule_by_id(rule_id):
        """Gets a single alert rule by its ID."""
        return AlertRule.query.get(rule_id)

    @staticmethod
    def create_alert_rule(data):
        """
        Creates a new alert rule.
        Handles potential unique constraint errors for metric_name.
        """
        # Basic validation
        if not data.get('metric_name') or not data.get('rule_type'):
            return None, "metric_name and rule_type are required."

        new_rule = AlertRule(**data)
        
        db.session.add(new_rule)
        try:
            db.session.commit()
            return new_rule, None
        except IntegrityError:
            db.session.rollback()
            return None, f"An alert rule for metric '{data.get('metric_name')}' already exists."
        except Exception as e:
            db.session.rollback()
            return None, f"An unexpected error occurred: {str(e)}"

    @staticmethod
    def update_alert_rule(rule_id, data):
        """
        Updates an existing alert rule.
        """
        rule = AlertRule.query.get(rule_id)
        if not rule:
            return None, "Alert rule not found."

        # Prevent changing the metric_name to avoid complexity
        if 'metric_name' in data and data['metric_name'] != rule.metric_name:
            return None, "Changing the metric_name of an existing rule is not allowed."

        for key, value in data.items():
            if hasattr(rule, key):
                setattr(rule, key, value)
        
        try:
            db.session.commit()
            return rule, None
        except Exception as e:
            db.session.rollback()
            return None, f"An unexpected error occurred: {str(e)}"

    @staticmethod
    def delete_alert_rule(rule_id):
        """
        Deletes an alert rule.
        """
        rule = AlertRule.query.get(rule_id)
        if not rule:
            return None, "Alert rule not found."

        # Check for associated alerts before deleting?
        # For now, we allow deletion. Cascading might be needed.
        db.session.delete(rule)
        db.session.commit()
        return True, None
