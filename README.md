# GPU-Z Web Monitor

A web-based GPU monitoring tool similar to GPU-Z, built with FastAPI and pynvml.

<img width="1508" height="931" alt="image" src="https://github.com/user-attachments/assets/f8b67ea0-6e5a-411d-9a24-bd30c9169fb2" />


## Features

- Real-time NVIDIA GPU monitoring
- Multi-GPU system support
- Temperature tracking with color-coded status
- Fan speed monitoring
- Power usage and limits
- Memory usage statistics
- GPU utilization tracking
- Core clock frequencies
- Configurable refresh intervals (1s/3s/5s/10s)
- Pause/Resume functionality
- Auto-pause when page is hidden

## Tech Stack

- **Backend**: Python + FastAPI + pynvml
- **Frontend**: HTML + JavaScript + CSS
- **API**: RESTful with JSON responses

## Installation

### Docker (Recommended)

1. Clone the repository:
```bash
git clone https://github.com/yourusername/GPU-Z-WEB.git
cd GPU-Z-WEB
```

2. Start the application using Docker Compose:
```bash
docker-compose up -d
```

**Note**: The `-v ${PWD}/.cache:/app/.cache` volume mount persists the SQLite database that stores GPU status history data, preventing data loss when the container is restarted.

**Rebuilding the container after code or version updates**:
```bash
# Option 1: Force rebuild and start (recommended)
docker-compose up -d --build

# Option 2: Stop and remove old container, then rebuild and start
docker-compose down
docker-compose up -d --build

# Option 3: Rebuild image only (without starting)
docker-compose build --no-cache
docker-compose up -d
```

Or build and run with Docker:
```bash
docker build -t gpu-z-web .

docker run -d -p 18741:18741 --gpus all -v ${PWD}/.cache:/app/.cache --name gpu-z-web -e TZ=Etc/UTC gpu-z-web
```

> **Tip**: If you don't want to build the image yourself, you can use the pre-built image `samge/gpu-z-web`:
> ```bash
> docker run -d -p 18741:18741 --gpus all -v ${PWD}/.cache:/app/.cache --name gpu-z-web -e TZ=Etc/UTC samge/gpu-z-web
> ```

## Usage

Once the container is running, open your browser and navigate to:
```
http://localhost:18741
```

To stop the container:
```bash
docker-compose down
# or
docker stop gpu-z-web && docker rm gpu-z-web
```

To view container logs:
```bash
docker logs -f --tail 10 gpu-z-web
```

## Project Structure

```
GPU-Z-WEB/
├── backend/
│   ├── main.py              # FastAPI application entry
│   ├── config.py            # Configuration settings
│   ├── services/
│   │   ├── nvidia_service.py    # NVIDIA GPU service (pynvml wrapper)
│   │   └── gpu_service.py       # GPU monitoring service
│   ├── models/
│   │   ├── gpu_info.py          # GPU info data model
│   │   └── sensor_data.py       # Sensor data model
│   └── api/
│       └── gpu.py               # GPU API routes
├── frontend/
│   ├── templates/
│   │   └── index.html           # Main page template
│   └── static/
│       ├── css/style.css        # Styles
│       └── js/app.js            # Frontend logic
└── requirements.txt
```

## API Endpoints

- `GET /api/v1/gpu/info` - Get all GPU static information
- `GET /api/v1/gpu/sensors` - Get all GPU real-time sensor data
- `GET /api/v1/gpu/{gpu_id}/sensors` - Get specified GPU sensor data
- `GET /api/v1/gpu/{gpu_id}/details` - Get specified GPU complete information
- `GET /api/v1/system/status` - Get system overall status

## Requirements

- Python 3.8+
- NVIDIA GPU
- NVIDIA GPU driver installed
- nvidia-ml-py3 (pynvml)

## License

MIT License


## Screenshot

<img width="1498" height="1032" alt="image" src="https://github.com/user-attachments/assets/cacda52b-5fe4-47fb-bd63-619e421dc53e" />

<img width="1514" height="1037" alt="image" src="https://github.com/user-attachments/assets/dd89bd9b-90d6-464a-85fb-e9334552ba70" />


