import { useState, useEffect } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { apiClient } from '../../../api/client'
import { Lecture, LectureKind } from '../../../types/lectures'
import { toast } from 'react-toastify'

export default function AdminLecturePreview() {
    const { lectureId } = useSearch({ from: '/admin/lecture/preview' })
    const navigate = useNavigate()
    const [lecture, setLecture] = useState<Lecture | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)

    useEffect(() => {
        const fetchLecture = async () => {
            try {
                const response = await apiClient.get<Lecture>(`/admin/lectures/${lectureId}`)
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
    }, [lectureId])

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
                            search: { courseId: lecture.courseId.toString() }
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
            </div>
        </div>
    )
}
