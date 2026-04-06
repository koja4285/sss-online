import { LoginRequest, LoginResponse } from "../types/api";
import { apiClient } from "./apiClient";
import { endpoints } from "./endpoints";

export async function login(payload: LoginRequest): Promise<LoginResponse> {
    const formData = new URLSearchParams();
    formData.append("username", payload.username);
    formData.append("password", payload.password);

    const res = await apiClient.post<LoginResponse>(endpoints.login, formData, {
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
    localStorage.setItem("accessToken", res.data.accessToken);
    return res.data;
}
