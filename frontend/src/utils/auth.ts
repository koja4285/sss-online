import { jwtDecode } from "jwt-decode";
import { Role } from "../types/user";

export function isAuthenticated(): boolean {
    const token = localStorage.getItem("accessToken")
    if (!token) return false

    try {
        const decoded = jwtDecode<{ exp: number }>(token)
        if (decoded.exp * 1000 < Date.now()) {
            localStorage.removeItem("accessToken")
            return false
        }
        return true
    } catch {
        localStorage.removeItem("accessToken")
        return false
    }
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

export function logout(): void {
    localStorage.removeItem("accessToken")
    window.location.href = "/login"
}
