
import statistics
from datetime import datetime, timedelta
from ..models import Metric

class StatisticsService:
    """
    A service for performing statistical calculations on metric data.
    """

    @staticmethod
    def calculate_stats(server_id: int, metric_name: str, days: int = 7):
        """
        Calculates the mean and standard deviation for a given metric over a 
        specified period.

        Args:
            server_id (int): The ID of the server.
            metric_name (str): The name of the metric (e.g., 'CPU Load (1min)').
            days (int): The number of past days to include in the calculation.

        Returns:
            dict: A dictionary containing 'mean' and 'std_dev', or None if 
                  insufficient data is available.
        """
        # 1. Define the time window for the query
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # 2. Query the database for the relevant metric data
        metric_data = Metric.query.filter(
            Metric.server_id == server_id,
            Metric.metric_type == metric_name,
            Metric.timestamp >= start_date
        ).all()

        # 3. Extract and convert values to float, ignoring non-numeric data
        values = []
        for record in metric_data:
            try:
                # Attempt to convert the metric value to a float
                values.append(float(record.value))
            except (ValueError, TypeError):
                # Ignore values that cannot be converted to float (e.g., 'OK', 'Failed')
                continue

        # 4. Perform calculations if enough data points exist
        # We need at least two data points to calculate standard deviation
        if len(values) < 2:
            return {
                "mean": None,
                "std_dev": None,
                "message": f"Insufficient data (found {len(values)} points) to calculate stats."
            }

        mean = statistics.mean(values)
        std_dev = statistics.stdev(values)

        return {
            "mean": mean,
            "std_dev": std_dev,
            "data_points_used": len(values)
        }
