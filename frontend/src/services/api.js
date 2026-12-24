import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token && !config.url.startsWith("/login")) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Jeton expiré : retour à la page de connexion
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config.url.startsWith("/login")) {
      localStorage.clear();
      window.location.assign("/login");
    }
    return Promise.reject(error);
  }
);

export const messageErreur = (e) =>
  e.response?.data ? Object.values(e.response.data).flat().join(" ") : "Serveur injoignable.";

export default api;
