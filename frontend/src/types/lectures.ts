import { ProcessingStatus } from './videoProcessing'

export enum LectureKind {
    Video = 1,
    Document = 2,
    Quiz = 3
}

export interface Lecture {
    lectureKey: string;
    title: string;
    kind?: LectureKind;
    courseKey: string;
    parentLectureKey?: string;
    url?: string;
    fileName?: string;
    left?: number;
    right?: number;
    sortNo: number;
    createdDate: string;
    updatedDate?: string;
    videoProcessingStatus?: ProcessingStatus;
}

export type UserLectureStatus = "IN_PROGRESS" | "COMPLETED";

export interface StudentLectureResponse extends Lecture {
    status: UserLectureStatus | null;
    lastWatchedPosition: number | null;
    lastWatchedProgressPercentage: number | null;
}

export interface LectureProgressUpdate {
    watchTimeSeconds: number;
    progressPercentage: number;
}

export interface DocumentProgressUpdate {
    pageNumber: number;
    totalPages: number;
}

export interface LectureProgressResponse {
    watchTimeSeconds: number;
    progressPercentage: number;
    reviewCount: number;
    lastReviewedDate: string | null;
    status: UserLectureStatus | null;
    totalWatchDurationSeconds: number;
}

export interface AutoCompleteResult {
    status: UserLectureStatus;
    isAutoCompleted: boolean;
}

export interface StudentLectureListWithProgressResponse {
    progressPercentage: number;
    lectures: StudentLectureResponse[];
}

export interface AdminUserLectureActivity {
    userKey?: string;
    studentName: string;
    courseKey?: string;
    courseTitle: string;
    lectureKey?: string;
    lectureTitle: string;
    status: UserLectureStatus;
    when: string;
}

export interface LectureCreate {
    title: string;
    courseKey: string;
    kind?: LectureKind;
    url?: string;
    fileName?: string;
    sortNo?: number;
    parentLectureKey?: string;
}

export interface LectureUpdate {
    title?: string;
    kind?: LectureKind;
    url?: string;
    fileName?: string;
    sortNo?: number;
    parentLectureKey?: string;
}
