/**
 * S3マルチパートアップロードサービス
 * 
 * 大容量動画ファイルを高速かつ安定してアップロードするためのサービス。
 * ファイルを小さなパーツに分割し、並列アップロードを実現。
 */

import {
    abortMultipartUpload,
    completeMultipartUpload,
    getMultipartUploadUrls,
    initMultipartUpload,
} from '../api/adminUploadApi'
import {
    CompleteMultipartResponse,
    PresignedPartUrl,
} from '../types/upload'

// 並列アップロード数
const CONCURRENT_UPLOADS = 4;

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
    s3Key: string;
    location: string;
    etag: string;
    fileSize: number;
    displayFilename: string;
    message: string;
    alreadyExists?: boolean;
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
    private onProgress?: (progress: UploadProgress) => void;

    private uploadId: string | null = null;
    private s3Key: string | null = null;
    private parts: PartInfo[] = [];
    private startTime: number = 0;
    private uploadedBytes: number = 0;
    private aborted: boolean = false;

    constructor(
        file: File,
        courseKey: string,
        onProgress?: (progress: UploadProgress) => void
    ) {
        this.file = file;
        this.courseKey = courseKey;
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
            const initData = await initMultipartUpload({
                filename: this.file.name,
                fileSize: this.file.size,
                courseKey: this.courseKey,
            });

            this.s3Key = initData.s3Key;

            // 重複チェック: 同名ファイルが存在する場合はアップロードをスキップ
            if (initData.alreadyExists) {
                const displayFilename = initData.s3Key.split('/').pop() || this.file.name;
                return {
                    success: true,
                    s3Key: initData.s3Key,
                    location: '',
                    etag: '',
                    fileSize: this.file.size,
                    displayFilename,
                    message: '既存のファイルを使用します',
                    alreadyExists: true,
                };
            }

            this.uploadId = initData.uploadId;

            console.log(`Multipart upload initialized: ${initData.numParts} parts, ${(initData.partSize / 1024 / 1024).toFixed(2)}MB each`);

            // Step 2: 署名付きURLを取得
            const urlData = await getMultipartUploadUrls({
                s3Key: this.s3Key,
                uploadId: this.uploadId,
                numParts: initData.numParts,
            });

            // Step 3: ファイルを分割
            const chunks = splitFileIntoChunks(this.file, initData.partSize, initData.lastPartSize);

            // パーツ情報を準備
            this.parts = urlData.urls.map((urlInfo: PresignedPartUrl, index: number) => ({
                partNumber: urlInfo.partNumber,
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
            const completeData: CompleteMultipartResponse = await completeMultipartUpload({
                s3Key: this.s3Key,
                uploadId: this.uploadId,
                parts: this.parts.map(p => ({
                    PartNumber: p.partNumber,
                    ETag: p.etag!,
                })),
            });

            console.log('Multipart upload completed successfully');

            return {
                success: completeData.success,
                s3Key: completeData.s3Key,
                location: completeData.location,
                etag: completeData.etag,
                fileSize: completeData.fileSize,
                displayFilename: completeData.displayFilename,
                message: completeData.message,
            };

        } catch (error) {
            console.error('Multipart upload failed:', error);

            // エラー時は自動的に中断
            if (this.uploadId && this.s3Key && !this.aborted) {
                await this.abortUpload();
            }

            throw error;
        }
    }

    /**
     * パーツを並列アップロード (ワーカープール方式)
     * 常にCONCURRENT_UPLOADS数のアップロードを維持し、完了したワーカーは即座に次のパーツを取得
     */
    private async uploadPartsInParallel(): Promise<void> {
        const pendingParts = [...this.parts];
        const errors: Error[] = [];

        const worker = async () => {
            while (pendingParts.length > 0) {
                if (this.aborted) return;

                const part = pendingParts.shift()!;
                try {
                    const etag = await uploadPartWithRetry(part.url, part.chunk, part.partNumber);
                    part.etag = etag;
                    part.uploaded = true;

                    this.uploadedBytes += part.chunk.size;
                    this.updateProgress();
                } catch (error) {
                    console.error(`Failed to upload part ${part.partNumber}:`, error);
                    errors.push(error instanceof Error ? error : new Error(String(error)));
                    return;
                }
            }
        };

        await Promise.all(Array.from({ length: CONCURRENT_UPLOADS }, () => worker()));

        if (errors.length > 0) {
            throw errors[0];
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
        if (!this.uploadId || !this.s3Key) return;

        try {
            await abortMultipartUpload({
                s3Key: this.s3Key,
                uploadId: this.uploadId,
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
    onProgress?: (progress: UploadProgress) => void
): Promise<UploadResult> {
    const uploader = new MultipartUploader(file, courseKey, onProgress);
    return await uploader.upload();
}
