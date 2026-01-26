# GPU Info Data Model
from pydantic import BaseModel


class GPUInfo(BaseModel):
    gpu_id: int
    name: str
    bios_version: str
    device_id: str
    driver_version: str
    total_memory_mb: int
    cuda_capability: str
    cuda_version: str = "Unknown"

    class Config:
        json_schema_extra = {
            "example": {
                "gpu_id": 0,
                "name": "NVIDIA GeForce RTX 3080",
                "bios_version": "94.00.5E.00.80",
                "device_id": "0000:01:00.0",
                "driver_version": "531.18",
                "total_memory_mb": 10240,
                "cuda_capability": "8.6",
                "cuda_version": "13.1",
            }
        }
