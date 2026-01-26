# GPU API Routes
from fastapi import APIRouter, HTTPException
from datetime import datetime
from backend.services.gpu_service import GPUService
from backend.models.gpu_info import GPUInfo
from backend.models.sensor_data import GPUSensorData


router = APIRouter(prefix="/gpu", tags=["GPU"])
gpu_service = GPUService()


@router.get("/status")
async def get_gpu_status():
    """Get GPU availability status"""
    return {
        "has_gpu": gpu_service.has_gpu(),
        "demo_mode": gpu_service.is_demo_mode()
    }


@router.post("/demo/enable")
async def enable_demo_mode():
    """Enable demo mode"""
    gpu_service.enable_demo_mode()
    return {"status": "demo_mode_enabled"}


@router.post("/demo/disable")
async def disable_demo_mode():
    """Disable demo mode"""
    gpu_service.disable_demo_mode()
    return {"status": "demo_mode_disabled"}


@router.get("/info")
async def get_all_gpus_info():
    """Get all GPU static information"""
    try:
        gpus = gpu_service.get_all_gpus_info()
        return {
            "gpus": gpus,
            "total_gpus": len(gpus),
            "has_gpu": gpu_service.has_gpu(),
            "demo_mode": gpu_service.is_demo_mode()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sensors")
async def get_all_sensors():
    """Get all GPU real-time sensor data"""
    try:
        gpus = gpu_service.get_all_sensors()
        return {
            "gpus": gpus,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "has_gpu": gpu_service.has_gpu(),
            "demo_mode": gpu_service.is_demo_mode()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{gpu_id}/sensors", response_model=GPUSensorData)
async def get_gpu_sensors(gpu_id: int):
    """Get specified GPU sensor data"""
    try:
        return gpu_service.get_gpu_sensors(gpu_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{gpu_id}/details")
async def get_gpu_details(gpu_id: int):
    """Get specified GPU complete information"""
    try:
        return gpu_service.get_gpu_details(gpu_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system/status")
async def get_system_status():
    """Get system overall status"""
    try:
        if gpu_service.has_gpu():
            import pynvml
            driver_version = pynvml.nvmlSystemGetDriverVersion().decode('utf-8')
            cuda_version = pynvml.nvmlSystemGetCudaDriverVersion() / 1000
            total_gpus = pynvml.nvmlDeviceGetCount()

            return {
                "driver_version": driver_version,
                "cuda_version": f"{cuda_version:.1f}",
                "total_gpus": total_gpus,
                "has_gpu": True,
                "system_status": "operational"
            }
        else:
            return {
                "driver_version": "N/A",
                "cuda_version": "N/A",
                "total_gpus": 0,
                "has_gpu": False,
                "system_status": "no_gpu"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
