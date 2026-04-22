export enum Role {
    admin = 1,
    student = 2,
}

export interface User {
    userKey: string,
    username: string,
    realName: string,
    school: string,
    grade: number,
    role: Role,
    email: string | null,
    createdDate: string,
    lastLoginDate: string | null,
}

export interface UserCreate {
    username: string,
    password?: string,
    realName: string,
    school?: string,
    grade: number,
    email?: string,
    role?: number,
}

export interface UserUpdate {
    username?: string,
    password?: string,
    currentPassword?: string,
}

export interface ProfileUpdateResponse extends User {
    passwordError?: string | null,
}

export interface AdminUserUpdate {
    realName?: string,
    school?: string,
    grade?: number,
    email?: string,
    password?: string,
}