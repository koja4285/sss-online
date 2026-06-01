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
    lectureKey: string
): Promise<VideoProcessing> => {
    const response = await apiClient.post<VideoProcessing>(
        `${VIDEO_PROCESSING_API}/start/${lectureKey}`
    );
    return response.data;
};

/**
 * Get detailed status of a video processing job
 */
export const getVideoProcessingStatus = async (
    videoProcessingKey: string
): Promise<VideoProcessingDetail> => {
    const response = await apiClient.get<VideoProcessingDetail>(
        `${VIDEO_PROCESSING_API}/${videoProcessingKey}`
    );
    return response.data;
};

/**
 * Get processing status for a specific lecture
 */
export const getLectureProcessingStatus = async (
    lectureKey: string
): Promise<VideoProcessingDetail> => {
    const response = await apiClient.get<VideoProcessingDetail>(
        `${VIDEO_PROCESSING_API}/lecture/${lectureKey}`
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
        params.filterStatus = status;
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
    videoProcessingKey: string
): Promise<VideoProcessing> => {
    const response = await apiClient.post<VideoProcessing>(
        `${VIDEO_PROCESSING_API}/${videoProcessingKey}/retry`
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
    videoProcessingKey: string
): Promise<void> => {
    await apiClient.delete(`${VIDEO_PROCESSING_API}/${videoProcessingKey}`);
};

/**
 * Retry the latest failed video processing job for a lecture by lecture key
 */
export const retryProcessingByLectureKey = async (
    lectureKey: string
): Promise<VideoProcessing> => {
    const response = await apiClient.post<VideoProcessing>(
        `${VIDEO_PROCESSING_API}/lecture/${lectureKey}/retry`
    );
    return response.data;
};

