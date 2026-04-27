import { LoginRequest, LoginResponse } from "../types/api";
import { apiClient } from "./apiClient";
import { endpoints } from "./endpoints";

export async function login(payload: LoginRequest): Promise<LoginResponse> {
    const res = await apiClient.post<LoginResponse>(endpoints.login, payload);
    localStorage.setItem("accessToken", res.data.accessToken);
    return res.data;
}
