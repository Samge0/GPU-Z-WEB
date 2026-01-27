# History API Routes
from fastapi import APIRouter, Query, HTTPException, Request
from datetime import datetime, timedelta
from typing import Optional, List
from zoneinfo import ZoneInfo
import os
from backend.services.history_service import HistoryService
from backend.services.scheduler_service import SchedulerService
from pydantic import BaseModel


def _get_local_timezone():
    """Get timezone from TZ env var, fallback to UTC"""
    tz = os.environ.get('TZ')
    return ZoneInfo(tz) if tz else ZoneInfo('UTC')


# Request/Response models
class ConfigUpdate(BaseModel):
    key: str
    value: str


router = APIRouter(prefix="/history", tags=["History"])
history_service = HistoryService()


def get_scheduler_service(request: Request) -> SchedulerService:
    """Get the scheduler service from app state"""
    scheduler = getattr(request.app.state, 'scheduler', None)
    if not scheduler:
        raise HTTPException(status_code=503, detail="Scheduler service not available")
    return scheduler


@router.get("/sensors/{gpu_id}")
async def get_sensor_history(
    gpu_id: int,
    start: Optional[datetime] = Query(default=None, description="Start time (ISO format)"),
    end: Optional[datetime] = Query(default=None, description="End time (ISO format)"),
    metrics: Optional[str] = Query(
        default="temperature_c,fan_speed_percent,power_usage_w,memory_percent,gpu_utilization,clock_core_mhz",
        description="Comma-separated list of metrics"
    ),
    limit: Optional[int] = Query(default=None, ge=1, le=10000, description="Maximum records to return")
):
    """
    Get historical sensor data for a specific GPU

    Default time range: last 1 hour if not specified
    Default metrics: temperature, fan, power, memory, utilization, core clock
    """
    try:
        # Get local timezone (from TZ env var)
        local_tz = _get_local_timezone()

        # Set default time range if not provided (use local time, not UTC)
        if not end:
            end = datetime.now(local_tz).replace(tzinfo=None)
        if not start:
            start = end - timedelta(hours=1)

        # Parse metrics
        metric_list = metrics.split(',') if metrics else None

        data = await history_service.get_sensor_history(
            gpu_id=gpu_id,
            start_time=start,
            end_time=end,
            metrics=metric_list,
            limit=limit
        )

        return {
            "gpu_id": gpu_id,
            "start_time": start.isoformat(),
            "end_time": end.isoformat(),
            "metrics": metric_list or history_service.ALL_METRICS,
            "data": data,
            "count": len(data)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors/{gpu_id}/latest")
async def get_latest_sensors(
    gpu_id: int,
    limit: int = Query(default=100, ge=1, le=1000, description="Number of recent records")
):
    """Get the most recent sensor data for a GPU"""
    try:
        data = await history_service.get_latest_metrics(gpu_id, limit)
        return {
            "gpu_id": gpu_id,
            "limit": limit,
            "data": data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors/{gpu_id}/stats")
async def get_gpu_stats(
    gpu_id: int,
    hours: int = Query(default=24, ge=1, le=720, description="Number of hours to analyze")
):
    """Get statistical summary for a GPU over the specified time period"""
    try:
        stats = await history_service.get_gpu_stats_summary(gpu_id, hours)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors/{gpu_id}/aggregated")
async def get_aggregated_data(
    gpu_id: int,
    metric: str = Query(default="temperature_c", description="Metric to aggregate"),
    interval: str = Query(default="hour", description="Aggregation interval (hour/day)"),
    limit: int = Query(default=168, ge=1, le=1000, description="Number of aggregated records")
):
    """Get aggregated statistics for a metric over time (useful for long time ranges)"""
    try:
        data = await history_service.get_aggregated_stats(gpu_id, metric, interval, limit)
        return {
            "gpu_id": gpu_id,
            "metric": metric,
            "interval": interval,
            "data": data
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/gpus")
async def get_available_gpus():
    """Get list of GPU IDs that have historical data"""
    try:
        gpu_ids = await history_service.get_available_gpus()
        return {
            "gpu_ids": gpu_ids,
            "count": len(gpu_ids)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/range/{gpu_id}")
async def get_data_range(gpu_id: int):
    """Get the time range of available data for a GPU"""
    try:
        range_info = await history_service.get_data_range(gpu_id)
        return range_info
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Configuration endpoints
@router.get("/config")
async def get_config(request: Request):
    """Get all application configuration"""
    try:
        scheduler_service = get_scheduler_service(request)
        status = await scheduler_service.get_status()

        # Get enable_auto_cleanup and enable_auto_record from database
        from backend.database.database import Database
        db = Database()
        enable_cleanup = await db.get_config('enable_auto_cleanup', True)
        enable_record = await db.get_config('enable_auto_record', True)

        return {
            "collection_interval_ms": status["collection_interval_ms"],
            "data_retention_days": status["data_retention_days"],
            "enable_auto_cleanup": enable_cleanup,
            "enable_auto_record": enable_record,
            "scheduler_running": status["running"]
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/config")
async def update_config(request: Request, config: ConfigUpdate):
    """
    Update application configuration

    Supported keys:
    - collection_interval_ms: Data collection interval (1000-60000 ms)
    - data_retention_days: Days to retain data (1-365)
    - enable_auto_cleanup: Enable automatic cleanup (true/false)
    - enable_auto_record: Enable automatic GPU data recording (true/false)
    """
    try:
        scheduler_service = get_scheduler_service(request)
        key = config.key
        value = config.value

        # Validate and update based on key
        if key == "collection_interval_ms":
            interval_ms = int(value)
            if interval_ms < 1000 or interval_ms > 60000:
                raise HTTPException(status_code=400, detail="Interval must be between 1000 and 60000 ms")
            await scheduler_service.update_collection_interval(interval_ms)

        elif key == "data_retention_days":
            days = int(value)
            if days < 1 or days > 365:
                raise HTTPException(status_code=400, detail="Retention days must be between 1 and 365")
            from backend.database.database import Database
            db = Database()
            await db.set_config(key, days, 'int')

        elif key == "enable_auto_cleanup":
            if value.lower() not in ('true', 'false', '1', '0'):
                raise HTTPException(status_code=400, detail="Value must be true or false")
            from backend.database.database import Database
            db = Database()
            await db.set_config(key, value.lower() in ('true', '1'), 'bool')

        elif key == "enable_auto_record":
            if value.lower() not in ('true', 'false', '1', '0'):
                raise HTTPException(status_code=400, detail="Value must be true or false")
            from backend.database.database import Database
            db = Database()
            await db.set_config(key, value.lower() in ('true', '1'), 'bool')

        else:
            raise HTTPException(status_code=400, detail=f"Unknown config key: {key}")

        return {"status": "updated", "key": key, "value": value}

    except HTTPException:
        raise
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid value type")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/trigger/collection")
async def trigger_collection(request: Request):
    """Manually trigger a data collection"""
    try:
        scheduler_service = get_scheduler_service(request)
        await scheduler_service.trigger_collection()
        return {"status": "triggered", "action": "data_collection"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/trigger/cleanup")
async def trigger_cleanup(request: Request):
    """Manually trigger a data cleanup"""
    try:
        scheduler_service = get_scheduler_service(request)
        await scheduler_service.trigger_cleanup()
        return {"status": "triggered", "action": "data_cleanup"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/scheduler/status")
async def get_scheduler_status(request: Request):
    """Get scheduler status and job information"""
    try:
        scheduler_service = get_scheduler_service(request)
        status = await scheduler_service.get_status()
        return status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
