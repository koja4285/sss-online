import { apiClient } from "./apiClient";
import { endpoints } from "./endpoints";
import type { Course } from "../types/courses";

export const fetchStudentCourses = async (): Promise<Course[]> => {
    const response = await apiClient.get<Course[]>(endpoints.studentCourses);
    return response.data;
};
