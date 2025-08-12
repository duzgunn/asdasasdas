
from dotenv import load_dotenv
load_dotenv()

from app import create_app, celery
from app.services.snmp_service import SNMPService
from app.services.statistics_service import StatisticsService
from app.models import Server, AlertRule, RuleType, Alert, AlertSeverity, Metric
from app.extensions import db

# Create a Flask app context to use the app's configuration
flask_app = create_app('dev')

@celery.task(name='tasks.collect_metrics_for_server')
def collect_metrics_for_server(server_id):
    """Celery task to collect all metrics defined in the server's template."""
    with flask_app.app_context():
        server = Server.query.get(server_id)
        if not server:
            print(f"[Task] Server with ID {server_id} not found.")
            return

        if not server.template:
            print(f"[Task] Server '{server.hostname}' has no assigned template. Skipping metric collection.")
            return

        print(f"[Task] Collecting metrics for '{server.hostname}' using template '{server.template.name}'")
        service = SNMPService()

        for metric_to_collect in server.template.metrics:
            # This task is only responsible for collecting the raw data and then checking for alerts.
            print(f"  - Collecting: {metric_to_collect.name} ({metric_to_collect.oid})")
            saved_metric, error = service.collect_and_save_metric(
                server_id=server.id,
                metric_type=metric_to_collect.name, # Use the name from the template as the metric_type
                oid_str=metric_to_collect.oid
            )
            if saved_metric:
                check_for_alerts.delay(saved_metric.id)

@celery.task(name='tasks.check_for_alerts')
def check_for_alerts(metric_id):
    """Checks a newly saved metric against its corresponding alert rule, if any."""
    with flask_app.app_context():
        metric = Metric.query.get(metric_id)
        if not metric:
            return

        rule = AlertRule.query.filter_by(metric_name=metric.metric_type, is_enabled=True).first()
        if not rule:
            return # No active rule for this metric

        try:
            metric_value = float(metric.value)
        except (ValueError, TypeError):
            return # Cannot evaluate non-numeric values

        # Determine which thresholds to use (override > calculated > static)
        crit_threshold = rule.override_threshold_critical or rule.calculated_threshold_critical or rule.static_threshold_critical
        warn_threshold = rule.override_threshold_warning or rule.calculated_threshold_warning or rule.static_threshold_warning

        triggered_severity = None
        if crit_threshold is not None and metric_value >= crit_threshold:
            triggered_severity = AlertSeverity.CRITICAL
        elif warn_threshold is not None and metric_value >= warn_threshold:
            triggered_severity = AlertSeverity.WARNING

        if triggered_severity:
            # Check if there is already an active (unresolved) alert for this rule and server
            existing_alert = Alert.query.filter_by(
                rule_id=rule.id, 
                server_id=metric.server_id, 
                is_resolved=False
            ).first()

            if not existing_alert:
                new_alert = Alert(
                    rule_id=rule.id,
                    server_id=metric.server_id,
                    metric_name=metric.metric_type,
                    triggered_value=str(metric_value),
                    severity=triggered_severity
                )
                db.session.add(new_alert)
                db.session.commit()
                print(f"[ALERT] New {triggered_severity.value} alert for '{metric.metric_type}' on server {metric.server_id}. Value: {metric_value}")

@celery.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """
    Sets up the periodic task to run every 30 seconds.
    """
    sender.add_periodic_task(
        30.0,  # Run every 30 seconds
        discover_servers_and_collect_metrics.s(),
        name='discover and collect metrics every 30 seconds'
    )
    sender.add_periodic_task(
        86400.0,  # Run every 24 hours (86400 seconds)
        update_all_dynamic_thresholds.s(),
        name='update dynamic thresholds every 24 hours'
    )

@celery.task(name='tasks.discover_servers_and_collect_metrics')
def discover_servers_and_collect_metrics():
    """
    Periodically discovers all servers from the DB and queues
    a collection task for each one.
    """
    with flask_app.app_context():
        servers = Server.query.all()
        print(f"[Discovery] Found {len(servers)} servers. Queueing collection tasks.")
        for server in servers:
            collect_metrics_for_server.delay(server.id)

@celery.task(name='tasks.update_all_dynamic_thresholds')
def update_all_dynamic_thresholds():
    """
    Periodically updates the calculated thresholds for all dynamic alert rules.
    """
    with flask_app.app_context():
        print("[Task] Starting update of dynamic alert thresholds...")
        dynamic_rules = AlertRule.query.filter_by(rule_type=RuleType.DYNAMIC, is_enabled=True).all()

        for rule in dynamic_rules:
            server_to_use = Server.query.first() # Simplified: use first server for stats
            if not server_to_use:
                print("  - Skipping rule calculation: No servers in DB.")
                continue

            print(f"  - Calculating for rule: '{rule.metric_name}' using server ID {server_to_use.id}")
            stats = StatisticsService.calculate_stats(server_to_use.id, rule.metric_name)

            if stats and stats['mean'] is not None and stats['std_dev'] is not None:
                sensitivity_multiplier = {"low": 3, "medium": 2.5, "high": 2}
                multiplier = sensitivity_multiplier.get(rule.dynamic_sensitivity, 2)

                rule.calculated_threshold_warning = stats['mean'] + (multiplier * stats['std_dev'])
                rule.calculated_threshold_critical = stats['mean'] + ((multiplier + 1) * stats['std_dev'])
                print(f"    - New thresholds for '{rule.metric_name}': Warn={rule.calculated_threshold_warning:.2f}, Crit={rule.calculated_threshold_critical:.2f}")
            else:
                print(f"    - Could not calculate new thresholds for '{rule.metric_name}'. Reason: {stats.get('message')}")

        db.session.commit()
        print("[Task] Dynamic alert threshold update finished.")
