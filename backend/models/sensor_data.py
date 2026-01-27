# Sensor Data Model
from pydantic import BaseModel


class GPUSensorData(BaseModel):
    gpu_id: int
    temperature_c: float
    temperature_max: float
    fan_speed_percent: int
    fan_speed_rpm: int
    power_usage_w: float
    power_limit_w: float
    memory_used_mb: int
    memory_free_mb: int
    memory_percent: int
    gpu_utilization: int
    clock_core_mhz: int
    clock_memory_mhz: int
    encoder_utilization: int
    decoder_utilization: int

    class Config:
        json_schema_extra = {
            "example": {
                "gpu_id": 0,
                "temperature_c": 65,
                "temperature_max": 93,
                "fan_speed_percent": 45,
                "fan_speed_rpm": 0,
                "power_usage_w": 180.5,
                "power_limit_w": 320.0,
                "memory_used_mb": 4096,
                "memory_free_mb": 6144,
                "memory_percent": 40,
                "gpu_utilization": 78,
                "clock_core_mhz": 1785,
                "clock_memory_mhz": 9501,
                "encoder_utilization": 0,
                "decoder_utilization": 0
            }
        }
