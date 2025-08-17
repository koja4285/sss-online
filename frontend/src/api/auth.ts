import { apiClient } from "./client";
import { endpoints } from "./endpoints";
import { LoginRequest, LoginResponse } from "../types/api";

export async function login(payload: LoginRequest): Promise<LoginResponse> {
    const res = await apiClient.post<LoginResponse>(endpoints.login, payload);
    localStorage.setItem("accessToken", res.data.accessToken);
    return res.data;
}
