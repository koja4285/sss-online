import { useState, useRef } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { apiClient } from '../../../api/client'
import { LectureCreate, LectureKind } from '../../../types/lectures'
import { toast } from 'react-toastify'
import { CheckCircleIcon } from 'lucide-react'

interface UploadState {
    file: File | null;
    progress: number;
    isUploaded: boolean;
    error: string | null;
    fileName?: string;
    url?: string;
}

export default function AdminLectureAdd() {
    const navigate = useNavigate()
    const { courseId } = useSearch({ from: '/admin/lecture/add' })
    const [loading, setLoading] = useState(false)
    const fileInputRef = useRef<HTMLInputElement>(null)
    const [uploadState, setUploadState] = useState<UploadState>({
        file: null,
        progress: 0,
        isUploaded: false,
        error: null,
        fileName: undefined,
        url: undefined
    })

    const [lectureData, setLectureData] = useState<LectureCreate>({
        title: '',
        kind: LectureKind.Video,
        sortNo: 0,
    })

    const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return

        // Validate file type
        const isVideo = file.type.startsWith('video/')
        const isPdf = file.type === 'application/pdf'
        const isValidType = lectureData.kind === LectureKind.Video ? isVideo : isPdf

        if (!isValidType) {
            const expectedType = lectureData.kind === LectureKind.Video ? '動画' : 'PDF'
            toast.error(`${expectedType}ファイルを選択してください`)
            if (fileInputRef.current) {
                fileInputRef.current.value = ''
            }
            return
        }

        setUploadState({
            file,
            progress: 0,
            isUploaded: false,
            error: null,
            fileName: undefined,
            url: undefined
        })

        // Start upload immediately
        const formData = new FormData()
        formData.append('file', file)

        try {
            const response = await apiClient.post('/admin/upload', formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                },
                onUploadProgress: (progressEvent) => {
                    const progress = progressEvent.total
                        ? Math.round((progressEvent.loaded * 100) / progressEvent.total)
                        : 0
                    setUploadState(prev => ({ ...prev, progress }))
                },
            })

            setUploadState(prev => ({
                ...prev,
                isUploaded: true,
                error: null,
                fileName: response.data.filename,
                url: response.data.url
            }))
        } catch (error) {
            console.error('Upload failed:', error)
            setUploadState(prev => ({
                ...prev,
                error: 'アップロードに失敗しました'
            }))
            if (fileInputRef.current) {
                fileInputRef.current.value = ''
            }
        }
    }

    const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
        e.preventDefault()
        if (!uploadState.file || !uploadState.fileName || !uploadState.isUploaded) {
            toast.error('ファイルをアップロードしてください')
            return
        }

        setLoading(true)
        try {
            await apiClient.post('/admin/lectures', {
                ...lectureData,
                fileName: uploadState.fileName,
                url: uploadState.url,
            }, {
                params: { courseId }
            })

            toast.success('講義を作成しました')
            navigate({
                to: '/admin/lectures',
                search: { courseId }
            })
        } catch (error) {
            console.error('Failed to create lecture:', error)
            toast.error('講義の作成に失敗しました')
        } finally {
            setLoading(false)
        }
    }

    const getFileInputAccept = () => {
        return lectureData.kind === LectureKind.Video
            ? 'video/*'
            : '.pdf,application/pdf'
    }

    return (
        <div className="container mx-auto px-4 py-8">
            <div className="max-w-2xl mx-auto">
                <h1 className="text-2xl font-bold mb-6">講義を追加</h1>
                <div className="bg-white shadow-md rounded-lg p-6">
                    <form onSubmit={handleSubmit} className="space-y-6">
                        <div>
                            <label htmlFor="title" className="block text-sm font-medium text-gray-700">
                                講義名 <span className="text-red-500">*</span>
                            </label>
                            <input
                                type="text"
                                id="title"
                                required
                                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                                value={lectureData.title}
                                onChange={(e) => setLectureData({ ...lectureData, title: e.target.value })}
                            />
                        </div>

                        <div>
                            <label htmlFor="kind" className="block text-sm font-medium text-gray-700">
                                種類 <span className="text-red-500">*</span>
                            </label>
                            <select
                                id="kind"
                                required
                                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                                value={lectureData.kind}
                                onChange={(e) => {
                                    setLectureData({ ...lectureData, kind: Number(e.target.value) })
                                    // Reset file input when type changes
                                    if (fileInputRef.current) {
                                        fileInputRef.current.value = ''
                                    }
                                    setUploadState({
                                        file: null,
                                        progress: 0,
                                        isUploaded: false,
                                        error: null,
                                        fileName: undefined
                                    })
                                }}
                            >
                                <option value={LectureKind.Video}>動画</option>
                                <option value={LectureKind.Document}>資料</option>
                            </select>
                        </div>

                        <div>
                            <label htmlFor="file" className="block text-sm font-medium text-gray-700">
                                ファイル <span className="text-red-500">*</span>
                            </label>
                            <div className="mt-1 flex items-center space-x-2">
                                <input
                                    type="file"
                                    id="file"
                                    ref={fileInputRef}
                                    accept={getFileInputAccept()}
                                    onChange={handleFileChange}
                                    required
                                    className="block w-full text-sm text-gray-500
                                        file:mr-4 file:py-2 file:px-4
                                        file:rounded-md file:border-0
                                        file:text-sm file:font-medium
                                        file:bg-blue-50 file:text-blue-700
                                        hover:file:bg-blue-100"
                                />
                                {uploadState.isUploaded && (
                                    <CheckCircleIcon className="h-5 w-5 text-green-500" />
                                )}
                            </div>
                            {uploadState.file && !uploadState.isUploaded && (
                                <div className="mt-2">
                                    <div className="relative pt-1">
                                        <div className="flex mb-2 items-center justify-between">
                                            <div>
                                                <span className="text-xs font-semibold inline-block text-blue-600">
                                                    {uploadState.progress}%
                                                </span>
                                            </div>
                                        </div>
                                        <div className="overflow-hidden h-2 mb-4 text-xs flex rounded bg-blue-200">
                                            <div
                                                style={{ width: `${uploadState.progress}%` }}
                                                className="shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center bg-blue-500 transition-all duration-300"
                                            />
                                        </div>
                                    </div>
                                </div>
                            )}
                            {uploadState.error && (
                                <p className="mt-2 text-sm text-red-600">{uploadState.error}</p>
                            )}
                        </div>

                        <div>
                            <label htmlFor="sortNo" className="block text-sm font-medium text-gray-700">
                                表示順
                            </label>
                            <input
                                type="number"
                                id="sortNo"
                                className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
                                value={lectureData.sortNo}
                                onChange={(e) => setLectureData({ ...lectureData, sortNo: parseInt(e.target.value) || 0 })}
                            />
                        </div>

                        <div className="flex justify-end space-x-4">
                            <button
                                type="button"
                                onClick={() => navigate({
                                    to: '/admin/lectures',
                                    search: { courseId }
                                })}
                                className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50"
                            >
                                キャンセル
                            </button>
                            <button
                                type="submit"
                                disabled={loading || !uploadState.file}
                                className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-500 hover:bg-blue-600 disabled:opacity-50"
                            >
                                {loading ? '保存中...' : '保存'}
                            </button>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    )
}
