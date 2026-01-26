// GPU Monitor Application
class GPUMonitor {
    constructor() {
        this.pollingInterval = 3000;
        this.isPolling = false;
        this.pollingTimer = null;
        this.gpuInfo = [];
        this.lastUpdate = null;
        this.hasGPU = false;
        this.demoMode = false;

        this.init();
    }

    async init() {
        try {
            // Load GPU static information
            await this.loadGPUInfo();

            // Setup event listeners
            this.setupEventListeners();

            // Start polling only if we have GPU or demo mode
            if (this.hasGPU || this.demoMode) {
                this.start();
            }
        } catch (error) {
            console.error('Initialization error:', error);
            this.showError('Failed to initialize GPU monitor');
        }
    }

    async loadGPUInfo() {
        try {
            const response = await fetch('/api/v1/gpu/info');
            const data = await response.json();
            this.hasGPU = data.has_gpu;
            this.demoMode = data.demo_mode;
            this.gpuInfo = data.gpus;
            this.renderGPUCards();
            this.updateSystemStatus();
        } catch (error) {
            console.error('Failed to load GPU info:', error);
            throw error;
        }
    }

    updateSystemStatus() {
        const statusEl = document.getElementById('systemStatus');
        const demoBtn = document.getElementById('demoBtn');

        if (this.demoMode) {
            statusEl.textContent = 'DEMO Mode';
            statusEl.style.background = 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)';
            if (demoBtn) {
                demoBtn.style.display = 'flex';
                document.getElementById('demoText').textContent = 'Exit Demo';
            }
        } else if (this.hasGPU) {
            statusEl.textContent = `${this.gpuInfo.length} GPU${this.gpuInfo.length > 1 ? 's' : ''} Detected`;
            statusEl.style.background = 'var(--primary-color)';
            if (demoBtn) {
                demoBtn.style.display = 'none';
            }
        } else {
            statusEl.textContent = 'No GPU Detected';
            statusEl.style.background = '#666';
            if (demoBtn) {
                demoBtn.style.display = 'flex';
                document.getElementById('demoText').textContent = 'Show Demo';
            }
        }
    }

    async fetchSensorData() {
        try {
            const response = await fetch('/api/v1/gpu/sensors');
            if (!response.ok) throw new Error('Network response was not ok');
            const data = await response.json();
            this.lastUpdate = new Date(data.timestamp);
            return data.gpus;
        } catch (error) {
            console.error('Failed to fetch sensor data:', error);
            throw error;
        }
    }

    renderGPUCards() {
        const container = document.getElementById('gpuContainer');
        container.innerHTML = '';

        // Show empty state if no GPU and not in demo mode
        if (this.gpuInfo.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">🎮</div>
                    <div class="empty-state-title">No GPU Detected</div>
                    <div class="empty-state-desc">
                        This application requires an NVIDIA GPU to function.<br>
                        Click the "Show Demo" button to see a demonstration.
                    </div>
                </div>
            `;
            return;
        }

        this.gpuInfo.forEach(gpu => {
            const card = this.createGPUCard(gpu);
            container.appendChild(card);
        });
    }

    createGPUCard(gpu) {
        const card = document.createElement('div');
        card.className = 'gpu-card';
        card.id = `gpu-${gpu.gpu_id}`;

        card.innerHTML = `
            <div class="gpu-header">
                <div class="gpu-name">${gpu.name}</div>
                <div class="gpu-id">GPU ${gpu.gpu_id}</div>
            </div>

            <div class="info-section">
                <div class="info-item">
                    <span class="info-label">Driver:</span>
                    <span class="info-value">${gpu.driver_version}</span>
                </div>
                <div class="info-item">
                    <span class="info-label">BIOS:</span>
                    <span class="info-value">${gpu.bios_version}</span>
                </div>
                <div class="info-item">
                    <span class="info-label">Device ID:</span>
                    <span class="info-value">${gpu.device_id}</span>
                </div>
                <div class="info-item">
                    <span class="info-label">CUDA:</span>
                    <span class="info-value">${gpu.cuda_version} (SM ${gpu.cuda_capability})</span>
                </div>
            </div>

            <div class="sensors-grid">
                ${this.createSensorCard('Temperature', 'temperature', '--', 'C')}
                ${this.createSensorCard('Fan', 'fan', '--', '%')}
                ${this.createSensorCard('Power', 'power', '--', 'W')}
                ${this.createSensorCard('Memory', 'memory', '--', '%')}
                ${this.createSensorCard('Utilization', 'utilization', '--', '%')}
                ${this.createSensorCard('Core Clock', 'core', '--', 'MHz')}
            </div>
        `;

        return card;
    }

    createSensorCard(title, type, value, unit) {
        return `
            <div class="sensor-card" data-type="${type}">
                <div class="sensor-title">${title}</div>
                <div class="sensor-value" id="${type}-value">${value}</div>
                <div class="sensor-unit">${unit}</div>
                ${['temperature', 'fan', 'memory', 'utilization', 'power'].includes(type) ?
                    '<div class="progress-bar"><div class="progress-fill" id="' + type + '-progress" style="width: 0%"></div></div>' :
                    ''}
            </div>
        `;
    }

    async updateSensorData() {
        try {
            const sensors = await this.fetchSensorData();

            sensors.forEach(sensor => {
                this.updateGPUCard(sensor);
            });

            this.updateLastUpdateTime();
        } catch (error) {
            console.error('Update error:', error);
        }
    }

    updateGPUCard(sensor) {
        const card = document.getElementById(`gpu-${sensor.gpu_id}`);
        if (!card) return;

        // Temperature
        const tempValue = card.querySelector('[data-type="temperature"] #temperature-value');
        const tempProgress = card.querySelector('[data-type="temperature"] #temperature-progress');
        if (tempValue) {
            tempValue.textContent = sensor.temperature_c;
            tempValue.className = 'sensor-value ' + this.getTempClass(sensor.temperature_c, sensor.temperature_max);
        }
        if (tempProgress) {
            const percent = (sensor.temperature_c / sensor.temperature_max) * 100;
            tempProgress.style.width = `${percent}%`;
            tempProgress.style.backgroundColor = this.getTempColor(sensor.temperature_c, sensor.temperature_max);
        }

        // Fan
        const fanValue = card.querySelector('[data-type="fan"] #fan-value');
        const fanProgress = card.querySelector('[data-type="fan"] #fan-progress');
        if (fanValue) fanValue.textContent = sensor.fan_speed_percent;
        if (fanProgress) fanProgress.style.width = `${sensor.fan_speed_percent}%`;

        // Power
        const powerValue = card.querySelector('[data-type="power"] #power-value');
        const powerProgress = card.querySelector('[data-type="power"] #power-progress');
        if (powerValue) {
            powerValue.textContent = sensor.power_usage_w.toFixed(1);
        }
        if (powerProgress && sensor.power_limit_w > 0) {
            const percent = (sensor.power_usage_w / sensor.power_limit_w) * 100;
            powerProgress.style.width = `${percent}%`;
        }

        // Memory
        const memValue = card.querySelector('[data-type="memory"] #memory-value');
        const memProgress = card.querySelector('[data-type="memory"] #memory-progress');
        if (memValue) memValue.textContent = `${sensor.memory_used_mb}/${this.gpuInfo[sensor.gpu_id].total_memory_mb}`;
        if (memProgress) memProgress.style.width = `${sensor.memory_percent}%`;

        // Utilization
        const utilValue = card.querySelector('[data-type="utilization"] #utilization-value');
        const utilProgress = card.querySelector('[data-type="utilization"] #utilization-progress');
        if (utilValue) utilValue.textContent = sensor.gpu_utilization;
        if (utilProgress) utilProgress.style.width = `${sensor.gpu_utilization}%`;

        // Core Clock
        const coreValue = card.querySelector('[data-type="core"] #core-value');
        if (coreValue) coreValue.textContent = sensor.clock_core_mhz;
    }

    getTempClass(temp, max) {
        const percent = (temp / max) * 100;
        if (percent >= 90) return 'temp-critical';
        if (percent >= 75) return 'temp-warning';
        return 'temp-normal';
    }

    getTempColor(temp, max) {
        const percent = (temp / max) * 100;
        if (percent >= 90) return 'var(--temp-critical)';
        if (percent >= 75) return 'var(--temp-warning)';
        return 'var(--temp-normal)';
    }

    updateLastUpdateTime() {
        const el = document.getElementById('lastUpdate');
        if (el && this.lastUpdate) {
            el.textContent = this.lastUpdate.toLocaleTimeString();
        }
    }

    async toggleDemoMode() {
        try {
            const endpoint = this.demoMode ? '/api/v1/gpu/demo/disable' : '/api/v1/gpu/demo/enable';
            const response = await fetch(endpoint, { method: 'POST' });
            if (response.ok) {
                this.demoMode = !this.demoMode;
                await this.loadGPUInfo();
                if (this.demoMode && !this.isPolling) {
                    this.start();
                } else if (!this.demoMode && !this.hasGPU) {
                    this.stop();
                }
            }
        } catch (error) {
            console.error('Failed to toggle demo mode:', error);
        }
    }

    setupEventListeners() {
        // Refresh interval
        document.getElementById('refreshInterval').addEventListener('change', (e) => {
            this.pollingInterval = parseInt(e.target.value);
            if (this.isPolling) {
                this.stop();
                this.start();
            }
        });

        // Pause/Resume
        document.getElementById('pauseBtn').addEventListener('click', () => {
            if (this.isPolling) {
                this.stop();
                this.updatePauseButton(false);
            } else {
                this.start();
                this.updatePauseButton(true);
            }
        });

        // Manual refresh
        document.getElementById('refreshBtn').addEventListener('click', () => {
            this.updateSensorData();
        });

        // Demo mode toggle
        document.getElementById('demoBtn').addEventListener('click', () => {
            this.toggleDemoMode();
        });

        // Page visibility change
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                this.stop();
            } else if (this.hasGPU || this.demoMode) {
                this.start();
            }
        });
    }

    updatePauseButton(isPolling) {
        const icon = document.getElementById('pauseIcon');
        const text = document.getElementById('pauseText');
        if (isPolling) {
            icon.textContent = '⏸';
            text.textContent = 'Pause';
        } else {
            icon.textContent = '▶️';
            text.textContent = 'Resume';
        }
    }

    start() {
        if (this.isPolling) return;
        this.isPolling = true;
        this.poll();
    }

    async poll() {
        if (!this.isPolling) return;

        await this.updateSensorData();
        this.pollingTimer = setTimeout(() => this.poll(), this.pollingInterval);
    }

    stop() {
        this.isPolling = false;
        if (this.pollingTimer) {
            clearTimeout(this.pollingTimer);
            this.pollingTimer = null;
        }
    }

    showError(message) {
        const container = document.getElementById('gpuContainer');
        container.innerHTML = `<div class="loading error">${message}</div>`;
    }
}

// Initialize application
document.addEventListener('DOMContentLoaded', () => {
    new GPUMonitor();
});
