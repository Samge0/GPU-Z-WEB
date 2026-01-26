# NVIDIA GPU Service (pynvml wrapper)
import subprocess
import re
from backend.models.gpu_info import GPUInfo
from backend.models.sensor_data import GPUSensorData


class NVMLService:
    def __init__(self):
        self.initialized = False
        self.mock_mode = False
        self.has_gpu = False
        self._initialize()

    def _initialize(self):
        try:
            import pynvml
            pynvml.nvmlInit()
            self.initialized = True
            self.pynvml = pynvml
            self.has_gpu = True
        except Exception as e:
            print(f"Failed to initialize NVML: {e}")
            print("No GPU detected, running without GPU")
            self.initialized = True
            self.has_gpu = False

    def is_demo_mode(self) -> bool:
        return self.mock_mode

    def enable_demo_mode(self):
        self.mock_mode = True

    def disable_demo_mode(self):
        self.mock_mode = False

    def get_gpu_count(self) -> int:
        if self.mock_mode:
            return 1
        if not self.has_gpu:
            return 0
        return self.pynvml.nvmlDeviceGetCount()

    def get_gpu_info(self, gpu_id: int) -> GPUInfo:
        if self.mock_mode:
            return self._get_mock_gpu_info(gpu_id)
        if not self.has_gpu:
            raise ValueError("No GPU available")

        handle = self.pynvml.nvmlDeviceGetHandleByIndex(gpu_id)
        name = self.pynvml.nvmlDeviceGetName(handle)
        if isinstance(name, bytes):
            name = name.decode('utf-8')

        return GPUInfo(
            gpu_id=gpu_id,
            name=name,
            bios_version=self._get_bios_version(handle),
            device_id=self._get_device_id(handle),
            driver_version=self.pynvml.nvmlSystemGetDriverVersion().decode('utf-8'),
            total_memory_mb=self.pynvml.nvmlDeviceGetMemoryInfo(handle).total // 1024**2,
            cuda_capability=self._get_cuda_capability(handle, gpu_id),
            cuda_version=self._get_system_cuda_version()
        )

    def get_sensor_data(self, gpu_id: int) -> GPUSensorData:
        if self.mock_mode:
            return self._get_mock_sensor_data(gpu_id)
        if not self.has_gpu:
            raise ValueError("No GPU available")

        handle = self.pynvml.nvmlDeviceGetHandleByIndex(gpu_id)
        memory_info = self.pynvml.nvmlDeviceGetMemoryInfo(handle)

        # Temperature
        try:
            temperature = self.pynvml.nvmlDeviceGetTemperature(handle, self.pynvml.NVML_TEMPERATURE_GPU)
        except (self.pynvml.NVMLError, AttributeError):
            temperature = 0

        # Fan speed
        try:
            fan_speed = self.pynvml.nvmlDeviceGetFanSpeed(handle)
        except (self.pynvml.NVMLError, AttributeError):
            fan_speed = 0

        # Power
        try:
            power_usage = self.pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0
            power_limit = self.pynvml.nvmlDeviceGetEnforcedPowerLimit(handle) / 1000.0
        except (self.pynvml.NVMLError, AttributeError):
            power_usage = 0
            power_limit = 0

        # Clocks
        try:
            clock_core = self.pynvml.nvmlDeviceGetClockInfo(handle, self.pynvml.NVML_CLOCK_GRAPHICS)
            clock_memory = self.pynvml.nvmlDeviceGetClockInfo(handle, self.pynvml.NVML_CLOCK_MEM)
        except (self.pynvml.NVMLError, AttributeError):
            clock_core = 0
            clock_memory = 0

        # Utilization
        try:
            utilization = self.pynvml.nvmlDeviceGetUtilizationRates(handle)
            gpu_util = utilization.gpu
        except (self.pynvml.NVMLError, AttributeError):
            gpu_util = 0

        return GPUSensorData(
            gpu_id=gpu_id,
            temperature_c=temperature,
            temperature_max=self._get_max_temperature(handle),
            fan_speed_percent=int(fan_speed),
            fan_speed_rpm=0,
            power_usage_w=power_usage,
            power_limit_w=power_limit,
            memory_used_mb=memory_info.used // 1024**2,
            memory_free_mb=memory_info.free // 1024**2,
            memory_percent=int((memory_info.used / memory_info.total) * 100),
            gpu_utilization=gpu_util,
            clock_core_mhz=clock_core,
            clock_memory_mhz=clock_memory,
            encoder_utilization=0,
            decoder_utilization=0
        )

    def _get_mock_gpu_info(self, gpu_id: int) -> GPUInfo:
        return GPUInfo(
            gpu_id=gpu_id,
            name="NVIDIA GeForce RTX 4090 (DEMO)",
            bios_version="94.00.6E.00.80",
            device_id="0000:01:00.0",
            driver_version="546.33",
            total_memory_mb=24576,
            cuda_capability="8.9"
        )

    def _get_mock_sensor_data(self, gpu_id: int) -> GPUSensorData:
        import random
        return GPUSensorData(
            gpu_id=gpu_id,
            temperature_c=random.randint(45, 75),
            temperature_max=100,
            fan_speed_percent=random.randint(30, 60),
            fan_speed_rpm=1200,
            power_usage_w=random.uniform(150, 350),
            power_limit_w=450,
            memory_used_mb=random.randint(4000, 12000),
            memory_free_mb=12576,
            memory_percent=random.randint(20, 60),
            gpu_utilization=random.randint(10, 95),
            clock_core_mhz=random.randint(1500, 2500),
            clock_memory_mhz=10501,
            encoder_utilization=0,
            decoder_utilization=0
        )

    def _get_bios_version(self, handle) -> str:
        try:
            version = self.pynvml.nvmlDeviceGetVbiosVersion(handle)
            return version if isinstance(version, str) else version.decode('utf-8')
        except (self.pynvml.NVMLError, AttributeError):
            return "Unknown"

    def _get_device_id(self, handle) -> str:
        try:
            pci_info = self.pynvml.nvmlDeviceGetPciInfo(handle)
            return pci_info.busId.decode('utf-8')
        except (self.pynvml.NVMLError, AttributeError):
            return "Unknown"

    def _get_system_cuda_version(self) -> str:
        """Get CUDA version from nvidia-smi"""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=cuda_version', '--format=csv,noheader,nounits'],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                versions = result.stdout.strip().split('\n')
                if versions and versions[0]:
                    return versions[0].strip()
        except Exception:
            pass

        # Fallback: parse from full nvidia-smi output
        try:
            result = subprocess.run(
                ['nvidia-smi'],
                capture_output=True,
                text=True,
                timeout=5
            )
            match = re.search(r'CUDA Version:\s*([\d.]+)', result.stdout)
            if match:
                return match.group(1)
        except Exception:
            pass

        return "Unknown"

    def _get_cuda_capability(self, handle, gpu_id: int) -> str:
        """Get CUDA compute capability from nvidia-smi"""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-gpu=compute_cap', '--format=csv,noheader,nounits', '-i', str(gpu_id)],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                cap = result.stdout.strip()
                if cap:
                    return cap
        except Exception:
            pass

        # Fallback to pynvml method
        try:
            major, minor = self.pynvml.nvmlDeviceGetCudaComputeCapability(handle)
            return f"{major}.{minor}"
        except (self.pynvml.NVMLError, AttributeError):
            return "Unknown"

    def _get_max_temperature(self, handle) -> int:
        try:
            return self.pynvml.nvmlDeviceGetTemperatureThreshold(
                handle, self.pynvml.NVML_TEMPERATURE_THRESHOLD_GPU_MAX
            )
        except (self.pynvml.NVMLError, AttributeError):
            return 100

    def shutdown(self):
        if self.initialized and not self.mock_mode and hasattr(self, 'pynvml'):
            self.pynvml.nvmlShutdown()
