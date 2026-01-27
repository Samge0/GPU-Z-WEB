# Database Connection Management
import os
import aiosqlite
from pathlib import Path
from typing import Optional
from datetime import datetime
from zoneinfo import ZoneInfo
from backend.config import settings


class Database:
    """SQLite database connection manager with async support"""

    def __init__(self, db_path: Optional[str] = None):
        if db_path:
            self.db_path = Path(db_path)
        else:
            # Use DATABASE_PATH from config, or default to .cache/gpu_monitor.db
            db_path_setting = getattr(settings, 'DATABASE_PATH', '.cache/gpu_monitor.db')
            # If relative path, make it relative to project root
            if Path(db_path_setting).is_absolute():
                self.db_path = Path(db_path_setting)
            else:
                project_root = Path(__file__).parent.parent.parent
                self.db_path = project_root / db_path_setting
        # Ensure directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self) -> aiosqlite.Connection:
        """Get a new database connection (factory method)"""
        # Ensure directory exists before connecting (handles Docker volume mounts)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        return aiosqlite.connect(self.db_path)

    async def init_db_connection(self, conn: aiosqlite.Connection):
        """Initialize connection with pragmas"""
        # Set timeout for busy handling (helps with concurrent access)
        await conn.execute("PRAGMA busy_timeout=5000")
        # In Docker/containerized environments, WAL mode may cause I/O errors
        # Use TRUNCATE mode which is more compatible with network/volume mounts
        try:
            await conn.execute("PRAGMA journal_mode=TRUNCATE")
            await conn.execute("PRAGMA synchronous=FULL")
        except Exception as e:
            # If even TRUNCATE fails, try basic mode
            await conn.execute("PRAGMA journal_mode=DELETE")
            await conn.execute("PRAGMA synchronous=NORMAL")
        await conn.execute("PRAGMA foreign_keys=ON")

    async def init_db(self):
        """Initialize database tables"""
        async with self.get_connection() as conn:
            # Initialize connection pragmas
            await self.init_db_connection(conn)
            # Create gpu_sensor_history table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS gpu_sensor_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    gpu_id INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL,
                    temperature_c REAL,
                    temperature_max REAL,
                    fan_speed_percent INTEGER,
                    fan_speed_rpm INTEGER,
                    power_usage_w REAL,
                    power_limit_w REAL,
                    memory_used_mb INTEGER,
                    memory_free_mb INTEGER,
                    memory_percent INTEGER,
                    gpu_utilization INTEGER,
                    encoder_utilization INTEGER DEFAULT 0,
                    decoder_utilization INTEGER DEFAULT 0,
                    clock_core_mhz INTEGER,
                    clock_memory_mhz INTEGER,
                    demo_mode BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create app_config table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS app_config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    value_type TEXT NOT NULL,
                    description TEXT,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create indexes for performance
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_sensor_history_gpu_timestamp
                ON gpu_sensor_history(gpu_id, timestamp DESC)
            """)

            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_sensor_history_timestamp
                ON gpu_sensor_history(timestamp DESC)
            """)

            # Insert default config values
            default_configs = [
                ('collection_interval_ms', '3000', 'int', 'Data collection interval in milliseconds'),
                ('data_retention_days', str(settings.DATA_RETENTION_DAYS), 'int', 'Number of days to retain historical data'),
                ('enable_auto_cleanup', 'true', 'bool', 'Enable automatic data cleanup'),
                ('enable_auto_record', 'true', 'bool', 'Enable automatic GPU sensor data recording'),
            ]

            for key, value, value_type, description in default_configs:
                await conn.execute("""
                    INSERT OR IGNORE INTO app_config (key, value, value_type, description)
                    VALUES (?, ?, ?, ?)
                """, (key, value, value_type, description))

            await conn.commit()

    async def cleanup_old_data(self, retention_days: int):
        """Delete historical data older than retention_days"""
        async with self.get_connection() as conn:
            cursor = await conn.execute("""
                DELETE FROM gpu_sensor_history
                WHERE timestamp < datetime('now', '-' || ? || ' days')
            """, (retention_days,))
            deleted_count = cursor.rowcount
            await conn.commit()
            return deleted_count

    async def get_config(self, key: str, default=None):
        """Get a configuration value from database"""
        async with self.get_connection() as conn:
            cursor = await conn.execute("""
                SELECT key, value, value_type FROM app_config WHERE key = ?
            """, (key,))
            row = await cursor.fetchone()

            if row is None:
                return default

            _, value, value_type = row

            # Convert value based on type
            if value_type == 'int':
                return int(value)
            elif value_type == 'float':
                return float(value)
            elif value_type == 'bool':
                return value.lower() in ('true', '1', 'yes')
            else:
                return value

    async def set_config(self, key: str, value, value_type: str = None, description: str = None):
        """Set a configuration value in database"""
        # Determine value type if not provided
        if value_type is None:
            if isinstance(value, bool):
                value_type = 'bool'
                value = str(value).lower()
            elif isinstance(value, int):
                value_type = 'int'
                value = str(value)
            elif isinstance(value, float):
                value_type = 'float'
                value = str(value)
            else:
                value_type = 'str'
                value = str(value)

        # Use local time for updated_at instead of UTC CURRENT_TIMESTAMP
        tz_name = os.environ.get('TZ', 'UTC')
        updated_at = datetime.now(ZoneInfo(tz_name)).replace(tzinfo=None)

        async with self.get_connection() as conn:
            if description:
                await conn.execute("""
                    INSERT INTO app_config (key, value, value_type, description, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value = excluded.value,
                        value_type = excluded.value_type,
                        description = excluded.description,
                        updated_at = excluded.updated_at
                """, (key, value, value_type, description, updated_at))
            else:
                await conn.execute("""
                    INSERT INTO app_config (key, value, value_type, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value = excluded.value,
                        value_type = excluded.value_type,
                        updated_at = excluded.updated_at
                """, (key, value, value_type, updated_at))
            await conn.commit()
