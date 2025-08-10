import {useAuth} from "@clerk/clerk-react"
import { useCallback } from "react"

export const useApi = () => {
    const {getToken} = useAuth()

    const makeRequest = useCallback(async (endpoint, options = {}) => {
        const token = await getToken()
        if (!token) {
         throw new Error("No token found. User might not be authenticated.");
        }
        const defaultOptions = {
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`,
                "ngrok-skip-browser-warning": "69420" // Any value works
            }
        }

        const response = await fetch(`http://localhost:8000/api/${endpoint}`, {
            ...defaultOptions,
            ...options,
        })
        
    const contentType = response.headers.get('content-type') || '';
    if (!response.ok) {
        if (contentType?.includes('application/json')) {
            const errorData = await response.json();
            throw new Error(errorData.detail || "An error occurred");
        } else {
            const text = await response.text();
            throw new Error(`Server error: ${response.status} - ${text.slice(0, 100)}`);
        }
    }

    if (contentType?.includes('application/json')) {
        return response.json();
    }
    return response.text();
    },[getToken]);

    return {makeRequest}
}