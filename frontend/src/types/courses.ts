export interface Course {
    courseKey: string;
    title: string;
    description: string | null;
    createdDate: string;
    updatedDate: string | null;
    sortNo: number;
    userCount: number;
    lectureCount: number;
    userKeys?: string[];
}

export interface CourseCreate {
    title: string;
    description?: string;
    sortNo?: number;
    userKeys?: string[];
}

export interface CourseUpdate {
    title?: string;
    description?: string;
    sortNo?: number;
    userKeys?: string[];
}