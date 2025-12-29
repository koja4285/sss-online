/**
 * Video Processing API Client
 * API functions for managing video transcoding and processing
 */

import {
    ProcessingStats,
    ProcessingStatus,
    VideoProcessing,
    VideoProcessingDetail,
} from '../types/videoProcessing';
import { apiClient } from './apiClient';

const VIDEO_PROCESSING_API = '/admin/video-processing';

/**
 * Start video processing for a lecture
 */
export const startVideoProcessing = async (
    lectureId: number
): Promise<VideoProcessing> => {
    const response = await apiClient.post<VideoProcessing>(
        `${VIDEO_PROCESSING_API}/start/${lectureId}`
    );
    return response.data;
};

/**
 * Get detailed status of a video processing job
 */
export const getVideoProcessingStatus = async (
    processingId: number
): Promise<VideoProcessingDetail> => {
    const response = await apiClient.get<VideoProcessingDetail>(
        `${VIDEO_PROCESSING_API}/${processingId}`
    );
    return response.data;
};

/**
 * Get processing status for a specific lecture
 */
export const getLectureProcessingStatus = async (
    lectureId: number
): Promise<VideoProcessingDetail> => {
    const response = await apiClient.get<VideoProcessingDetail>(
        `${VIDEO_PROCESSING_API}/lecture/${lectureId}`
    );
    return response.data;
};

/**
 * List video processing jobs with optional status filter
 */
export const listVideoProcessing = async (
    status?: ProcessingStatus,
    skip: number = 0,
    limit: number = 100
): Promise<VideoProcessing[]> => {
    const params: Record<string, string | number> = { skip, limit };
    if (status) {
        params.status = status;
    }

    const response = await apiClient.get<VideoProcessing[]>(
        VIDEO_PROCESSING_API,
        { params }
    );
    return response.data;
};

/**
 * Retry a failed video processing job
 */
export const retryVideoProcessing = async (
    processingId: number
): Promise<VideoProcessing> => {
    const response = await apiClient.post<VideoProcessing>(
        `${VIDEO_PROCESSING_API}/${processingId}/retry`
    );
    return response.data;
};

/**
 * Get processing statistics
 */
export const getProcessingStats = async (): Promise<ProcessingStats> => {
    const response = await apiClient.get<ProcessingStats>(
        `${VIDEO_PROCESSING_API}/stats/overview`
    );
    return response.data;
};

/**
 * Delete a processing record
 */
export const deleteProcessingRecord = async (
    processingId: number
): Promise<void> => {
    await apiClient.delete(`${VIDEO_PROCESSING_API}/${processingId}`);
};
