# GPU Monitor Service
from typing import List, Dict
from backend.services.nvidia_service import NVMLService
from backend.models.gpu_info import GPUInfo
from backend.models.sensor_data import GPUSensorData


class GPUService:
    def __init__(self):
        self.nvml = NVMLService()

    def has_gpu(self) -> bool:
        return self.nvml.has_gpu

    def is_demo_mode(self) -> bool:
        return self.nvml.is_demo_mode()

    def enable_demo_mode(self):
        self.nvml.enable_demo_mode()

    def disable_demo_mode(self):
        self.nvml.disable_demo_mode()

    def get_all_gpus_info(self) -> List[GPUInfo]:
        count = self.nvml.get_gpu_count()
        return [self.nvml.get_gpu_info(i) for i in range(count)]

    def get_all_sensors(self) -> List[GPUSensorData]:
        count = self.nvml.get_gpu_count()
        return [self.nvml.get_sensor_data(i) for i in range(count)]

    def get_gpu_sensors(self, gpu_id: int) -> GPUSensorData:
        return self.nvml.get_sensor_data(gpu_id)

    def get_gpu_details(self, gpu_id: int) -> Dict:
        return {
            "info": self.nvml.get_gpu_info(gpu_id),
            "sensors": self.nvml.get_sensor_data(gpu_id),
            "health": "healthy"
        }
