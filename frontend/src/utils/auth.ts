import { jwtDecode } from "jwt-decode";
import { Role } from "../types/user";

export function isAuthenticated(): boolean {
    const token = localStorage.getItem("accessToken")
    return !!token
}

export function getUserRole(): Role | null {
    const token = localStorage.getItem("accessToken");
    if (!token) return null;

    try {
        const decoded = jwtDecode<{ role: Role }>(token);
        return decoded.role;
    } catch {
        return null;
    }
}
