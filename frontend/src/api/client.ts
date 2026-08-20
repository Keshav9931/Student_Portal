/**
 * Central axios instance:
 * - Attaches the access token to every request.
 * - On a 401, tries exactly one silent refresh, retries the original
 *   request, and logs the user out if the refresh itself fails.
 */
import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import Constants from "expo-constants";
import { getItem, removeItem, setItem } from "@/utils/storage";

const API_URL =
  process.env.EXPO_PUBLIC_API_URL ||
  (Constants.expoConfig?.extra?.apiUrl as string | undefined) ||
  "http://localhost:8000/api/v1";

export const ACCESS_TOKEN_KEY = "auth.access_token";
export const REFRESH_TOKEN_KEY = "auth.refresh_token";

export const apiClient = axios.create({
  baseURL: API_URL,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  const token = await getItem(ACCESS_TOKEN_KEY);
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let isRefreshing = false;
let refreshSubscribers: Array<(token: string | null) => void> = [];

function onRefreshed(token: string | null) {
  refreshSubscribers.forEach((cb) => cb(token));
  refreshSubscribers = [];
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;

    if (error.response?.status !== 401 || !originalRequest || originalRequest._retry) {
      return Promise.reject(error);
    }

    // Never try to refresh using the refresh endpoint itself.
    if (originalRequest.url?.includes("/auth/refresh") || originalRequest.url?.includes("/auth/login")) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        refreshSubscribers.push((token) => {
          if (token) {
            originalRequest.headers = originalRequest.headers ?? {};
            originalRequest.headers.Authorization = `Bearer ${token}`;
            resolve(apiClient(originalRequest));
          } else {
            reject(error);
          }
        });
      });
    }

    isRefreshing = true;
    try {
      const refreshToken = await getItem(REFRESH_TOKEN_KEY);
      if (!refreshToken) throw new Error("No refresh token");

      const { data } = await axios.post(`${API_URL}/auth/refresh`, { refresh_token: refreshToken });
      await setItem(ACCESS_TOKEN_KEY, data.access_token);
      await setItem(REFRESH_TOKEN_KEY, data.refresh_token);

      isRefreshing = false;
      onRefreshed(data.access_token);

      originalRequest.headers = originalRequest.headers ?? {};
      originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
      return apiClient(originalRequest);
    } catch (refreshError) {
      isRefreshing = false;
      onRefreshed(null);
      await removeItem(ACCESS_TOKEN_KEY);
      await removeItem(REFRESH_TOKEN_KEY);
      return Promise.reject(refreshError);
    }
  }
);

/** Extracts a human-readable message from a FastAPI error response. */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(error.response?.data?.errors) && error.response.data.errors.length > 0) {
      return error.response.data.errors[0].message;
    }
    if (error.code === "ECONNABORTED" || !error.response) {
      return "Could not reach the server. Check your connection and try again.";
    }
  }
  return "Something went wrong. Please try again.";
}
