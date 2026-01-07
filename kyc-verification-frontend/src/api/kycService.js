import axios from 'axios';
import config from '../config';

// Create axios instance with default config
const apiClient = axios.create({
    baseURL: config.api.baseUrl,
    timeout: config.api.timeout,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Request interceptor (for future auth tokens, logging, etc.)
apiClient.interceptors.request.use(
    (requestConfig) => {
        if (config.app.isDebugMode) {
            console.log(`[API Request] ${requestConfig.method?.toUpperCase()} ${requestConfig.url}`);
        }
        return requestConfig;
    },
    (error) => {
        return Promise.reject(error);
    }
);

// Response interceptor (for centralized error handling)
apiClient.interceptors.response.use(
    (response) => {
        if (config.app.isDebugMode) {
            console.log(`[API Response] ${response.status} ${response.config.url}`);
        }
        return response;
    },
    (error) => {
        // Centralized error handling
        if (config.app.isDebugMode) {
            console.error('[API Error]', error.response?.status, error.message);
        }
        return Promise.reject(error);
    }
);

// --- STEP 1 & 2 Combined: Register User ---
// This sends Personal Info + Documents in one go
export const registerUser = async (formDataState) => {
    try {
        const formData = new FormData();

        // 1. Append Personal Info
        const fullName = `${formDataState.firstName} ${formDataState.lastName}`.trim();
        formData.append('name', fullName);
        formData.append('phone', formDataState.phone);
        // Map address1 to 'address' as required by backend
        formData.append('address', formDataState.address1);

        // 2. Append Documents
        // Backend expects 'aadhar' and 'pan' specific field names
        if (formDataState.doc_aadhar) {
            formData.append('aadhar', formDataState.doc_aadhar);
        }
        if (formDataState.doc_pan) {
            formData.append('pan', formDataState.doc_pan);
        }

        // 3. Send Request to /api/register
        const response = await apiClient.post('/register', formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
        });

        return response.data; // Returns { userId, message, extracted_data... }
    } catch (error) {
        if (config.env.isDevelopment) {
            console.error("Registration Error:", error);
        }
        throw error.response ? error.response.data : { message: "Network Error" };
    }
};

// --- STEP 3: Liveness Check ---
// Sends Video + Reference Image (Selfie)
export const submitLiveness = async (videoBlob, imageFile) => {
    try {
        const formData = new FormData();

        // Backend expects 'id_doc' (Reference Image) and 'video' (Liveness Video)
        if (imageFile) {
            formData.append('id_doc', imageFile, 'id_doc.jpg');
        }

        if (videoBlob) {
            // Ensure filename ends in .webm or .mp4 depending on blob type
            formData.append('video', videoBlob, 'liveness_video.webm');
        }

        const response = await apiClient.post('/liveness', formData, {
            headers: {
                'Content-Type': 'multipart/form-data',
            },
            timeout: config.api.livenessTimeout, // 3 minutes timeout (as backend proxies to Flask)
        });

        return response.data;
    } catch (error) {
        if (config.env.isDevelopment) {
            console.error("Liveness Error:", error);
        }
        throw error.response ? error.response.data : { message: "Network Error" };
    }
};