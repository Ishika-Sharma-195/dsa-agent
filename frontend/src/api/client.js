import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const client = axios.create({
  baseURL: API_URL,
  headers: { "Content-Type": "application/json" },
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      if (!window.location.pathname.includes("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(err);
  }
);

export default client;

// Auth
export const signup = (data) => client.post("/api/auth/signup", data);
export const login = (email, password) =>
  client.post("/api/auth/login/json", { email, password });
export const getMe = () => client.get("/api/auth/me");
export const googleLogin = (credential) =>
  client.post("/api/auth/google", { credential });

// Problems
export const listProblems = (params) => client.get("/api/problems", { params });
export const getCategories = () => client.get("/api/problems/categories");
export const getProblem = (id) => client.get(`/api/problems/${id}`);
export const syncProblems = () => client.post("/api/problems/sync");

// Analyses
export const createAnalysis = (problem_db_id) =>
  client.post("/api/analyses", { problem_db_id });
export const listAnalyses = (params) => client.get("/api/analyses", { params });
export const getAnalysis = (id) => client.get(`/api/analyses/${id}`);
export const getStats = () => client.get("/api/analyses/stats");

export const health = () => client.get("/api/health");