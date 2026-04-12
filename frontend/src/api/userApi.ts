import { apiClient } from "./apiClient";
import { endpoints } from "./endpoints";
import type { User } from "../types/user";

export const fetchMe = async (): Promise<User> => {
    const response = await apiClient.get<User>(endpoints.usersMe);
    return response.data;
};
