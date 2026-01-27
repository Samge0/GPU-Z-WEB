# Scheduler Service - Manages periodic data collection tasks
import os
from datetime import datetime
from zoneinfo import ZoneInfo
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from backend.services.gpu_service import GPUService
from backend.database.database import Database


def _get_scheduler_timezone():
    """Get timezone from TZ env var, fallback to UTC"""
    tz = os.environ.get('TZ')
    return tz if tz else 'UTC'


class SchedulerService:
    """Manages scheduled tasks for GPU data collection and cleanup"""

    def __init__(self):
        # Use timezone from TZ env var if set, otherwise UTC
        self.tz_name = _get_scheduler_timezone()
        self.tz = ZoneInfo(self.tz_name)
        self.scheduler = AsyncIOScheduler(timezone=self.tz)
        self.gpu_service = GPUService()
        self.db = Database()
        self.collection_job = None
        self.is_running = False

    async def start(self):
        """Start the scheduler and initialize jobs"""
        if self.is_running:
            return

        # Initialize database
        await self.db.init_db()

        # Get collection interval from config (default 3 seconds)
        interval_ms = await self.db.get_config('collection_interval_ms', 3000)
        interval_seconds = interval_ms // 1000

        # Add sensor data collection job
        self.collection_job = self.scheduler.add_job(
            self._collect_sensor_data,
            trigger=IntervalTrigger(seconds=interval_seconds, timezone=self.tz),
            id='sensor_collection',
            name='GPU Sensor Data Collection',
            replace_existing=True
        )

        # Add daily data cleanup job (runs at 3 AM local time)
        self.scheduler.add_job(
            self._cleanup_old_data,
            trigger=CronTrigger(hour=3, minute=0, timezone=self.tz),
            id='data_cleanup',
            name='Historical Data Cleanup',
            replace_existing=True
        )

        self.scheduler.start()
        self.is_running = True
        print(f"Scheduler started. Collection interval: {interval_seconds}s")

    def stop(self):
        """Stop the scheduler"""
        if self.is_running:
            self.scheduler.shutdown(wait=False)
            self.is_running = False
            print("Scheduler stopped")

    async def _collect_sensor_data(self):
        """Collect sensor data from all GPUs and save to database"""
        try:
            # Check if auto recording is enabled
            enable_record = await self.db.get_config('enable_auto_record', True)
            if not enable_record:
                # Auto recording is disabled, skip data collection
                return

            sensors = self.gpu_service.get_all_sensors()
            # Use naive datetime (no timezone info) to store local time directly
            # Otherwise aiosqlite will convert to UTC automatically
            timestamp = datetime.now(self.tz).replace(tzinfo=None)

            async with self.db.get_connection() as conn:
                for sensor in sensors:
                    await conn.execute("""
                        INSERT INTO gpu_sensor_history (
                            gpu_id, timestamp, temperature_c, temperature_max,
                            fan_speed_percent, fan_speed_rpm, power_usage_w,
                            power_limit_w, memory_used_mb, memory_free_mb,
                            memory_percent, gpu_utilization, encoder_utilization,
                            decoder_utilization, clock_core_mhz, clock_memory_mhz,
                            demo_mode, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        sensor.gpu_id,
                        timestamp,
                        sensor.temperature_c,
                        sensor.temperature_max,
                        sensor.fan_speed_percent,
                        sensor.fan_speed_rpm,
                        sensor.power_usage_w,
                        sensor.power_limit_w,
                        sensor.memory_used_mb,
                        sensor.memory_free_mb,
                        sensor.memory_percent,
                        sensor.gpu_utilization,
                        sensor.encoder_utilization,
                        sensor.decoder_utilization,
                        sensor.clock_core_mhz,
                        sensor.clock_memory_mhz,
                        self.gpu_service.is_demo_mode(),
                        timestamp
                    ))
                await conn.commit()

            print(f"[{timestamp.strftime('%Y-%m-%d %H:%M:%S')}] Collected data for {len(sensors)} GPU(s)")

        except Exception as e:
            print(f"Error collecting sensor data: {e}")

    async def _cleanup_old_data(self):
        """Clean up historical data older than retention period"""
        try:
            retention_days = await self.db.get_config('data_retention_days', 30)
            enable_cleanup = await self.db.get_config('enable_auto_cleanup', True)

            if not enable_cleanup:
                print("Auto cleanup is disabled")
                return

            deleted_count = await self.db.cleanup_old_data(retention_days)
            print(f"Cleaned up {deleted_count} old records (older than {retention_days} days)")

        except Exception as e:
            print(f"Error during data cleanup: {e}")

    async def update_collection_interval(self, interval_ms: int):
        """Update the data collection interval dynamically"""
        if interval_ms < 1000:
            interval_ms = 1000
        elif interval_ms > 60000:
            interval_ms = 60000

        interval_seconds = interval_ms // 1000

        # Update job schedule
        if self.collection_job:
            self.scheduler.reschedule_job(
                'sensor_collection',
                trigger=IntervalTrigger(seconds=interval_seconds, timezone=self.tz)
            )

        # Update config in database
        await self.db.set_config('collection_interval_ms', interval_ms, 'int')

        print(f"Collection interval updated to {interval_seconds}s")

    async def get_status(self) -> dict:
        """Get scheduler status"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run_time': job.next_run_time.isoformat() if job.next_run_time else None
            })

        return {
            'running': self.is_running,
            'jobs': jobs,
            'collection_interval_ms': await self.db.get_config('collection_interval_ms', 3000),
            'data_retention_days': await self.db.get_config('data_retention_days', 30)
        }

    async def trigger_collection(self):
        """Manually trigger a data collection"""
        await self._collect_sensor_data()

    async def trigger_cleanup(self):
        """Manually trigger a data cleanup"""
        await self._cleanup_old_data()
