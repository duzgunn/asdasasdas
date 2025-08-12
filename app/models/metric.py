from ..extensions import db
import datetime

class Metric(db.Model):
    """Model for storing server performance metrics."""
    __tablename__ = 'metrics'

    id = db.Column(db.Integer, primary_key=True)
    server_id = db.Column(db.Integer, db.ForeignKey('servers.id'), nullable=False)
    metric_type = db.Column(db.String(50), nullable=False)  # e.g., 'cpu_usage', 'memory_usage'
    value = db.Column(db.String(255), nullable=False)       # Storing value as string for flexibility
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    server = db.relationship('Server', backref=db.backref('metrics', lazy=True))

    def __repr__(self):
        return f'<Metric {self.metric_type} for Server {self.server_id} at {self.timestamp}>'
