export enum LectureKind {
    Video = 1,
    Document = 2,
    Quiz = 3
}

export interface Lecture {
    id: number;
    title: string;
    kind?: LectureKind;
    courseId: number;
    parentLectureId?: number;
    url?: string;
    fileName?: string;
    left?: number;
    right?: number;
    sortNo: number;
    createdDate: string;
    updatedDate?: string;
}

export interface LectureCreate {
    title: string;
    kind?: LectureKind;
    url?: string;
    fileName?: string;
    sortNo?: number;
    parentLectureId?: number;
}

export interface LectureUpdate {
    title?: string;
    kind?: LectureKind;
    url?: string;
    fileName?: string;
    sortNo?: number;
    parentLectureId?: number;
}
