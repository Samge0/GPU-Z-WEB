# History Service - Query historical GPU sensor data
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from backend.database.database import Database


class HistoryService:
    """Service for querying historical GPU sensor data"""

    # All available metrics
    ALL_METRICS = [
        'temperature_c', 'temperature_max',
        'fan_speed_percent', 'fan_speed_rpm',
        'power_usage_w', 'power_limit_w',
        'memory_used_mb', 'memory_free_mb', 'memory_percent',
        'gpu_utilization', 'encoder_utilization', 'decoder_utilization',
        'clock_core_mhz', 'clock_memory_mhz'
    ]

    def __init__(self):
        self.db = Database()

    async def get_sensor_history(
        self,
        gpu_id: int,
        start_time: datetime,
        end_time: datetime,
        metrics: Optional[List[str]] = None,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Query historical sensor data for a specific GPU

        Args:
            gpu_id: GPU ID
            start_time: Start of time range
            end_time: End of time range
            metrics: List of metrics to retrieve (default: all)
            limit: Maximum number of records to return

        Returns:
            List of sensor data records
        """
        if metrics is None:
            metrics = self.ALL_METRICS

        # Build query with dynamic field selection
        fields = ['timestamp'] + [m for m in metrics if m in self.ALL_METRICS]

        query = f"""
            SELECT {', '.join(fields)}
            FROM gpu_sensor_history
            WHERE gpu_id = ? AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """

        if limit:
            query += f" LIMIT {limit}"

        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, (gpu_id, start_time, end_time))
            rows = await cursor.fetchall()

            # Convert to list of dictionaries
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in rows]

    async def get_latest_metrics(
        self,
        gpu_id: int,
        limit: int = 100
    ) -> List[Dict]:
        """
        Get the most recent sensor data for a GPU

        Args:
            gpu_id: GPU ID
            limit: Maximum number of records (default: 100)

        Returns:
            List of sensor data records, most recent first
        """
        async with self.db.get_connection() as conn:
            query = """
                SELECT * FROM gpu_sensor_history
                WHERE gpu_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """
            cursor = await conn.execute(query, (gpu_id, limit))
            rows = await cursor.fetchall()

            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in rows]

    async def get_aggregated_stats(
        self,
        gpu_id: int,
        metric: str,
        interval: str = 'hour',
        limit: int = 168
    ) -> List[Dict]:
        """
        Get aggregated statistics for a metric over time

        Args:
            gpu_id: GPU ID
            metric: Metric name (e.g., 'temperature_c')
            interval: Aggregation interval ('hour' or 'day')
            limit: Maximum number of aggregated records

        Returns:
            List of aggregated statistics with time_bucket, avg, min, max
        """
        if metric not in self.ALL_METRICS:
            raise ValueError(f"Invalid metric: {metric}")

        # Time bucket format based on interval
        if interval == 'hour':
            time_format = "%Y-%m-%d %H:00:00"
        elif interval == 'day':
            time_format = "%Y-%m-%d"
        else:
            raise ValueError(f"Invalid interval: {interval}")

        query = f"""
            SELECT
                strftime('{time_format}', timestamp) as time_bucket,
                AVG({metric}) as avg_value,
                MIN({metric}) as min_value,
                MAX({metric}) as max_value,
                COUNT(*) as sample_count
            FROM gpu_sensor_history
            WHERE gpu_id = ?
            GROUP BY time_bucket
            ORDER BY time_bucket DESC
            LIMIT ?
        """

        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, (gpu_id, limit))
            rows = await cursor.fetchall()

            return [
                {
                    'time_bucket': row[0],
                    'avg_value': round(row[1], 2) if row[1] is not None else None,
                    'min_value': row[2],
                    'max_value': row[3],
                    'sample_count': row[4]
                }
                for row in rows
            ]

    async def get_gpu_stats_summary(self, gpu_id: int, hours: int = 24) -> Dict:
        """
        Get statistical summary for a GPU over the specified time period

        Args:
            gpu_id: GPU ID
            hours: Number of hours to look back (default: 24)

        Returns:
            Dictionary with min/max/avg values for key metrics
        """
        # Use local time from TZ env var instead of UTC
        from zoneinfo import ZoneInfo
        import os
        tz_name = os.environ.get('TZ', 'UTC')
        local_tz = ZoneInfo(tz_name)
        start_time = datetime.now(local_tz).replace(tzinfo=None) - timedelta(hours=hours)

        query = """
            SELECT
                AVG(temperature_c) as avg_temp,
                MAX(temperature_c) as max_temp,
                AVG(power_usage_w) as avg_power,
                MAX(power_usage_w) as max_power,
                AVG(gpu_utilization) as avg_util,
                MAX(gpu_utilization) as max_util,
                AVG(fan_speed_percent) as avg_fan,
                MAX(fan_speed_percent) as max_fan,
                COUNT(*) as sample_count
            FROM gpu_sensor_history
            WHERE gpu_id = ? AND timestamp >= ?
        """

        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, (gpu_id, start_time))
            row = await cursor.fetchone()

            if row and row[8] > 0:  # sample_count > 0
                return {
                    'gpu_id': gpu_id,
                    'period_hours': hours,
                    'sample_count': row[8],
                    'temperature': {
                        'avg': round(row[0], 1) if row[0] else None,
                        'max': row[1]
                    },
                    'power': {
                        'avg': round(row[2], 1) if row[2] else None,
                        'max': round(row[3], 1) if row[3] else None
                    },
                    'utilization': {
                        'avg': round(row[4], 1) if row[4] else None,
                        'max': row[5]
                    },
                    'fan': {
                        'avg': round(row[6], 1) if row[6] else None,
                        'max': row[7]
                    }
                }
            return {
                'gpu_id': gpu_id,
                'period_hours': hours,
                'sample_count': 0,
                'error': 'No data available for the specified period'
            }

    async def get_available_gpus(self) -> List[int]:
        """Get list of GPU IDs that have historical data"""
        async with self.db.get_connection() as conn:
            cursor = await conn.execute("""
                SELECT DISTINCT gpu_id FROM gpu_sensor_history ORDER BY gpu_id
            """)
            rows = await cursor.fetchall()
            return [row[0] for row in rows]

    async def get_data_range(self, gpu_id: int) -> Dict:
        """Get the time range of available data for a GPU"""
        async with self.db.get_connection() as conn:
            cursor = await conn.execute("""
                SELECT
                    MIN(timestamp) as first_record,
                    MAX(timestamp) as last_record,
                    COUNT(*) as total_records
                FROM gpu_sensor_history
                WHERE gpu_id = ?
            """, (gpu_id,))
            row = await cursor.fetchone()

            if row and row[2] > 0:
                return {
                    'gpu_id': gpu_id,
                    'first_record': row[0],
                    'last_record': row[1],
                    'total_records': row[2]
                }
            return {
                'gpu_id': gpu_id,
                'first_record': None,
                'last_record': None,
                'total_records': 0
            }
