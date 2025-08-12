"""Template Service."""
from ..models.template import DeviceTemplate
from ..extensions import db

class TemplateService:

    @staticmethod
    def get_all_templates():
        """Returns all device templates."""
        return DeviceTemplate.query.all()

    @staticmethod
    def get_template_by_id(template_id):
        """Returns a single device template by its ID."""
        return DeviceTemplate.query.get(template_id)

    def delete_template(self, template_id):
        """Permanently deletes a device template and its associated metrics."""
        template = self.get_template_by_id(template_id)
        if not template:
            return None, "Template not found"

        # Due to cascade="all, delete-orphan", associated TemplateMetric objects
        # will be deleted automatically when the session is flushed.
        db.session.delete(template)
        db.session.commit()
        return True, None

    def delete_metric_from_template(self, metric_id):
        """Permanently deletes a single metric from a template."""
        from ..models.template import TemplateMetric
        metric = TemplateMetric.query.get(metric_id)
        if not metric:
            return None, "Metric not found"

        db.session.delete(metric)
        db.session.commit()
        return True, None

