export interface Course {
    id: number;
    title: string;
    description: string | null;
    createdDate: string;
    updatedDate: string | null;
    sortNo: number;
    userCount: number;
    lectureCount: number;
    userIds?: number[];
}

export interface CourseCreate {
    title: string;
    description?: string;
    sortNo?: number;
    userIds?: number[];
}

export interface CourseUpdate {
    title?: string;
    description?: string;
    sortNo?: number;
    userIds?: number[];
}