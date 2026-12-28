import { useNavigate, useSearch } from '@tanstack/react-router'
import { Play } from 'lucide-react'
import { useEffect, useState } from 'react'
import { toast } from 'react-toastify'
import { fetchLecture } from '../../../api/adminLectureApi'
import { createLocalStreamSession, fetchDocumentUrl, fetchStreamUrl, fetchThumbnailUrl } from '../../../api/videoStreamingApi'
import { startVideoProcessing } from '../../../api/videoProcessingApi'
import { ProcessingStatus } from '../../../types/videoProcessing'
import VideoProcessingStatus from '../../../components/VideoProcessingStatus'
import PdfSection from '../../../components/student/lecture/PdfSection'
import VideoSection from '../../../components/student/lecture/VideoSection'
import { Lecture, LectureKind, StorageType } from '../../../types/lectures'

export default function AdminLecturePreview() {
    const { lectureKey } = useSearch({ from: '/admin/lecture/preview' })
    const navigate = useNavigate()
    const [lecture, setLecture] = useState<Lecture | null>(null)
    const [loading, setLoading] = useState(true)
    const [streamUrl, setStreamUrl] = useState<string | undefined>()
    const [signingQueryString, setSigningQueryString] = useState<string | undefined>()
    const [thumbnailUrl, setThumbnailUrl] = useState<string | undefined>()
    const [streamLoading, setStreamLoading] = useState(false)
    const [processingStatus, setProcessingStatus] = useState<ProcessingStatus | undefined>()
    const [documentUrl, setDocumentUrl] = useState<string | undefined>()
    const [documentLoading, setDocumentLoading] = useState(false)
    const [startingProcessing, setStartingProcessing] = useState(false)

    useEffect(() => {
        const load = async () => {
            try {
                const data = await fetchLecture(lectureKey)
                setLecture(data)
            } catch {
                toast.error('講義の取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }

        load()
    }, [lectureKey])

    useEffect(() => {
        if (!lecture || lecture.kind !== LectureKind.Video) return

        // ローカル保存: トークン付きURLで直接再生(HLS変換・サムネイルなし)
        if (lecture.storageType === StorageType.LOCAL) {
            const loadLocalStream = async () => {
                setStreamLoading(true)
                try {
                    const session = await createLocalStreamSession(lecture.courseKey, lectureKey)
                    setStreamUrl(session.url)
                } catch {
                    toast.error('動画の読み込みに失敗しました')
                } finally {
                    setStreamLoading(false)
                }
            }
            loadLocalStream()
            return
        }

        const loadStreamUrls = async () => {
            setStreamLoading(true)
            try {
                const [streamRes, thumbRes] = await Promise.allSettled([
                    fetchStreamUrl(lecture.courseKey, lectureKey),
                    fetchThumbnailUrl(lecture.courseKey, lectureKey),
                ])

                if (streamRes.status === 'fulfilled') {
                    setStreamUrl(streamRes.value.url)
                    setSigningQueryString(streamRes.value.signingQueryString)
                } else {
                    const err = streamRes.reason
                    const status = err?.response?.status
                    if (status === 400) {
                        setProcessingStatus(ProcessingStatus.PROCESSING)
                    } else if (status === 404) {
                        setProcessingStatus(ProcessingStatus.PENDING)
                    } else {
                        setProcessingStatus(ProcessingStatus.FAILED)
                    }
                }

                if (thumbRes.status === 'fulfilled') {
                    setThumbnailUrl(thumbRes.value.url)
                }
            } finally {
                setStreamLoading(false)
            }
        }

        loadStreamUrls()
    }, [lecture, lectureKey])

    useEffect(() => {
        if (!lecture || lecture.kind !== LectureKind.Document) return

        const loadDocumentUrl = async () => {
            setDocumentLoading(true)
            try {
                const res = await fetchDocumentUrl(lecture.courseKey, lectureKey)
                setDocumentUrl(res.url)
            } catch {
                toast.error('ドキュメントの読み込みに失敗しました')
            } finally {
                setDocumentLoading(false)
            }
        }

        loadDocumentUrl()
    }, [lecture, lectureKey])

    const handleStartProcessing = async () => {
        if (!lecture) return

        setStartingProcessing(true)
        try {
            await startVideoProcessing(lecture.lectureKey)
            toast.success('動画処理を開始しました')
        } catch (error: any) {
            const message = error.response?.data?.detail || '動画処理の開始に失敗しました'
            toast.error(message)
        } finally {
            setStartingProcessing(false)
        }
    }

    if (loading) {
        return (
            <div className="min-h-screen bg-background flex items-center justify-center">
                <div className="text-center text-outline">
                    <span className="material-symbols-outlined text-5xl mb-4 block animate-pulse">
                        hourglass_empty
                    </span>
                    <p className="text-sm font-body">読み込み中...</p>
                </div>
            </div>
        )
    }

    if (!lecture) {
        return (
            <div className="min-h-screen bg-background flex items-center justify-center">
                <div className="text-center text-outline">
                    <span className="material-symbols-outlined text-5xl mb-4 block">error_outline</span>
                    <p className="text-sm font-body">講義が見つかりません</p>
                </div>
            </div>
        )
    }

    const isVideo = lecture.kind === LectureKind.Video
    const isDocument = lecture.kind === LectureKind.Document
    const isLocal = lecture.storageType === StorageType.LOCAL

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="max-w-4xl mx-auto">
                <div className="flex justify-between items-center mb-6">
                    <h1 className="text-2xl font-bold">{lecture.title}</h1>
                    <button
                        onClick={() => navigate({
                            to: '/admin/lectures',
                            search: { courseKey: lecture.courseKey }
                        })}
                        className="px-4 py-2 text-gray-700 border border-gray-300 rounded hover:bg-gray-50"
                    >
                        一覧へ戻る
                    </button>
                </div>

                {isVideo && (
                    <VideoSection
                        streamUrl={streamUrl}
                        sourceType={isLocal ? 'progressive' : 'hls'}
                        signingQueryString={signingQueryString}
                        thumbnailUrl={thumbnailUrl}
                        title={lecture.title}
                        loading={streamLoading}
                        processingStatus={processingStatus}
                    />
                )}
                {isDocument && (
                    <PdfSection
                        documentUrl={documentUrl}
                        title={lecture.title}
                        loading={documentLoading}
                    />
                )}
                {!isVideo && !isDocument && (
                    <div className="bg-white shadow-md rounded-lg p-6">
                        <p className="text-gray-500">未対応のコンテンツタイプです。</p>
                    </div>
                )}

                {/* Video Processing Section (HLS変換は S3 保存の動画のみ) */}
                {isVideo && !isLocal && (
                    <div className="mt-6 bg-white shadow-md rounded-lg p-6">
                        <div className="flex justify-between items-center mb-4">
                            <h2 className="text-xl font-semibold">動画処理</h2>
                            <button
                                onClick={handleStartProcessing}
                                disabled={startingProcessing}
                                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
                            >
                                <Play className={`w-4 h-4 ${startingProcessing ? 'animate-pulse' : ''}`} />
                                {startingProcessing ? '開始中...' : 'HLS変換を開始'}
                            </button>
                        </div>

                        <VideoProcessingStatus
                            lectureKey={lecture.lectureKey}
                            autoRefresh={true}
                            refreshInterval={5000}
                        />
                    </div>
                )}
            </div>
        </div>
    )
}
