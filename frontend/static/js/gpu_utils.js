// GPU Utilities - Shared functions for GPU monitoring
const GPUUtils = {
    // Get temperature CSS class based on current and max temperature
    getTempClass(temp, max) {
        const percent = (temp / max) * 100;
        if (percent >= 90) return 'temp-critical';
        if (percent >= 75) return 'temp-warning';
        return 'temp-normal';
    },

    // Get temperature color based on current and max temperature
    getTempColor(temp, max) {
        const percent = (temp / max) * 100;
        if (percent >= 90) return 'var(--temp-critical)';
        if (percent >= 75) return 'var(--temp-warning)';
        return 'var(--temp-normal)';
    },

    // Update a single sensor card with data
    updateSensorCard(container, type, value, max = 100, unit = '') {
        const valueEl = container.querySelector(`#${type}-value`);
        const progressEl = container.querySelector(`#${type}-progress`);

        if (valueEl) {
            valueEl.textContent = value;
        }

        if (progressEl && max > 0) {
            const percent = (parseFloat(value) / max) * 100;
            progressEl.style.width = `${Math.min(percent, 100)}%`;
        }
    },

    // Update temperature sensor with color
    updateTemperature(container, temp, max) {
        const valueEl = container.querySelector(`#temperature-value`);
        const progressEl = container.querySelector(`#temperature-progress`);

        if (valueEl) {
            valueEl.textContent = parseFloat(temp).toFixed(1);
            valueEl.className = 'sensor-value ' + this.getTempClass(temp, max);
        }

        if (progressEl) {
            const percent = (temp / max) * 100;
            progressEl.style.width = `${percent}%`;
            progressEl.style.backgroundColor = this.getTempColor(temp, max);
        }
    },

    // Update fan sensor
    updateFan(container, fanSpeed) {
        const valueEl = container.querySelector(`#fan-value`);
        const progressEl = container.querySelector(`#fan-progress`);

        if (valueEl) valueEl.textContent = fanSpeed;
        if (progressEl) progressEl.style.width = `${fanSpeed}%`;
    },

    // Update power sensor
    updatePower(container, powerUsage, powerLimit) {
        const valueEl = container.querySelector(`#power-value`);
        const progressEl = container.querySelector(`#power-progress`);

        if (valueEl) {
            valueEl.textContent = parseFloat(powerUsage).toFixed(1);
        }

        if (progressEl && powerLimit > 0) {
            const percent = (powerUsage / powerLimit) * 100;
            progressEl.style.width = `${percent}%`;
        }
    },

    // Update memory sensor
    updateMemory(container, used, total, percent) {
        const valueEl = container.querySelector(`#memory-value`);
        const progressEl = container.querySelector(`#memory-progress`);

        if (valueEl) {
            valueEl.textContent = `${used}/${total}`;
        }

        if (progressEl) {
            progressEl.style.width = `${percent}%`;
        }
    },

    // Update utilization sensor
    updateUtilization(container, utilization) {
        const valueEl = container.querySelector(`#utilization-value`);
        const progressEl = container.querySelector(`#utilization-progress`);

        if (valueEl) valueEl.textContent = utilization;
        if (progressEl) progressEl.style.width = `${utilization}%`;
    },

    // Update core clock sensor
    updateCoreClock(container, clock) {
        const valueEl = container.querySelector(`#core-value`);
        if (valueEl) valueEl.textContent = clock;
    }
};
