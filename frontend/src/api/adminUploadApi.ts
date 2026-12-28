import {
    AbortMultipartRequest,
    CompleteMultipartRequest,
    CompleteMultipartResponse,
    DocumentUploadResponse,
    LocalUploadResponse,
    MultipartUploadInitRequest,
    MultipartUploadInitResponse,
    PartUrlRequest,
    PartUrlResponse,
} from '../types/upload'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const initMultipartUpload = async (
    data: MultipartUploadInitRequest,
): Promise<MultipartUploadInitResponse> => {
    const response = await apiClient.post<MultipartUploadInitResponse>(
        endpoints.adminMultipartInit,
        data,
    )
    return response.data
}

export const getMultipartUploadUrls = async (
    data: PartUrlRequest,
): Promise<PartUrlResponse> => {
    const response = await apiClient.post<PartUrlResponse>(
        endpoints.adminMultipartUrls,
        data,
    )
    return response.data
}

export const completeMultipartUpload = async (
    data: CompleteMultipartRequest,
): Promise<CompleteMultipartResponse> => {
    const response = await apiClient.post<CompleteMultipartResponse>(
        endpoints.adminMultipartComplete,
        data,
    )
    return response.data
}

export const abortMultipartUpload = async (
    data: AbortMultipartRequest,
): Promise<void> => {
    await apiClient.post(endpoints.adminMultipartAbort, data)
}

// ローカルストレージ(uploads)へ動画をアップロードする。返却される url を lecture.url に保存する。
export const uploadLocalVideo = async (
    file: File,
    onUploadProgress?: (progress: number) => void,
): Promise<LocalUploadResponse> => {
    const formData = new FormData()
    formData.append('file', file)

    const response = await apiClient.post<LocalUploadResponse>(
        endpoints.adminUploadLocal,
        formData,
        {
            headers: { 'Content-Type': 'multipart/form-data' },
            onUploadProgress: (progressEvent) => {
                if (onUploadProgress && progressEvent.total) {
                    const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
                    onUploadProgress(percent)
                }
            },
        },
    )
    return response.data
}

export const uploadDocument = async (
    file: File,
    courseKey: string,
    onUploadProgress?: (progress: number) => void,
): Promise<DocumentUploadResponse> => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('course_key', courseKey)

    const response = await apiClient.post<DocumentUploadResponse>(
        endpoints.adminUploadDocument,
        formData,
        {
            headers: { 'Content-Type': 'multipart/form-data' },
            onUploadProgress: (progressEvent) => {
                if (onUploadProgress && progressEvent.total) {
                    const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total)
                    onUploadProgress(percent)
                }
            },
        },
    )
    return response.data
}
