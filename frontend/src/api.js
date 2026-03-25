import axios from 'axios';

const API_BASE_URL = 'http://localhost:8001';

export const optimizeEvacuation = async (params = {}) => {
    try {
        const response = await axios.post(`${API_BASE_URL}/optimize`, params);
        return response.data;
    } catch (error) {
        console.error("Error optimizing evacuation:", error);
        throw error;
    }
};

export const checkHealth = async () => {
    try {
        const response = await axios.get(`${API_BASE_URL}/health`);
        return response.data;
    } catch (error) {
        console.error("Error checking backend health:", error);
        throw error;
    }
};
