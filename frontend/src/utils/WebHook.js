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

        const response = await fetch(`https://sarthakx1234-rag-production-2.hf.space/api/${endpoint}`, {
            ...defaultOptions,
            ...options,
        })
        
    const contentType = response.headers.get('content-type') || '';
        if (!response.ok) {
            const errorData = await response.json().catch(() => null)
            if (response.status === 429) {
                throw new Error("Daily quota exceeded")
            }
            throw new Error(errorData?.detail || "An error occurred")
        }
        
    if (contentType?.includes('application/json')) {
        return response.json();
    }
    return response.text();
    },[getToken]);

    return {makeRequest}
}