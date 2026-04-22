import { apiClient } from "./apiClient";
import { endpoints } from "./endpoints";
import type { User, UserUpdate, ProfileUpdateResponse } from "../types/user";

export const fetchMe = async (): Promise<User> => {
    const response = await apiClient.get<User>(endpoints.usersMe);
    return response.data;
};

export const updateMe = async (data: UserUpdate): Promise<ProfileUpdateResponse> => {
    const response = await apiClient.put<ProfileUpdateResponse>(endpoints.usersMe, data);
    return response.data;
};
