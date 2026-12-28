// --- Multipart Init ---

export interface MultipartUploadInitRequest {
    filename: string
    fileSize: number
    courseKey: string
}

export interface MultipartUploadInitResponse {
    uploadId: string
    s3Key: string
    partSize: number
    numParts: number
    lastPartSize: number
    alreadyExists: boolean
}

// --- Part URLs ---

export interface PartUrlRequest {
    s3Key: string
    uploadId: string
    numParts: number
}

export interface PresignedPartUrl {
    partNumber: number
    url: string
}

export interface PartUrlResponse {
    success: boolean
    urls: PresignedPartUrl[]
    expiresIn: number
    message: string
}

// --- Complete ---

export interface UploadPart {
    PartNumber: number
    ETag: string
}

export interface CompleteMultipartRequest {
    s3Key: string
    uploadId: string
    parts: UploadPart[]
}

export interface CompleteMultipartResponse {
    success: boolean
    s3Key: string
    location: string
    etag: string
    fileSize: number
    displayFilename: string
    message: string
}

// --- Abort ---

export interface AbortMultipartRequest {
    s3Key: string
    uploadId: string
}

// --- Document Upload ---

export interface DocumentUploadResponse {
    success: boolean
    filename: string
    s3Key: string
    s3Url: string
    fileSize: number
    displayFilename: string
    message: string
}

// --- Local Upload (uploads directory) ---

export interface LocalUploadResponse {
    filename: string
    url: string // 保存ファイル名。lecture.url に保存し、storageType を LOCAL にする
    fileSize: number
    message: string
}
