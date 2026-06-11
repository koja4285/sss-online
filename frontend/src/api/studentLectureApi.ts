import {
    AutoCompleteResult,
    LectureProgressResponse,
    StudentLectureListWithProgressResponse,
    StudentLectureResponse,
    UserLectureStatus,
} from '../types/lectures'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchStudentLectures = async (courseKey: string): Promise<StudentLectureListWithProgressResponse> => {
    const response = await apiClient.get<StudentLectureListWithProgressResponse>(endpoints.studentLectures, {
        params: { courseKey },
    })
    return response.data
}

export const fetchStudentLecture = async (lectureKey: string): Promise<StudentLectureResponse> => {
    const response = await apiClient.get<StudentLectureResponse>(endpoints.studentLectureDetail(lectureKey))
    return response.data
}

export const fetchInProgressLectures = async (): Promise<StudentLectureResponse[]> => {
    const response = await apiClient.get<StudentLectureResponse[]>(endpoints.studentLecturesInProgress)
    return response.data
}

export const updateStudentLectureStatus = async (
    lectureKey: string,
    status: UserLectureStatus,
): Promise<StudentLectureResponse> => {
    const response = await apiClient.patch<StudentLectureResponse>(endpoints.studentLectureDetail(lectureKey), {
        status,
    })
    return response.data
}

export const postLectureProgress = async (
    lectureKey: string,
    watchTimeSeconds: number,
    progressPercentage: number,
): Promise<AutoCompleteResult> => {
    const response = await apiClient.post<AutoCompleteResult>(
        endpoints.studentLectureProgress(lectureKey),
        { watchTimeSeconds, progressPercentage },
    )
    return response.data
}

export const getLectureProgress = async (
    lectureKey: string,
): Promise<LectureProgressResponse> => {
    const response = await apiClient.get<LectureProgressResponse>(
        endpoints.studentLectureProgress(lectureKey),
    )
    return response.data
}

export const postDocumentProgress = async (
    lectureKey: string,
    pageNumber: number,
    totalPages: number,
): Promise<AutoCompleteResult> => {
    const response = await apiClient.post<AutoCompleteResult>(
        endpoints.studentLectureDocumentProgress(lectureKey),
        { pageNumber, totalPages },
    )
    return response.data
}
