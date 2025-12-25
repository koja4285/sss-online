/**
 * マルチパートアップロード進捗表示コンポーネント
 * 
 * リアルタイムでアップロードの進捗、速度、残り時間を表示
 */

import { CheckCircle, Loader2, XCircle } from 'lucide-react';
import { UploadProgress } from '../services/multipartUpload';

interface MultipartUploadProgressProps {
    progress: UploadProgress | null;
    isUploading: boolean;
    error: string | null;
    fileName: string;
    onCancel?: () => void;
}

/**
 * バイト数を人間が読みやすい形式に変換
 */
function formatBytes(bytes: number): string {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
}

/**
 * 秒数を "分:秒" 形式に変換
 */
function formatTime(seconds: number): string {
    if (!isFinite(seconds) || seconds < 0) return '計算中...';

    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);

    if (mins === 0) {
        return `${secs}秒`;
    }
    return `${mins}分${secs}秒`;
}

export default function MultipartUploadProgress({
    progress,
    isUploading,
    error,
    fileName,
    onCancel,
}: MultipartUploadProgressProps) {
    // アップロード前
    if (!isUploading && !progress && !error) {
        return null;
    }

    return (
        <div className="bg-white border border-gray-200 rounded-lg p-6 shadow-sm">
            {/* ヘッダー */}
            <div className="flex items-start justify-between mb-4">
                <div className="flex items-center gap-3">
                    {error ? (
                        <XCircle className="w-6 h-6 text-red-500" />
                    ) : isUploading ? (
                        <Loader2 className="w-6 h-6 text-blue-500 animate-spin" />
                    ) : (
                        <CheckCircle className="w-6 h-6 text-green-500" />
                    )}

                    <div>
                        <h3 className="font-semibold text-gray-900">
                            {error ? 'アップロード失敗' : isUploading ? 'アップロード中' : 'アップロード完了'}
                        </h3>
                        <p className="text-sm text-gray-500 truncate max-w-md">{fileName}</p>
                    </div>
                </div>

                {isUploading && onCancel && (
                    <button
                        onClick={onCancel}
                        className="text-sm text-gray-500 hover:text-red-600 transition-colors"
                    >
                        キャンセル
                    </button>
                )}
            </div>

            {/* エラーメッセージ */}
            {error && (
                <div className="bg-red-50 border border-red-200 rounded-md p-3 mb-4">
                    <p className="text-sm text-red-800">{error}</p>
                </div>
            )}

            {/* 進捗情報 */}
            {progress && (
                <div className="space-y-4">
                    {/* プログレスバー */}
                    <div>
                        <div className="flex justify-between text-sm text-gray-600 mb-2">
                            <span>進行状況</span>
                            <span className="font-semibold">{progress.percentage.toFixed(1)}%</span>
                        </div>
                        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
                            <div
                                className="h-full bg-blue-500 transition-all duration-300 ease-out rounded-full"
                                style={{ width: `${progress.percentage}%` }}
                            />
                        </div>
                    </div>

                    {/* 詳細情報 */}
                    <div className="grid grid-cols-2 gap-4 text-sm">
                        {/* パーツ情報 */}
                        <div className="bg-gray-50 rounded-md p-3">
                            <div className="text-gray-500 mb-1">パーツ</div>
                            <div className="font-semibold text-gray-900">
                                {progress.uploadedParts} / {progress.totalParts}
                            </div>
                        </div>

                        {/* アップロード済みサイズ */}
                        <div className="bg-gray-50 rounded-md p-3">
                            <div className="text-gray-500 mb-1">サイズ</div>
                            <div className="font-semibold text-gray-900">
                                {formatBytes(progress.uploadedBytes)} / {formatBytes(progress.totalBytes)}
                            </div>
                        </div>

                        {/* アップロード速度 */}
                        <div className="bg-gray-50 rounded-md p-3">
                            <div className="text-gray-500 mb-1">速度</div>
                            <div className="font-semibold text-gray-900">
                                {progress.speed.toFixed(2)} MB/s
                            </div>
                        </div>

                        {/* 残り時間 */}
                        <div className="bg-gray-50 rounded-md p-3">
                            <div className="text-gray-500 mb-1">残り時間</div>
                            <div className="font-semibold text-gray-900">
                                {isUploading ? formatTime(progress.remainingTime) : '完了'}
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* 完了メッセージ */}
            {!isUploading && !error && progress && (
                <div className="mt-4 bg-green-50 border border-green-200 rounded-md p-3">
                    <p className="text-sm text-green-800">
                        動画のアップロードが正常に完了しました。
                    </p>
                </div>
            )}
        </div>
    );
}
