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
    lectureKey?: string
}

export interface CompleteMultipartResponse {
    success: boolean
    s3Key: string
    location: string
    etag: string
    fileSize: number
    displayFilename: string
    message: string
    videoProcessingStarted?: boolean
}

// --- Abort ---

export interface AbortMultipartRequest {
    s3Key: string
    uploadId: string
}
