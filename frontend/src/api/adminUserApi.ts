import { User, UserCreate, AdminUserUpdate } from '../types/user'
import type { AdminUserLectureActivity } from '../types/lectures'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchUsers = async (): Promise<User[]> => {
    const response = await apiClient.get<User[]>(endpoints.adminUsers)
    return response.data
}

export const fetchUser = async (userKey: string): Promise<User> => {
    const response = await apiClient.get<User>(endpoints.adminUserDetail(userKey))
    return response.data
}

export const createUser = async (data: UserCreate): Promise<User> => {
    const response = await apiClient.post<User>(endpoints.adminUsers, data)
    return response.data
}

export const updateUser = async (userKey: string, data: AdminUserUpdate): Promise<User> => {
    const response = await apiClient.put<User>(endpoints.adminUserDetail(userKey), data)
    return response.data
}

export const deleteUser = async (userKey: string): Promise<void> => {
    await apiClient.delete(endpoints.adminUserDetail(userKey))
}

export const fetchRecentUserLectureActivities = async (
    limit: number,
): Promise<AdminUserLectureActivity[]> => {
    const response = await apiClient.get<AdminUserLectureActivity[]>(
        endpoints.adminUserRecentActivities,
        { params: { limit } },
    )
    return response.data
}
