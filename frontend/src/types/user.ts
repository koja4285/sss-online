export enum Role {
    admin = 1,
    student = 2,
}

export interface User {
    id: number,
    username: string,
    realName: string,
    school: string,
    grade: number,
    role: Role,
    email: string,
    birthday: Date
}