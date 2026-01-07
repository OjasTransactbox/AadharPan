/**
 * Application Configuration
 * Centralized config that reads from environment variables
 */

const config = {
    // API Settings
    api: {
        baseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:3000/api',
        timeout: parseInt(import.meta.env.VITE_API_TIMEOUT) || 30000,
        livenessTimeout: parseInt(import.meta.env.VITE_LIVENESS_TIMEOUT) || 180000,
    },

    // App Settings
    app: {
        name: import.meta.env.VITE_APP_NAME || 'KYC Verification',
        version: import.meta.env.VITE_APP_VERSION || '1.0.0',
        isDebugMode: import.meta.env.VITE_ENABLE_DEBUG_MODE === 'true',
    },

    // Environment Info
    env: {
        isDevelopment: import.meta.env.DEV,
        isProduction: import.meta.env.PROD,
        mode: import.meta.env.MODE,
    },
};

// Freeze config to prevent accidental modifications
Object.freeze(config);
Object.freeze(config.api);
Object.freeze(config.app);
Object.freeze(config.env);

export default config;
