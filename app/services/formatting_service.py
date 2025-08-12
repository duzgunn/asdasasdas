
import re

class FormattingService:
    """
    A service dedicated to formatting raw metric values into human-readable strings.
    """

    @staticmethod
    def format_value(metric, raw_value):
        """
        Formats a raw value based on the metric's properties (e.g., value_map).

        Args:
            metric (TemplateMetric): The metric object that defines how to format the value.
            raw_value (str): The raw value received from the SNMP agent.

        Returns:
            str: The formatted, human-readable value.
        """
        if raw_value is None:
            return "N/A"

        # 1. Check for a value_map first
        if metric.value_map:
            # The raw_value might have extra characters, so we try to find the key.
            # For example, raw_value could be '2' or 'INTEGER: 2'.
            # We extract the number from the string to use as the key.
            match = re.search(r'\d+', str(raw_value))
            if match:
                key = match.group(0)
                if key in metric.value_map:
                    return metric.value_map[key]

        # 2. Check for specific formatters based on metric name or unit
        if "uptime" in metric.name.lower():
            return FormattingService._format_timeticks(raw_value)
        if metric.unit and metric.unit.lower() in ["kb", "bytes", "b"]:
            return FormattingService._format_bytes(raw_value, unit=metric.unit.lower())

        # 3. If no specific formatting is found, return the raw value as a string.

        # 3. If no specific formatting is found, return the raw value as a string.
        return str(raw_value)

    @staticmethod
    def _format_timeticks(timeticks):
        """
        Converts SNMP timeticks (hundredths of a second) into a human-readable string.
        """
        if not isinstance(timeticks, (int, float)):
            try:
                timeticks = int(timeticks)
            except (ValueError, TypeError):
                return str(timeticks) # Return original if conversion fails

        total_seconds = timeticks / 100
        days, remainder = divmod(total_seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)

        parts = []
        if days > 0:
            parts.append(f"{int(days)}d")
        if hours > 0:
            parts.append(f"{int(hours)}h")
        if minutes > 0:
            parts.append(f"{int(minutes)}m")
        if seconds > 0 or not parts:
            parts.append(f"{int(seconds)}s")

        return " ".join(parts)

    @staticmethod
    def _format_bytes(value_str, unit='bytes'):
        """
        Converts a value in bytes, KB, etc., to the most appropriate human-readable unit.
        """
        try:
            value = float(value_str)
        except (ValueError, TypeError):
            return str(value_str) # Return original if conversion fails

        # Normalize to bytes first
        if unit == 'kb':
            value *= 1024
        elif unit == 'mb':
            value *= 1024**2
        # Add other units like GB, TB if necessary

        if value is None:
            return "N/A"

        power = 1024
        n = 0
        power_labels = {0: 'B', 1: 'KB', 2: 'MB', 3: 'GB', 4: 'TB'}
        
        while value >= power and n < len(power_labels) -1 :
            value /= power
            n += 1
            
        return f"{value:.2f} {power_labels[n]}"
