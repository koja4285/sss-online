import { useNavigate, useSearch } from '@tanstack/react-router'
import { Play } from 'lucide-react'
import { useEffect, useState } from 'react'
import { toast } from 'react-toastify'
import { apiClient } from '../../../api/apiClient'
import { startVideoProcessing } from '../../../api/videoProcessingApi'
import VideoProcessingStatus from '../../../components/VideoProcessingStatus'
import { Lecture, LectureKind } from '../../../types/lectures'

export default function AdminLecturePreview() {
    const { lectureKey } = useSearch({ from: '/admin/lecture/preview' })
    const navigate = useNavigate()
    const [lecture, setLecture] = useState<Lecture | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)
    const [startingProcessing, setStartingProcessing] = useState(false)

    useEffect(() => {
        const fetchLecture = async () => {
            try {
                const response = await apiClient.get<Lecture>(`/admin/lectures/${lectureKey}`)
                setLecture(response.data)
            } catch (error) {
                console.error('Failed to fetch lecture:', error)
                toast.error('講義の取得に失敗しました')
                setError('講義の取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }

        fetchLecture()
    }, [lectureKey])

    const handleStartProcessing = async () => {
        if (!lecture) return

        setStartingProcessing(true)
        try {
            await startVideoProcessing(lecture.lectureKey)
            toast.success('動画処理を開始しました')
        } catch (error: any) {
            console.error('Failed to start video processing:', error)
            const message = error.response?.data?.detail || '動画処理の開始に失敗しました'
            toast.error(message)
        } finally {
            setStartingProcessing(false)
        }
    }

    if (loading) {
        return <div className="p-4">読み込み中...</div>
    }

    if (error || !lecture) {
        return <div className="p-4 text-red-500">{error}</div>
    }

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

                <div className="bg-white shadow-md rounded-lg overflow-hidden">
                    {lecture.kind === LectureKind.Video ? (
                        <video
                            className="w-full aspect-video"
                            controls
                            src={lecture.url}
                            controlsList="nodownload"
                        >
                            <p>お使いのブラウザは動画の再生に対応していません。</p>
                        </video>
                    ) : lecture.kind === LectureKind.Document ? (
                        <iframe
                            src={lecture.url}
                            className="w-full h-[800px]"
                            title={lecture.title}
                        />
                    ) : (
                        <div className="p-6">
                            <p className="text-gray-500">未対応のコンテンツタイプです。</p>
                        </div>
                    )}
                </div>

                {/* Video Processing Section */}
                {lecture.kind === LectureKind.Video && (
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
