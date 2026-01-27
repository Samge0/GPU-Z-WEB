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
        this.config = {
            collection_interval_ms: 3000,
            data_retention_days: 30,
            enable_auto_cleanup: true,
            enable_auto_record: true,
            scheduler_running: true
        };

        // Checkbox element reference
        this.enableAutoCleanupCheckbox = null;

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
        card.style.cursor = 'pointer';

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

        /* 
            <div class="card-footer">
                <button class="btn-detail" data-gpu-id="${gpu.gpu_id}">
                    <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" style="margin-right: 6px;">
                        <path d="M8 4a.5.5 0 0 1 .5.5v3h3a.5.5 0 0 1 0 1h-3v3a.5.5 0 0 1-1 0v-3h-3a.5.5 0 0 1 0-1h3v-3A.5.5 0 0 1 8 4z"/>
                    </svg>
                    View Details
                </button>
            </div>
         */

        // Add click event to navigate to detail page
        const navigateToDetail = () => {
            window.location.href = `/gpu/${gpu.gpu_id}`;
        };

        // Make entire card clickable
        card.addEventListener('click', () => {
            navigateToDetail();
        });

        // Prevent event bubbling from the button (it already navigates)
        const detailBtn = card.querySelector('.btn-detail');
        if (detailBtn) {
            detailBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                navigateToDetail();
            });
        }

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

        const tempContainer = card.querySelector('[data-type="temperature"]');
        const fanContainer = card.querySelector('[data-type="fan"]');
        const powerContainer = card.querySelector('[data-type="power"]');
        const memContainer = card.querySelector('[data-type="memory"]');
        const utilContainer = card.querySelector('[data-type="utilization"]');
        const coreContainer = card.querySelector('[data-type="core"]');

        // Temperature
        if (tempContainer) {
            GPUUtils.updateTemperature(tempContainer, sensor.temperature_c, sensor.temperature_max);
        }

        // Fan
        if (fanContainer) {
            GPUUtils.updateFan(fanContainer, sensor.fan_speed_percent);
        }

        // Power
        if (powerContainer) {
            GPUUtils.updatePower(powerContainer, sensor.power_usage_w, sensor.power_limit_w);
        }

        // Memory
        if (memContainer) {
            GPUUtils.updateMemory(memContainer, sensor.memory_used_mb, this.gpuInfo[sensor.gpu_id].total_memory_mb, sensor.memory_percent);
        }

        // Utilization
        if (utilContainer) {
            GPUUtils.updateUtilization(utilContainer, sensor.gpu_utilization);
        }

        // Core Clock
        if (coreContainer) {
            GPUUtils.updateCoreClock(coreContainer, sensor.clock_core_mhz);
        }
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

        // Settings button
        document.getElementById('settingsBtn').addEventListener('click', () => {
            this.openSettingsModal();
        });

        // Close modal button
        document.getElementById('closeModalBtn').addEventListener('click', () => {
            this.closeSettingsModal();
        });

        // Close modal on outside click
        document.getElementById('settingsModal').addEventListener('click', (e) => {
            if (e.target.id === 'settingsModal') {
                this.closeSettingsModal();
            }
        });

        // Save settings button
        document.getElementById('saveSettingsBtn').addEventListener('click', () => {
            this.saveSettings();
        });

        // Reset settings button
        document.getElementById('resetSettingsBtn').addEventListener('click', () => {
            this.resetSettings();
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

    async openSettingsModal() {
        const modal = document.getElementById('settingsModal');
        modal.classList.add('active');

        // Load current config
        await this.loadConfig();

        // Populate form fields - handle both boolean and string for backward compatibility
        document.getElementById('collectionInterval').value = this.config.collection_interval_ms;
        document.getElementById('dataRetentionDays').value = this.config.data_retention_days;
        const enableCleanup = this.config.enable_auto_cleanup;
        document.getElementById('enableAutoCleanup').checked = enableCleanup === true || enableCleanup === 'true';
        const enableRecord = this.config.enable_auto_record;
        document.getElementById('enableAutoRecord').checked = enableRecord === true || enableRecord === 'true';

        // Update scheduler status
        this.updateSchedulerStatus();
    }

    closeSettingsModal() {
        const modal = document.getElementById('settingsModal');
        modal.classList.remove('active');
    }

    async loadConfig() {
        try {
            const response = await fetch('/api/v1/history/config');
            if (response.ok) {
                const data = await response.json();
                this.config = data;
            }
        } catch (error) {
            console.error('Failed to load config:', error);
        }
    }

    updateSchedulerStatus() {
        const statusEl = document.getElementById('schedulerStatus');
        const statusText = statusEl.querySelector('.status-text');
        const isRunning = this.config.scheduler_running;

        statusEl.classList.remove('running', 'stopped');
        statusEl.classList.add(isRunning ? 'running' : 'stopped');
        statusText.textContent = isRunning ? 'Running' : 'Stopped';
    }

    async saveSettings() {
        const saveBtn = document.getElementById('saveSettingsBtn');
        const originalText = saveBtn.textContent;
        saveBtn.textContent = 'Saving...';
        saveBtn.disabled = true;

        try {
            const collectionInterval = parseInt(document.getElementById('collectionInterval').value);
            const dataRetentionDays = parseInt(document.getElementById('dataRetentionDays').value);
            const enableAutoCleanup = document.getElementById('enableAutoCleanup').checked;

            // Validate inputs
            if (collectionInterval < 1000 || collectionInterval > 60000) {
                throw new Error('Collection interval must be between 1000 and 60000 ms');
            }
            if (dataRetentionDays < 1 || dataRetentionDays > 365) {
                throw new Error('Data retention days must be between 1 and 365');
            }

            // Update each config item
            const updates = [
                { key: 'collection_interval_ms', value: String(collectionInterval) },
                { key: 'data_retention_days', value: String(dataRetentionDays) },
                { key: 'enable_auto_cleanup', value: String(enableAutoCleanup) },
                { key: 'enable_auto_record', value: String(document.getElementById('enableAutoRecord').checked) }
            ];

            for (const update of updates) {
                const response = await fetch('/api/v1/history/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(update)
                });
                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Failed to update config');
                }
            }

            // Reload config
            await this.loadConfig();

            // Update frontend polling interval if changed
            if (this.pollingInterval !== collectionInterval) {
                this.pollingInterval = collectionInterval;
                document.getElementById('refreshInterval').value = String(collectionInterval);
                if (this.isPolling) {
                    this.stop();
                    this.start();
                }
            }

            this.showSaveMessage('Settings saved successfully!', 'success');
            setTimeout(() => this.closeSettingsModal(), 1000);

        } catch (error) {
            console.error('Failed to save settings:', error);
            this.showSaveMessage(error.message, 'error');
        } finally {
            saveBtn.textContent = originalText;
            saveBtn.disabled = false;
        }
    }

    async resetSettings() {
        const resetBtn = document.getElementById('resetSettingsBtn');
        const originalText = resetBtn.textContent;
        resetBtn.textContent = 'Resetting...';
        resetBtn.disabled = true;

        try {
            const defaults = [
                { key: 'collection_interval_ms', value: '3000' },
                { key: 'data_retention_days', value: '30' },
                { key: 'enable_auto_cleanup', value: 'true' },
                { key: 'enable_auto_record', value: 'true' }
            ];

            for (const update of defaults) {
                const response = await fetch('/api/v1/history/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(update)
                });
                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.detail || 'Failed to reset config');
                }
            }

            // Reload config and update form
            await this.loadConfig();
            document.getElementById('collectionInterval').value = this.config.collection_interval_ms;
            document.getElementById('dataRetentionDays').value = this.config.data_retention_days;
            const enableCleanup = this.config.enable_auto_cleanup;
            document.getElementById('enableAutoCleanup').checked = enableCleanup === true || enableCleanup === 'true';
            const enableRecord = this.config.enable_auto_record;
            document.getElementById('enableAutoRecord').checked = enableRecord === true || enableRecord === 'true';

            // Update frontend polling interval
            this.pollingInterval = 3000;
            document.getElementById('refreshInterval').value = '3000';
            if (this.isPolling) {
                this.stop();
                this.start();
            }

            this.showSaveMessage('Settings reset to defaults!', 'success');

        } catch (error) {
            console.error('Failed to reset settings:', error);
            this.showSaveMessage(error.message, 'error');
        } finally {
            resetBtn.textContent = originalText;
            resetBtn.disabled = false;
        }
    }

    showSaveMessage(message, type) {
        // Remove existing message if any
        const existing = document.querySelector('.save-message');
        if (existing) existing.remove();

        const msg = document.createElement('div');
        msg.className = 'save-message';
        msg.textContent = message;
        msg.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            background: ${type === 'success' ? 'rgba(0, 255, 136, 0.9)' : 'rgba(255, 68, 68, 0.9)'};
            color: ${type === 'success' ? '#000' : '#fff'};
            border-radius: 10px;
            font-size: 14px;
            font-weight: 600;
            z-index: 10001;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
            backdrop-filter: blur(10px);
            animation: slideIn 0.3s ease-out;
        `;

        document.body.appendChild(msg);

        setTimeout(() => {
            msg.style.animation = 'slideOut 0.3s ease-out forwards';
            setTimeout(() => msg.remove(), 300);
        }, 3000);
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
