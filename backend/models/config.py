# Configuration Models
from pydantic import BaseModel, Field
from typing import Optional


class AppConfigResponse(BaseModel):
    """Response model for application configuration"""
    collection_interval_ms: int = Field(description="Data collection interval in milliseconds")
    data_retention_days: int = Field(description="Number of days to retain historical data")
    scheduler_running: bool = Field(description="Whether the scheduler is running")


class AppConfigUpdate(BaseModel):
    """Request model for updating configuration"""
    key: str = Field(description="Configuration key to update")
    value: str = Field(description="New value for the configuration")


class SchedulerStatus(BaseModel):
    """Response model for scheduler status"""
    running: bool
    collection_interval_ms: int
    data_retention_days: int
    jobs: list


class DataRangeResponse(BaseModel):
    """Response model for data range query"""
    gpu_id: int
    first_record: Optional[str]
    last_record: Optional[str]
    total_records: int
