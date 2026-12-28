/**
 * Video Processing Types
 * Types for video transcoding and processing workflows
 */

export const ProcessingStatus = {
    PENDING: 'PENDING',
    PROCESSING: 'PROCESSING',
    COMPLETED: 'COMPLETED',
    FAILED: 'FAILED',
} as const;

export type ProcessingStatus = typeof ProcessingStatus[keyof typeof ProcessingStatus];

export interface VideoProcessing {
    videoProcessingKey: string;
    lectureKey: string;
    status: ProcessingStatus;
    jobId?: string;
    outputUrls?: string; // JSON string
    thumbnailUrl?: string;
    errorMessage?: string;
    createdDate: string;
    updatedDate?: string;
}

export interface VideoProcessingDetail {
    videoProcessingKey: string;
    lectureKey: string;
    status: ProcessingStatus;
    jobId?: string;
    hlsUrl?: string;
    thumbnailUrl?: string;
    errorMessage?: string;
    createdDate: string;
    updatedDate?: string;
    progress?: number; // 0-100
}

export interface VideoOutputUrls {
    hlsMasterUrl?: string;
    thumbnailUrl?: string;
}

export interface ProcessingStats {
    pending: number;
    processing: number;
    completed: number;
    failed: number;
}

export interface StartProcessingRequest {
    lectureKey: string;
}

export interface StartProcessingResponse extends VideoProcessing { }

export interface ProcessingStatusBadgeProps {
    status: ProcessingStatus;
    progress?: number;
}

export interface SignedUrlResponse {
    url: string;
    expiresInMinutes: number;
}

export interface HlsStreamResponse {
    url: string;
    expiresInMinutes: number;
    signingQueryString: string;
}

export interface LocalStreamSessionResponse {
    url: string;
    expiresInMinutes: number;
}

/** hls: HLS (.m3u8) / progressive: mp4 等のプログレッシブ再生 */
export type VideoSourceType = 'hls' | 'progressive';
