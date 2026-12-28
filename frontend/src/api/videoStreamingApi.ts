import {
    HlsStreamResponse,
    LocalStreamSessionResponse,
    SignedUrlResponse,
} from '../types/videoProcessing'
import { apiClient } from './apiClient'
import { endpoints } from './endpoints'

export const fetchStreamUrl = async (
    courseKey: string,
    lectureKey: string,
): Promise<HlsStreamResponse> => {
    const response = await apiClient.get<HlsStreamResponse>(
        endpoints.streamUrl(courseKey, lectureKey),
    )
    return response.data
}

export const fetchThumbnailUrl = async (
    courseKey: string,
    lectureKey: string,
): Promise<SignedUrlResponse> => {
    const response = await apiClient.get<SignedUrlResponse>(
        endpoints.thumbnailUrl(courseKey, lectureKey),
    )
    return response.data
}

export const fetchDocumentUrl = async (
    courseKey: string,
    lectureKey: string,
): Promise<SignedUrlResponse> => {
    const response = await apiClient.get<SignedUrlResponse>(
        endpoints.documentUrl(courseKey, lectureKey),
    )
    return response.data
}

// ローカル(uploads)動画のストリーミングセッションを発行する。
// バックエンドは相対パスを返すため、<video> が直接読み込めるようAPIのベースURLを付与する。
export const createLocalStreamSession = async (
    courseKey: string,
    lectureKey: string,
): Promise<LocalStreamSessionResponse> => {
    const response = await apiClient.post<LocalStreamSessionResponse>(
        endpoints.localStreamSession(courseKey, lectureKey),
    )
    return {
        ...response.data,
        url: `${apiClient.defaults.baseURL ?? ''}${response.data.url}`,
    }
}
