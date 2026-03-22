/**
 * S3マルチパートアップロードサービス
 * 
 * 大容量動画ファイルを高速かつ安定してアップロードするためのサービス。
 * ファイルを小さなパーツに分割し、並列アップロードを実現。
 */

import { apiClient } from '../api/apiClient';

// 並列アップロード数 (3-5が推奨)
const CONCURRENT_UPLOADS = 3;

// リトライ設定
const MAX_RETRIES = 3;
const RETRY_DELAY_MS = 1000;

export interface UploadProgress {
    uploadedParts: number;
    totalParts: number;
    uploadedBytes: number;
    totalBytes: number;
    percentage: number;
    speed: number; // MB/s
    remainingTime: number; // 秒
}

export interface UploadResult {
    success: boolean;
    key: string;
    location: string;
    etag: string;
    fileSize: number;
    displayFilename: string;
    message: string;
}

interface PartInfo {
    partNumber: number;
    url: string;
    chunk: Blob;
    uploaded: boolean;
    etag: string | null;
}

/**
 * スリープ関数
 */
const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

/**
 * ファイルをチャンクに分割
 */
function splitFileIntoChunks(file: File, partSize: number, lastPartSize: number): Blob[] {
    const chunks: Blob[] = [];
    let offset = 0;

    while (offset < file.size) {
        const isLastPart = offset + partSize >= file.size;
        const chunkSize = isLastPart ? lastPartSize : partSize;
        const chunk = file.slice(offset, offset + chunkSize);
        chunks.push(chunk);
        offset += chunkSize;
    }

    return chunks;
}

/**
 * 単一パーツをアップロード (リトライ機能付き)
 */
async function uploadPartWithRetry(
    url: string,
    chunk: Blob,
    partNumber: number,
    maxRetries: number = MAX_RETRIES
): Promise<string> {
    for (let attempt = 1; attempt <= maxRetries; attempt++) {
        try {
            const response = await fetch(url, {
                method: 'PUT',
                body: chunk,
                headers: {
                    'Content-Type': 'application/octet-stream',
                },
            });

            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const etag = response.headers.get('ETag');
            if (!etag) {
                throw new Error('ETag not found in response');
            }

            // ETagから引用符を除去
            return etag.replace(/"/g, '');

        } catch (error) {
            console.error(`Part ${partNumber} upload attempt ${attempt} failed:`, error);

            if (attempt === maxRetries) {
                throw new Error(`Part ${partNumber} のアップロードに失敗しました: ${error}`);
            }

            // エクスポネンシャルバックオフ
            await sleep(RETRY_DELAY_MS * attempt);
        }
    }

    throw new Error(`Part ${partNumber} のアップロードに失敗しました`);
}

/**
 * マルチパートアップロードのメインクラス
 */
export class MultipartUploader {
    private file: File;
    private courseKey: string;
    private lectureKey: string;
    private onProgress?: (progress: UploadProgress) => void;

    private uploadId: string | null = null;
    private key: string | null = null;
    private parts: PartInfo[] = [];
    private startTime: number = 0;
    private uploadedBytes: number = 0;
    private aborted: boolean = false;

    constructor(
        file: File,
        courseKey: string,
        lectureKey: string,
        onProgress?: (progress: UploadProgress) => void
    ) {
        this.file = file;
        this.courseKey = courseKey;
        this.lectureKey = lectureKey;
        this.onProgress = onProgress;
    }

    /**
     * アップロードを開始
     */
    async upload(): Promise<UploadResult> {
        this.startTime = Date.now();
        this.aborted = false;

        try {
            // Step 1: マルチパートアップロードを初期化
            const initResponse = await apiClient.post('/admin/upload/multipart/init', {
                filename: this.file.name,
                file_size: this.file.size,
                content_type: this.file.type,
                course_key: this.courseKey,
                lecture_key: this.lectureKey,
            });

            this.uploadId = initResponse.data.uploadId;
            this.key = initResponse.data.key;
            const partSize = initResponse.data.partSize;
            const numParts = initResponse.data.numParts;
            const lastPartSize = initResponse.data.lastPartSize;

            console.log(`Multipart upload initialized: ${numParts} parts, ${(partSize / 1024 / 1024).toFixed(2)}MB each`);

            // Step 2: 署名付きURLを取得
            const urlResponse = await apiClient.post('/admin/upload/multipart/urls', {
                key: this.key,
                upload_id: this.uploadId,
                num_parts: numParts,
            });

            const urls = urlResponse.data.urls;

            // Step 3: ファイルを分割
            const chunks = splitFileIntoChunks(this.file, partSize, lastPartSize);

            // パーツ情報を準備
            this.parts = urls.map((urlInfo: any, index: number) => ({
                partNumber: urlInfo.part_number,
                url: urlInfo.url,
                chunk: chunks[index],
                uploaded: false,
                etag: null,
            }));

            // Step 4: 並列アップロード
            await this.uploadPartsInParallel();

            // 中断された場合
            if (this.aborted) {
                await this.abortUpload();
                throw new Error('アップロードがキャンセルされました');
            }

            // Step 5: アップロード完了
            const completeResponse = await apiClient.post('/admin/upload/multipart/complete', {
                key: this.key,
                upload_id: this.uploadId,
                parts: this.parts.map(p => ({
                    PartNumber: p.partNumber,
                    ETag: p.etag,
                })),
            });

            console.log('Multipart upload completed successfully');

            return {
                success: true,
                key: completeResponse.data.key,
                location: completeResponse.data.location,
                etag: completeResponse.data.etag,
                fileSize: completeResponse.data.file_size,
                displayFilename: completeResponse.data.display_filename,
                message: completeResponse.data.message,
            };

        } catch (error) {
            console.error('Multipart upload failed:', error);

            // エラー時は自動的に中断
            if (this.uploadId && this.key && !this.aborted) {
                await this.abortUpload();
            }

            throw error;
        }
    }

    /**
     * パーツを並列アップロード
     */
    private async uploadPartsInParallel(): Promise<void> {
        const totalParts = this.parts.length;

        for (let i = 0; i < totalParts; i += CONCURRENT_UPLOADS) {
            // 中断チェック
            if (this.aborted) {
                break;
            }

            const batch = this.parts.slice(i, i + CONCURRENT_UPLOADS);

            // バッチ内のパーツを並列アップロード
            await Promise.all(
                batch.map(async (part) => {
                    if (this.aborted) return;

                    try {
                        const etag = await uploadPartWithRetry(part.url, part.chunk, part.partNumber);
                        part.etag = etag;
                        part.uploaded = true;

                        // 進捗更新
                        this.uploadedBytes += part.chunk.size;
                        this.updateProgress();

                    } catch (error) {
                        console.error(`Failed to upload part ${part.partNumber}:`, error);
                        throw error;
                    }
                })
            );
        }
    }

    /**
     * 進捗情報を更新
     */
    private updateProgress(): void {
        if (!this.onProgress) return;

        const uploadedParts = this.parts.filter(p => p.uploaded).length;
        const totalParts = this.parts.length;
        const percentage = (uploadedParts / totalParts) * 100;

        // アップロード速度を計算 (MB/s)
        const elapsedSeconds = (Date.now() - this.startTime) / 1000;
        const uploadedMB = this.uploadedBytes / (1024 * 1024);
        const speed = elapsedSeconds > 0 ? uploadedMB / elapsedSeconds : 0;

        // 残り時間を推定 (秒)
        const remainingBytes = this.file.size - this.uploadedBytes;
        const remainingMB = remainingBytes / (1024 * 1024);
        const remainingTime = speed > 0 ? remainingMB / speed : 0;

        this.onProgress({
            uploadedParts,
            totalParts,
            uploadedBytes: this.uploadedBytes,
            totalBytes: this.file.size,
            percentage,
            speed,
            remainingTime,
        });
    }

    /**
     * アップロードをキャンセル
     */
    async abort(): Promise<void> {
        this.aborted = true;
        await this.abortUpload();
    }

    /**
     * サーバーにアップロードの中断を通知
     */
    private async abortUpload(): Promise<void> {
        if (!this.uploadId || !this.key) return;

        try {
            await apiClient.post('/admin/upload/multipart/abort', {
                key: this.key,
                upload_id: this.uploadId,
            });
            console.log('Multipart upload aborted');
        } catch (error) {
            console.error('Failed to abort multipart upload:', error);
        }
    }
}

/**
 * マルチパートアップロードを実行する便利関数
 */
export async function uploadVideoMultipart(
    file: File,
    courseKey: string,
    lectureKey: string,
    onProgress?: (progress: UploadProgress) => void
): Promise<UploadResult> {
    const uploader = new MultipartUploader(file, courseKey, lectureKey, onProgress);
    return await uploader.upload();
}
