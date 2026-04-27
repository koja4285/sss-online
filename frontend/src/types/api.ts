import { Role } from "./user";

// ログイン関連
export interface LoginRequest {
    username: string;
    password: string;
    keepLoggedIn?: boolean;
}

export interface LoginResponse {
    accessToken: string;
}

export interface DecodedToken {
    sub: string;
    role: Role;
    exp: number;
}

// 動画関連（例）
export interface Video {
    id: number;
    title: string;
    description?: string;
    filename: string;
}
