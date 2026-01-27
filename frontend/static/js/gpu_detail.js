// GPU Detail Page - Historical Charts
class GPUDetailPage {
    constructor(gpuId) {
        this.gpuId = gpuId;
        this.charts = {};
        this.refreshInterval = 3000;
        this.isPolling = false;
        this.pollingTimer = null;
        this.timeRange = 3600; // Default 1 hour
        this.gpuInfo = null; // Store GPU info for memory calculation
        this.isServerConnected = true; // Track server connection status
        this.consecutiveErrors = 0; // Track consecutive fetch errors

        // Chart configurations
        this.chartConfigs = [
            { id: 'temperature-chart', title: 'Temperature (°C)', metric: 'temperature_c', unit: '°C', color: '#ff6b6b', min: 0, max: 100 },
            { id: 'fan-chart', title: 'Fan Speed (%)', metric: 'fan_speed_percent', unit: '%', color: '#4ecdc4', min: 0, max: 100 },
            { id: 'power-chart', title: 'Power (W)', metric: 'power_usage_w', unit: 'W', color: '#ffe66d', min: 0, max: 500 },
            { id: 'memory-chart', title: 'Memory Usage (%)', metric: 'memory_percent', unit: '%', color: '#95e1d3', min: 0, max: 100 },
            { id: 'utilization-chart', title: 'GPU Utilization (%)', metric: 'gpu_utilization', unit: '%', color: '#a8e6cf', min: 0, max: 100 },
            { id: 'clock-chart', title: 'Core Clock (MHz)', metric: 'clock_core_mhz', unit: 'MHz', color: '#dda0dd', min: 0, max: 3000 }
        ];

        this.init();
    }

    async init() {
        try {
            this.setupConnectionStatus();
            await this.loadConfig();
            await this.loadGPUInfo();
            await this.fetchSensorData();
            this.initCharts();
            this.setupEventListeners();
            this.start();
        } catch (error) {
            console.error('Initialization error:', error);
            this.showError('Failed to initialize GPU detail page');
        }
    }

    async loadConfig() {
        try {
            const response = await fetch('/api/v1/history/config');
            if (response.ok) {
                const config = await response.json();
                this.enableAutoRecord = config.enable_auto_record !== false;
            }
        } catch (error) {
            console.error('Failed to load config:', error);
            this.enableAutoRecord = true;
        }
    }

    setupConnectionStatus() {
        // Find the controls section and add connection status
        const controls = document.querySelector('.controls');
        if (controls) {
            const statusDiv = document.createElement('div');
            statusDiv.className = 'control-group';
            statusDiv.innerHTML = '<div id="connectionStatus" class="connection-status connected"><span class="status-dot"></span>Connected</div>';
            controls.insertBefore(statusDiv, controls.firstChild);
        }
    }

    async loadGPUInfo() {
        try {
            const response = await fetch(`/api/v1/gpu/${this.gpuId}/details`);
            if (!response.ok) throw new Error('Failed to load GPU info');
            const data = await response.json();
            this.gpuInfo = data.info;
            this.renderGPUInfo(data.info);
        } catch (error) {
            console.error('Failed to load GPU info:', error);
            throw error;
        }
    }

    renderGPUInfo(gpuInfo) {
        document.getElementById('gpuName').textContent = gpuInfo.name || 'Unknown';
        document.getElementById('gpuDriver').textContent = gpuInfo.driver_version || 'N/A';
        document.getElementById('gpuBios').textContent = gpuInfo.bios_version || 'N/A';
        document.getElementById('gpuDeviceId').textContent = gpuInfo.device_id || 'N/A';
        document.getElementById('gpuMemory').textContent = gpuInfo.total_memory_mb ? `${gpuInfo.total_memory_mb} MB` : 'N/A';
        document.getElementById('gpuCuda').textContent = gpuInfo.cuda_version || 'N/A';
        document.getElementById('gpuCapability').textContent = gpuInfo.cuda_capability || 'N/A';
    }

    async fetchSensorData() {
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 5000); // 5 second timeout

            const response = await fetch('/api/v1/gpu/sensors', {
                signal: controller.signal
            });
            clearTimeout(timeoutId);

            if (!response.ok) {
                if (response.status === 404) {
                    throw new Error('API endpoint not found');
                }
                throw new Error(`Server error: ${response.status}`);
            }

            const data = await response.json();
            const sensor = data.gpus.find(g => g.gpu_id === this.gpuId);

            // Reset error counter on success
            this.consecutiveErrors = 0;

            // Update connection status
            if (!this.isServerConnected) {
                this.isServerConnected = true;
                this.updateConnectionStatus();
            }

            if (sensor) {
                this.updateSensorCards(sensor);
            }
        } catch (error) {
            this.consecutiveErrors++;
            console.error('Failed to fetch sensor data:', error);

            // Check if it's a network error (server not reachable)
            if (error.name === 'AbortError') {
                console.error('Request timeout - server may not be responding');
                this.handleConnectionError('Request timeout - server may not be responding');
            } else if (error.message.includes('Failed to fetch')) {
                this.handleConnectionError('Cannot connect to server - please check if backend is running');
            } else {
                // Only show error message after multiple consecutive errors
                if (this.consecutiveErrors >= 3) {
                    this.showTemporaryError(`Failed to fetch sensor data: ${error.message}`);
                }
            }
        }
    }

    handleConnectionError(message) {
        if (this.isServerConnected) {
            this.isServerConnected = false;
            this.updateConnectionStatus();
        }
        this.showTemporaryError(message);
    }

    updateConnectionStatus() {
        const statusEl = document.getElementById('connectionStatus');
        if (statusEl) {
            if (this.isServerConnected) {
                statusEl.className = 'connection-status connected';
                statusEl.innerHTML = '<span class="status-dot"></span>Connected';
            } else {
                statusEl.className = 'connection-status disconnected';
                statusEl.innerHTML = '<span class="status-dot"></span>Disconnected';
            }
        }
    }

    showTemporaryError(message) {
        const existingError = document.querySelector('.temp-error-message');
        if (existingError) {
            existingError.remove();
        }

        const errorEl = document.createElement('div');
        errorEl.className = 'temp-error-message';
        errorEl.textContent = message;
        document.body.appendChild(errorEl);

        setTimeout(() => {
            errorEl.remove();
        }, 5000);
    }

    updateSensorCards(sensor) {
        // Temperature
        const tempContainer = document.querySelector('[data-type="temperature"]');
        if (tempContainer) {
            GPUUtils.updateTemperature(tempContainer, sensor.temperature_c, sensor.temperature_max);
        }

        // Fan
        const fanContainer = document.querySelector('[data-type="fan"]');
        if (fanContainer) {
            GPUUtils.updateFan(fanContainer, sensor.fan_speed_percent);
        }

        // Power
        const powerContainer = document.querySelector('[data-type="power"]');
        if (powerContainer) {
            GPUUtils.updatePower(powerContainer, sensor.power_usage_w, sensor.power_limit_w);
        }

        // Memory
        const memContainer = document.querySelector('[data-type="memory"]');
        if (memContainer && this.gpuInfo) {
            GPUUtils.updateMemory(memContainer, sensor.memory_used_mb, this.gpuInfo.total_memory_mb, sensor.memory_percent);
        }

        // Utilization
        const utilContainer = document.querySelector('[data-type="utilization"]');
        if (utilContainer) {
            GPUUtils.updateUtilization(utilContainer, sensor.gpu_utilization);
        }

        // Core Clock
        const coreContainer = document.querySelector('[data-type="core"]');
        if (coreContainer) {
            GPUUtils.updateCoreClock(coreContainer, sensor.clock_core_mhz);
        }
    }

    initCharts() {
        // Hide loading indicator
        const loadingEl = document.getElementById('loadingIndicator');
        if (loadingEl) {
            loadingEl.style.display = 'none';
        }

        // Add recording status indicator
        const chartsSection = document.querySelector('.charts-section h2');
        if (chartsSection) {
            const indicator = document.createElement('span');
            indicator.className = 'record-status-indicator';
            if (this.enableAutoRecord) {
                indicator.className += ' recording-on';
                indicator.textContent = '● Recording';
            } else {
                indicator.className += ' recording-off';
                indicator.textContent = '○ Paused';
            }
            chartsSection.appendChild(indicator);
        }

        // Initialize each chart
        this.chartConfigs.forEach(config => {
            this.charts[config.metric] = this.createChart(config);
        });
    }

    createChart(config) {
        const chartDom = document.getElementById(config.id);
        if (!chartDom) {
            console.error(`Chart container ${config.id} not found`);
            return null;
        }

        const chart = echarts.init(chartDom);

        const option = {
            title: {
                text: config.title,
                left: 'center',
                textStyle: { fontSize: 14 }
            },
            tooltip: {
                trigger: 'axis'
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '15%',
                top: '15%',
                containLabel: true
            },
            xAxis: {
                type: 'time'
            },
            yAxis: {
                type: 'value',
                name: config.unit,
                nameTextStyle: { fontSize: 10 },
                min: config.min,
                max: config.max
            },
            dataZoom: [
                {
                    type: 'inside',
                    start: 0,
                    end: 100
                },
                {
                    type: 'slider',
                    start: 0,
                    end: 100,
                    height: 20,
                    bottom: 5
                }
            ],
            series: [{
                name: config.title,
                type: 'line',
                smooth: true,
                symbol: 'none',
                lineStyle: { width: 2, color: config.color },
                itemStyle: { color: config.color },
                areaStyle: {
                    color: {
                        type: 'linear',
                        x: 0, y: 0, x2: 0, y2: 1,
                        colorStops: [
                            { offset: 0, color: config.color + '40' },
                            { offset: 1, color: config.color + '05' }
                        ]
                    }
                },
                data: []
            }]
        };

        chart.setOption(option);

        // Handle window resize
        window.addEventListener('resize', () => chart.resize());

        return chart;
    }

    async fetchHistoryData() {
        try {
            const endTime = new Date();
            const startTime = new Date(endTime.getTime() - this.timeRange * 1000);

            const metrics = this.chartConfigs.map(c => c.metric).join(',');

            // Format dates as local time strings (not ISO/UTC)
            // SQLite stores local time, so we query with local time
            const formatLocalDateTime = (date) => {
                const year = date.getFullYear();
                const month = String(date.getMonth() + 1).padStart(2, '0');
                const day = String(date.getDate()).padStart(2, '0');
                const hours = String(date.getHours()).padStart(2, '0');
                const minutes = String(date.getMinutes()).padStart(2, '0');
                const seconds = String(date.getSeconds()).padStart(2, '0');
                return `${year}-${month}-${day}T${hours}:${minutes}:${seconds}`;
            };

            const response = await fetch(
                `/api/v1/history/sensors/${this.gpuId}?` +
                `start=${formatLocalDateTime(startTime)}&` +
                `end=${formatLocalDateTime(endTime)}&` +
                `metrics=${metrics}`
            );

            if (!response.ok) {
                if (response.status === 404) {
                    // No data available yet
                    console.log('No historical data available yet');
                    return;
                }
                throw new Error('Failed to fetch history data');
            }

            const data = await response.json();
            this.updateCharts(data.data);
        } catch (error) {
            console.error('Failed to fetch history data:', error);
        }
    }

    updateCharts(data) {
        // Convert data to chart format: [[timestamp, value], ...]
        const chartData = {};

        // Initialize empty state for all metrics
        this.chartConfigs.forEach(config => {
            chartData[config.metric] = [];
        });

        if (!data || !Array.isArray(data) || data.length === 0) {
            // No data available, clear all charts
            this.chartConfigs.forEach(config => {
                const chart = this.charts[config.metric];
                if (chart) {
                    chart.setOption({
                        series: [{ data: [] }]
                    });
                }
            });
            return;
        }

        // Process data records
        data.forEach(record => {
            this.chartConfigs.forEach(config => {
                const metric = config.metric;
                if (record[metric] !== null && record[metric] !== undefined && !isNaN(record[metric])) {
                    // Convert timestamp to number if it's a string
                    let timestamp = record.timestamp;
                    if (typeof timestamp === 'string') {
                        timestamp = new Date(timestamp).getTime();
                    } else if (timestamp instanceof Date) {
                        timestamp = timestamp.getTime();
                    }

                    // Validate timestamp
                    if (!isNaN(timestamp) && timestamp > 0) {
                        chartData[metric].push([timestamp, record[metric]]);
                    }
                }
            });
        });

        // Sort data by timestamp for each metric
        this.chartConfigs.forEach(config => {
            const metric = config.metric;
            if (chartData[metric].length > 1) {
                chartData[metric].sort((a, b) => a[0] - b[0]);
            }
        });

        // Update each chart
        this.chartConfigs.forEach(config => {
            const chart = this.charts[config.metric];
            if (chart) {
                chart.setOption({
                    series: [{
                        data: chartData[config.metric]
                    }]
                });
            }
        });
    }

    async start() {
        if (this.isPolling) return;
        this.isPolling = true;
        this.updatePauseButton(true);
        await this.fetchHistoryData();
        await this.fetchSensorData();
        this.pollingTimer = setInterval(async () => {
            await this.fetchHistoryData();
            await this.fetchSensorData();
        }, this.refreshInterval);
    }

    stop() {
        this.isPolling = false;
        this.updatePauseButton(false);
        if (this.pollingTimer) {
            clearInterval(this.pollingTimer);
            this.pollingTimer = null;
        }
    }

    updatePauseButton(isPolling) {
        const icon = document.getElementById('pauseIcon');
        const text = document.getElementById('pauseText');
        if (icon && text) {
            if (isPolling) {
                icon.textContent = '⏸';
                text.textContent = 'Pause';
            } else {
                icon.textContent = '▶️';
                text.textContent = 'Resume';
            }
        }
    }

    setupEventListeners() {
        // Back button
        const backBtn = document.getElementById('backBtn');
        if (backBtn) {
            backBtn.addEventListener('click', () => {
                this.stop();
                window.location.href = '/';
            });
        }

        // Time range selector
        const timeRangeSelect = document.getElementById('timeRange');
        if (timeRangeSelect) {
            timeRangeSelect.addEventListener('change', (e) => {
                this.timeRange = parseInt(e.target.value);
                this.fetchHistoryData();
            });
        }

        // Refresh interval selector
        const refreshIntervalSelect = document.getElementById('refreshInterval');
        if (refreshIntervalSelect) {
            refreshIntervalSelect.addEventListener('change', (e) => {
                this.refreshInterval = parseInt(e.target.value);
                if (this.isPolling) {
                    this.stop();
                    this.start();
                }
            });
        }

        // Pause/Resume button
        const pauseBtn = document.getElementById('pauseBtn');
        if (pauseBtn) {
            pauseBtn.addEventListener('click', () => {
                if (this.isPolling) {
                    this.stop();
                } else {
                    this.start();
                }
            });
        }

        // Manual refresh button
        const refreshBtn = document.getElementById('refreshBtn');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.fetchHistoryData();
            });
        }
    }

    showError(message) {
        const container = document.querySelector('.charts-grid');
        if (container) {
            container.innerHTML = `<div class="loading error">${message}</div>`;
        }
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    // Get GPU ID from template variable
    const gpuIdElement = document.getElementById('gpuId');
    if (gpuIdElement) {
        const gpuId = parseInt(gpuIdElement.textContent);
        new GPUDetailPage(gpuId);
    }
});
