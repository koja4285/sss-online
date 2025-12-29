/**
 * Video Processing Types
 * Types for video transcoding and processing workflows
 */

export type ProcessingStatus = 'pending' | 'processing' | 'completed' | 'failed';

export interface VideoProcessing {
    id: number;
    lectureId: number;
    status: ProcessingStatus;
    jobId?: string;
    outputUrls?: string; // JSON string
    thumbnailUrl?: string;
    errorMessage?: string;
    createdDate: string;
    updatedDate?: string;
}

export interface VideoProcessingDetail {
    id: number;
    lectureId: number;
    status: ProcessingStatus;
    jobId?: string;
    outputUrls?: {
        hlsMasterUrl?: string;
        thumbnailUrl?: string;
    };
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
    lectureId: number;
}

export interface StartProcessingResponse extends VideoProcessing { }

export interface ProcessingStatusBadgeProps {
    status: ProcessingStatus;
    progress?: number;
}
