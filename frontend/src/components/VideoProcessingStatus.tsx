/**
 * VideoProcessingStatus Component
 * Displays video processing status with real-time updates and progress tracking
 */

import { CheckCircle, Clock, Loader2, RefreshCw, XCircle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import {
    getLectureProcessingStatus,
    getVideoProcessingStatus,
    retryVideoProcessing,
} from '../api/videoProcessingApi';
import {
    ProcessingStatus,
    VideoProcessingDetail,
} from '../types/videoProcessing';

const PS = ProcessingStatus;

interface VideoProcessingStatusProps {
    lectureKey?: string;
    videoProcessingKey?: string;
    autoRefresh?: boolean;
    refreshInterval?: number; // milliseconds
    onStatusChange?: (status: ProcessingStatus) => void;
}

export default function VideoProcessingStatus({
    lectureKey,
    videoProcessingKey,
    autoRefresh = true,
    refreshInterval = 5000,
    onStatusChange,
}: VideoProcessingStatusProps) {
    const [processing, setProcessing] = useState<VideoProcessingDetail | null>(
        null
    );
    const [loading, setLoading] = useState(true);
    const [retrying, setRetrying] = useState(false);

    const fetchStatus = async () => {
        try {
            let data: VideoProcessingDetail;

            if (videoProcessingKey) {
                data = await getVideoProcessingStatus(videoProcessingKey);
            } else if (lectureKey) {
                data = await getLectureProcessingStatus(lectureKey);
            } else {
                return;
            }

            setProcessing(data);

            // Notify status change
            if (onStatusChange && data.status !== processing?.status) {
                onStatusChange(data.status);
            }

            // Show toast for completed or failed status
            if (data.status === PS.COMPLETED && processing?.status !== PS.COMPLETED) {
                toast.success('動画の処理が完了しました！');
            } else if (data.status === PS.FAILED && processing?.status !== PS.FAILED) {
                toast.error('動画の処理が失敗しました');
            }
        } catch (error: any) {
            if (error.response?.status !== 404) {
                console.error('Failed to fetch processing status:', error);
            }
        } finally {
            setLoading(false);
        }
    };

    const handleRetry = async () => {
        if (!processing?.videoProcessingKey) return;

        setRetrying(true);
        try {
            await retryVideoProcessing(processing.videoProcessingKey);
            toast.success('処理を再開しました');
            fetchStatus();
        } catch (error) {
            console.error('Failed to retry processing:', error);
            toast.error('処理の再開に失敗しました');
        } finally {
            setRetrying(false);
        }
    };

    useEffect(() => {
        fetchStatus();

        // Set up polling for active jobs
        if (autoRefresh) {
            const interval = setInterval(() => {
                if (
                    processing?.status === PS.PENDING ||
                    processing?.status === PS.PROCESSING
                ) {
                    fetchStatus();
                }
            }, refreshInterval);

            return () => clearInterval(interval);
        }
    }, [lectureKey, videoProcessingKey, autoRefresh, refreshInterval]);

    if (loading) {
        return (
            <div className="flex items-center gap-2 text-gray-500">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="text-sm">読み込み中...</span>
            </div>
        );
    }

    if (!processing) {
        return (
            <div className="text-sm text-gray-500">
                処理記録がありません
            </div>
        );
    }

    return (
        <div className="space-y-3">
            {/* Status Badge */}
            <div className="flex items-center gap-3">
                <StatusBadge status={processing.status} progress={processing.progress} />

                {processing.status === PS.FAILED && (
                    <button
                        onClick={handleRetry}
                        disabled={retrying}
                        className="flex items-center gap-1 px-3 py-1 text-sm text-blue-600 hover:text-blue-700 disabled:opacity-50"
                    >
                        <RefreshCw className={`w-4 h-4 ${retrying ? 'animate-spin' : ''}`} />
                        再試行
                    </button>
                )}
            </div>

            {/* Progress Bar (for processing status) */}
            {processing.status === PS.PROCESSING && processing.progress !== undefined && (
                <div className="space-y-1">
                    <div className="flex justify-between text-sm">
                        <span className="text-gray-600">進行状況</span>
                        <span className="text-gray-900 font-medium">
                            {processing.progress}%
                        </span>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                            style={{ width: `${processing.progress}%` }}
                        />
                    </div>
                </div>
            )}

            {/* Job ID (if available) */}
            {processing.jobId && (
                <div className="text-xs text-gray-500">
                    Job ID: {processing.jobId}
                </div>
            )}

            {/* Error Message (if failed) */}
            {processing.status === PS.FAILED && processing.errorMessage && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-md">
                    <p className="text-sm text-red-800">
                        <strong>エラー:</strong> {processing.errorMessage}
                    </p>
                </div>
            )}

            {/* Output URLs (if completed) */}
            {processing.status === PS.COMPLETED && processing.hlsUrl && (
                <div className="p-3 bg-green-50 border border-green-200 rounded-md space-y-2">
                    <p className="text-sm font-medium text-green-800">処理完了</p>
                    <div className="text-xs text-gray-600">
                        <strong>HLS URL:</strong>{' '}
                        <span className="break-all">{processing.hlsUrl}</span>
                    </div>
                    {processing.thumbnailUrl && (
                        <div className="text-xs text-gray-600">
                            <strong>サムネイル:</strong>{' '}
                            <span className="break-all">{processing.thumbnailUrl}</span>
                        </div>
                    )}
                </div>
            )}

            {/* Timestamps */}
            <div className="text-xs text-gray-500 space-y-1">
                <div>作成日時: {new Date(processing.createdDate).toLocaleString('ja-JP')}</div>
                {processing.updatedDate && (
                    <div>更新日時: {new Date(processing.updatedDate).toLocaleString('ja-JP')}</div>
                )}
            </div>
        </div>
    );
}

/**
 * Status Badge Component
 */
function StatusBadge({
    status,
    progress,
}: {
    status: ProcessingStatus;
    progress?: number;
}) {
    const configs: Record<ProcessingStatus, { icon: React.ElementType; text: string; className: string }> = {
        PENDING: {
            icon: Clock,
            text: '待機中',
            className: 'bg-yellow-100 text-yellow-800 border-yellow-300',
        },
        PROCESSING: {
            icon: Loader2,
            text: '処理中',
            className: 'bg-blue-100 text-blue-800 border-blue-300',
        },
        COMPLETED: {
            icon: CheckCircle,
            text: '完了',
            className: 'bg-green-100 text-green-800 border-green-300',
        },
        FAILED: {
            icon: XCircle,
            text: '失敗',
            className: 'bg-red-100 text-red-800 border-red-300',
        },
    };

    const config = configs[status];
    const Icon = config.icon;

    return (
        <div
            className={`inline-flex items-center gap-2 px-3 py-1 rounded-full border text-sm font-medium ${config.className}`}
        >
            <Icon
                className={`w-4 h-4 ${status === PS.PROCESSING ? 'animate-spin' : ''}`}
            />
            <span>{config.text}</span>
            {status === PS.PROCESSING && progress !== undefined && (
                <span className="ml-1">({progress}%)</span>
            )}
        </div>
    );
}
