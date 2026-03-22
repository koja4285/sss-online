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
    email: string,
    birthday: Date
}