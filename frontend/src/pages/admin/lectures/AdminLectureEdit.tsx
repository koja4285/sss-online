import { useNavigate, useSearch } from '@tanstack/react-router'
import axios from 'axios'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'react-toastify'
import { fetchLecture, updateLecture, deleteLecture } from '../../../api/adminLectureApi'
import { fetchCourse } from '../../../api/adminCourseApi'
import { uploadDocument, uploadLocalVideo } from '../../../api/adminUploadApi'
import MultipartUploadProgress from '../../../components/MultipartUploadProgress'
import { UploadProgress, uploadVideoMultipart } from '../../../services/multipartUpload'
import { Lecture, LectureKind, LectureUpdate, StorageType } from '../../../types/lectures'
import { Course } from '../../../types/courses'

interface UploadState {
    file: File | null
    progress: number
    isUploading: boolean
    isUploaded: boolean
    error: string | null
    storedUrl?: string // lecture.url に保存する値 (S3: オブジェクトキー / LOCAL: 保存ファイル名)
    displayFilename?: string
}

const kindOptions = [
    { value: LectureKind.Video, label: '動画', icon: 'movie' },
    { value: LectureKind.Document, label: '資料', icon: 'picture_as_pdf' },
]

const storageOptions = [
    { value: StorageType.S3, label: 'S3 (AWS)', icon: 'cloud' },
    { value: StorageType.LOCAL, label: 'ローカル', icon: 'dns' },
]

export default function AdminLectureEdit() {
    const { lectureKey } = useSearch({ from: '/admin/lecture/edit' })
    const navigate = useNavigate()

    const [lecture, setLecture] = useState<Lecture | null>(null)
    const [course, setCourse] = useState<Course | null>(null)
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)

    const [title, setTitle] = useState('')
    const [kind, setKind] = useState<LectureKind>(LectureKind.Video)
    const [storageType, setStorageType] = useState<StorageType>(StorageType.S3)
    const [sortNo, setSortNo] = useState(0)
    const [description, setDescription] = useState('')

    const fileInputRef = useRef<HTMLInputElement>(null)
    const [multipartProgress, setMultipartProgress] = useState<UploadProgress | null>(null)
    const [uploadState, setUploadState] = useState<UploadState>({
        file: null,
        progress: 0,
        isUploading: false,
        isUploaded: false,
        error: null,
    })

    useEffect(() => {
        if (!lectureKey) return
        const load = async () => {
            try {
                const data = await fetchLecture(lectureKey)
                setLecture(data)
                setTitle(data.title)
                setKind(data.kind ?? LectureKind.Video)
                setStorageType(data.storageType)
                setSortNo(data.sortNo)

                // Fetch course info
                if (data.courseKey) {
                    const courseData = await fetchCourse(data.courseKey)
                    setCourse(courseData)
                }
            } catch {
                toast.error('講義情報の取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [lectureKey])

    const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0]
        if (!file) return

        const isVideo = file.type.startsWith('video/')
        const isPdf = file.type === 'application/pdf'
        const isValidType = kind === LectureKind.Video ? isVideo : isPdf

        if (!isValidType) {
            const expectedType = kind === LectureKind.Video ? '動画' : 'PDF'
            toast.error(`${expectedType}ファイルを選択してください`)
            if (fileInputRef.current) fileInputRef.current.value = ''
            return
        }

        if (kind === LectureKind.Video) {
            await handleVideoUpload(file)
        } else {
            await handleDocumentUpload(file)
        }
    }

    const handleVideoUpload = async (file: File) => {
        if (!lecture) return
        setUploadState({ file, progress: 0, isUploading: true, isUploaded: false, error: null })
        setMultipartProgress(null)

        if (storageType === StorageType.LOCAL) {
            try {
                const result = await uploadLocalVideo(
                    file,
                    (progress) => setUploadState(prev => ({ ...prev, progress })),
                )
                setUploadState(prev => ({
                    ...prev,
                    isUploading: false,
                    isUploaded: true,
                    error: null,
                    storedUrl: result.url,
                    displayFilename: result.filename,
                }))
                toast.success('動画のアップロードが完了しました')
            } catch (err) {
                const detail = axios.isAxiosError(err) ? err.response?.data?.detail : undefined
                const message = detail || 'アップロードに失敗しました'
                setUploadState(prev => ({ ...prev, isUploading: false, error: message }))
                toast.error(message)
                if (fileInputRef.current) fileInputRef.current.value = ''
            }
            return
        }

        try {
            const result = await uploadVideoMultipart(
                file,
                lecture.courseKey,
                (progress) => {
                    setMultipartProgress(progress)
                    setUploadState(prev => ({ ...prev, progress: progress.percentage }))
                }
            )

            if (result.success) {
                if (result.alreadyExists) {
                    toast.info('同名のファイルが既に存在するため、既存のファイルを使用します')
                } else {
                    toast.success('動画のアップロードが完了しました')
                }
                setUploadState(prev => ({
                    ...prev,
                    isUploading: false,
                    isUploaded: true,
                    error: null,
                    storedUrl: result.s3Key,
                    displayFilename: result.displayFilename,
                }))
            }
        } catch (error) {
            const errorMessage = error instanceof Error ? error.message : 'アップロードに失敗しました'
            toast.error(errorMessage)
            setUploadState(prev => ({ ...prev, isUploading: false, error: errorMessage }))
            if (fileInputRef.current) fileInputRef.current.value = ''
        }
    }

    const handleDocumentUpload = async (file: File) => {
        if (!lecture) return
        setUploadState({ file, progress: 0, isUploading: true, isUploaded: false, error: null })
        setMultipartProgress(null)

        try {
            const result = await uploadDocument(
                file,
                lecture.courseKey,
                (progress) => setUploadState(prev => ({ ...prev, progress })),
            )
            setUploadState(prev => ({
                ...prev,
                isUploading: false,
                isUploaded: true,
                error: null,
                storedUrl: result.s3Key,
                displayFilename: result.displayFilename,
            }))
            toast.success('ドキュメントのアップロードが完了しました')
        } catch {
            setUploadState(prev => ({ ...prev, isUploading: false, error: 'アップロードに失敗しました' }))
            toast.error('アップロードに失敗しました')
            if (fileInputRef.current) fileInputRef.current.value = ''
        }
    }

    const handleSave = async () => {
        if (!lecture) return
        if (!title.trim()) {
            toast.error('講義タイトルを入力してください')
            return
        }
        // 保存先を変えると既存の url は使えないため、新しいファイルが必要
        if (storageType !== lecture.storageType && !uploadState.isUploaded) {
            toast.error('保存先を変更する場合は、ファイルを再アップロードしてください')
            return
        }

        setSaving(true)
        try {
            const payload: LectureUpdate = {
                title: title.trim(),
                kind,
                sortNo,
            }

            // Include new file info if a new file was uploaded
            if (uploadState.isUploaded && uploadState.storedUrl) {
                payload.url = uploadState.storedUrl
                payload.storageType = kind === LectureKind.Video ? storageType : StorageType.S3
                payload.fileName = uploadState.displayFilename || uploadState.file?.name
            }

            await updateLecture(lecture.lectureKey, payload)
            toast.success('講義を更新しました')
            navigate({
                to: '/admin/lectures',
                search: { courseKey: lecture.courseKey },
            })
        } catch {
            toast.error('講義の更新に失敗しました')
        } finally {
            setSaving(false)
        }
    }

    const handleDelete = async () => {
        if (!lecture) return
        if (!confirm('本当にこの講義を削除しますか？')) return

        try {
            await deleteLecture(lecture.lectureKey)
            toast.success('講義を削除しました')
            navigate({
                to: '/admin/lectures',
                search: { courseKey: lecture.courseKey },
            })
        } catch {
            toast.error('講義の削除に失敗しました')
        }
    }

    const handleCancel = () => {
        if (lecture) {
            navigate({
                to: '/admin/lectures',
                search: { courseKey: lecture.courseKey },
            })
        } else {
            navigate({ to: '/admin/courses' })
        }
    }

    const getFileInputAccept = () => {
        return kind === LectureKind.Video ? 'video/*' : '.pdf,application/pdf'
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <span className="material-symbols-outlined text-4xl text-outline animate-spin">progress_activity</span>
            </div>
        )
    }

    if (!lecture) {
        return (
            <div className="flex flex-col items-center justify-center h-64 gap-4">
                <span className="material-symbols-outlined text-5xl text-error">error</span>
                <p className="text-on-surface-variant font-body">講義が見つかりませんでした</p>
                <button
                    onClick={() => navigate({ to: '/admin/courses' })}
                    className="px-6 py-2.5 rounded-lg font-label font-semibold text-primary hover:bg-surface-container-highest transition-all"
                >
                    コース一覧に戻る
                </button>
            </div>
        )
    }

    return (
        <div className="max-w-6xl mx-auto">
            {/* Header Section */}
            <div className="mb-12 flex flex-col md:flex-row md:items-end justify-between gap-6">
                <div className="max-w-2xl">
                    {/* Breadcrumb */}
                    <nav className="flex items-center gap-2 text-xs font-label text-outline mb-4">
                        <span
                            className="hover:text-primary cursor-pointer transition-colors"
                            onClick={() => navigate({ to: '/admin/courses' })}
                        >
                            {course?.title ?? 'コース'}
                        </span>
                        <span className="material-symbols-outlined text-[10px]">chevron_right</span>
                        <span
                            className="hover:text-primary cursor-pointer transition-colors"
                            onClick={() => navigate({ to: '/admin/lectures', search: { courseKey: lecture.courseKey } })}
                        >
                            講義一覧
                        </span>
                        <span className="material-symbols-outlined text-[10px]">chevron_right</span>
                        <span className="text-primary-container font-semibold">講義エディター</span>
                    </nav>
                    <h2 className="text-4xl font-headline font-extrabold text-primary-container tracking-tight leading-tight">
                        編集中：{lecture.title}
                    </h2>
                    <p className="text-on-surface-variant font-body mt-3 leading-relaxed">
                        学生の学習体験をキュレートします。明確な目的と高品質な視覚教材を用意しましょう。
                    </p>
                </div>
                <div className="flex gap-3">
                    <button
                        onClick={handleCancel}
                        disabled={uploadState.isUploading}
                        className="px-6 py-2.5 rounded-lg font-label font-semibold text-primary hover:bg-surface-container-highest transition-all disabled:opacity-50"
                    >
                        キャンセル
                    </button>
                    <button
                        onClick={handleSave}
                        disabled={saving || uploadState.isUploading}
                        className="px-8 py-2.5 rounded-lg font-label font-semibold bg-gradient-to-br from-primary to-primary-container text-white ambient-shadow hover:scale-[1.02] active:scale-95 transition-all disabled:opacity-50 disabled:hover:scale-100"
                    >
                        {saving ? '保存中...' : '変更を保存'}
                    </button>
                </div>
            </div>

            {/* Editor Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                {/* Main Editor Left Column */}
                <div className="lg:col-span-7 space-y-8">
                    <section className="bg-surface-container-lowest p-8 rounded-xl ambient-shadow space-y-8">
                        {/* Title */}
                        <div className="space-y-2">
                            <label className="block text-xs font-label font-bold text-outline uppercase tracking-wider">
                                講義タイトル
                            </label>
                            <input
                                type="text"
                                value={title}
                                onChange={(e) => setTitle(e.target.value)}
                                className="w-full bg-surface-container-highest border-none rounded-lg p-4 text-on-surface font-headline font-semibold text-xl focus:ring-2 focus:ring-secondary/20 transition-all"
                                placeholder="講義タイトルを入力..."
                            />
                        </div>

                        {/* Kind Selection */}
                        <div className="space-y-2">
                            <label className="block text-xs font-label font-bold text-outline uppercase tracking-wider">
                                講義タイプ
                            </label>
                            <div className="flex gap-3">
                                {kindOptions.map((option) => (
                                    <button
                                        key={option.value}
                                        type="button"
                                        onClick={() => {
                                            setKind(option.value)
                                            // ローカル保存は動画のみ対応
                                            if (option.value !== LectureKind.Video) setStorageType(StorageType.S3)
                                            // Reset file input when type changes
                                            if (fileInputRef.current) fileInputRef.current.value = ''
                                            setUploadState({
                                                file: null, progress: 0, isUploading: false,
                                                isUploaded: false, error: null,
                                            })
                                        }}
                                        className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-semibold transition-all ${kind === option.value
                                            ? 'bg-primary text-white shadow-lg shadow-primary/20'
                                            : 'bg-surface-container-high text-on-surface-variant hover:bg-surface-container-highest'
                                            }`}
                                    >
                                        <span className="material-symbols-outlined text-sm">{option.icon}</span>
                                        {option.label}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Storage Selection (動画のみ) */}
                        {kind === LectureKind.Video && (
                            <div className="space-y-2">
                                <label className="block text-xs font-label font-bold text-outline uppercase tracking-wider">
                                    保存先
                                </label>
                                <div className="flex gap-3">
                                    {storageOptions.map((option) => (
                                        <button
                                            key={option.value}
                                            type="button"
                                            disabled={uploadState.isUploading}
                                            onClick={() => {
                                                setStorageType(option.value)
                                                // 保存先が変わるとアップロード済みファイルは無効
                                                if (fileInputRef.current) fileInputRef.current.value = ''
                                                setUploadState({
                                                    file: null, progress: 0, isUploading: false,
                                                    isUploaded: false, error: null,
                                                })
                                            }}
                                            className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-semibold transition-all disabled:opacity-50 ${storageType === option.value
                                                ? 'bg-primary text-white shadow-lg shadow-primary/20'
                                                : 'bg-surface-container-high text-on-surface-variant hover:bg-surface-container-highest'
                                                }`}
                                        >
                                            <span className="material-symbols-outlined text-sm">{option.icon}</span>
                                            {option.label}
                                        </button>
                                    ))}
                                </div>
                                {storageType !== lecture.storageType && (
                                    <p className="text-xs text-on-surface-variant">
                                        保存先を変更するには、新しい保存先へファイルをアップロードしてください。
                                    </p>
                                )}
                            </div>
                        )}

                        {/* Sort Order */}
                        <div className="space-y-2">
                            <label className="block text-xs font-label font-bold text-outline uppercase tracking-wider">
                                表示順
                            </label>
                            <input
                                type="number"
                                value={sortNo}
                                onChange={(e) => setSortNo(parseInt(e.target.value) || 0)}
                                className="w-full bg-surface-container-highest border-none rounded-lg p-4 text-on-surface font-body focus:ring-2 focus:ring-secondary/20 transition-all"
                            />
                        </div>

                        {/* Description (read only context from lecture) */}
                        <div className="space-y-2">
                            <label className="block text-xs font-label font-bold text-outline uppercase tracking-wider">
                                講義内容
                            </label>
                            <textarea
                                value={description}
                                onChange={(e) => setDescription(e.target.value)}
                                rows={5}
                                className="w-full bg-surface-container-low border border-outline-variant/30 rounded-lg p-4 text-on-surface font-body leading-relaxed focus:ring-2 focus:ring-secondary/20 transition-all"
                                placeholder="講義の概要を入力してください..."
                            />
                        </div>

                        {/* Current File Info */}
                        {lecture.fileName && !uploadState.isUploaded && (
                            <div className="flex items-center gap-3 p-4 bg-primary-fixed-dim/20 rounded-lg border border-primary-fixed-dim/30">
                                <span className="material-symbols-outlined text-primary">
                                    {lecture.kind === LectureKind.Video ? 'movie' : 'picture_as_pdf'}
                                </span>
                                <span className="text-sm font-medium text-primary flex-1">
                                    {lecture.fileName}
                                </span>
                                <span className="text-[10px] font-bold text-outline bg-surface-container-high px-2 py-0.5 rounded-full">
                                    現在のファイル
                                </span>
                            </div>
                        )}

                        {/* New Uploaded File Info */}
                        {uploadState.isUploaded && uploadState.displayFilename && (
                            <div className="flex items-center gap-3 p-4 bg-green-50 rounded-lg border border-green-200">
                                <span className="material-symbols-outlined text-green-600">check_circle</span>
                                <span className="text-sm font-medium text-green-700 flex-1">
                                    {uploadState.displayFilename}
                                </span>
                                <span className="text-[10px] font-bold text-green-600 bg-green-100 px-2 py-0.5 rounded-full">
                                    新しいファイル
                                </span>
                            </div>
                        )}
                    </section>
                </div>

                {/* Media & Actions Right Column */}
                <div className="lg:col-span-5 space-y-8">
                    {/* Upload Card */}
                    <section className="bg-surface-container-lowest p-8 rounded-xl ambient-shadow overflow-hidden">
                        <div className="mb-4 flex items-center justify-between">
                            <label className="text-xs font-label font-bold text-outline uppercase tracking-wider">
                                メディア資料
                            </label>
                            {uploadState.isUploading && (
                                <span className="text-[10px] bg-secondary-fixed text-on-secondary-fixed px-2 py-0.5 rounded-full font-bold">
                                    処理中
                                </span>
                            )}
                            {uploadState.isUploaded && (
                                <span className="text-[10px] bg-green-100 text-green-700 px-2 py-0.5 rounded-full font-bold">
                                    完了
                                </span>
                            )}
                        </div>

                        {/* Upload Progress (Video / S3 multipart) */}
                        {kind === LectureKind.Video && storageType === StorageType.S3 && uploadState.file && (
                            <div className="mb-6">
                                <MultipartUploadProgress
                                    progress={multipartProgress}
                                    isUploading={uploadState.isUploading}
                                    error={uploadState.error}
                                    fileName={uploadState.file.name}
                                />
                            </div>
                        )}

                        {/* Upload Progress Bar (PDF / ローカル動画) */}
                        {(kind !== LectureKind.Video || storageType === StorageType.LOCAL) && uploadState.file && uploadState.isUploading && (
                            <div className="mb-6">
                                <div className="flex justify-between text-[10px] font-bold text-outline uppercase mb-2">
                                    <span>アップロード進捗</span>
                                    <span>{uploadState.progress}%</span>
                                </div>
                                <div className="w-full h-2 bg-surface-container-high rounded-full overflow-hidden">
                                    <div
                                        className="h-full bg-primary transition-all duration-300"
                                        style={{ width: `${uploadState.progress}%` }}
                                    />
                                </div>
                            </div>
                        )}

                        {/* Drop Zone */}
                        <div
                            className="border-2 border-dashed border-secondary-fixed-dim rounded-xl p-8 flex flex-col items-center justify-center text-center bg-surface-container-low transition-colors hover:bg-surface-container-high"
                            onDragOver={(e) => e.preventDefault()}
                            onDrop={(e) => {
                                e.preventDefault()
                                const file = e.dataTransfer.files[0]
                                if (file && fileInputRef.current) {
                                    const dt = new DataTransfer()
                                    dt.items.add(file)
                                    fileInputRef.current.files = dt.files
                                    fileInputRef.current.dispatchEvent(new Event('change', { bubbles: true }))
                                }
                            }}
                        >
                            <div className="flex gap-4 mb-4">
                                <div className="w-12 h-12 rounded-full bg-secondary-fixed flex items-center justify-center text-secondary">
                                    <span className="material-symbols-outlined">movie</span>
                                </div>
                                <div className="w-12 h-12 rounded-full bg-primary-fixed flex items-center justify-center text-primary">
                                    <span className="material-symbols-outlined">picture_as_pdf</span>
                                </div>
                            </div>
                            <h4 className="font-headline font-bold text-on-surface">
                                {uploadState.isUploaded ? '別のファイルに変更' : '新しい資料を追加'}
                            </h4>
                            <p className="text-xs text-on-surface-variant mt-1 mb-4">
                                {kind === LectureKind.Video
                                    ? 'MP4, MOV ファイルをドラッグ＆ドロップ'
                                    : 'PDFファイルをドラッグ＆ドロップ'}
                            </p>
                            <input
                                ref={fileInputRef}
                                type="file"
                                accept={getFileInputAccept()}
                                onChange={handleFileChange}
                                disabled={uploadState.isUploading}
                                className="hidden"
                            />
                            <button
                                type="button"
                                onClick={() => fileInputRef.current?.click()}
                                disabled={uploadState.isUploading}
                                className="px-5 py-2 bg-white border border-outline-variant text-primary text-xs font-bold rounded-lg hover:bg-surface-container-lowest transition-colors disabled:opacity-50"
                            >
                                ファイルを参照
                            </button>
                        </div>
                    </section>

                    {/* Lecture Info */}
                    <div className="grid grid-cols-2 gap-4">
                        <div className="bg-surface-container-lowest p-6 rounded-xl ambient-shadow">
                            <div className="flex items-center gap-2 mb-3">
                                <span className="material-symbols-outlined text-secondary">event</span>
                                <span className="text-xs font-label font-bold text-outline uppercase tracking-wider">
                                    作成日
                                </span>
                            </div>
                            <p className="text-xs font-semibold text-on-surface">
                                {new Date(lecture.createdDate).toLocaleDateString('ja-JP')}
                            </p>
                        </div>
                        <div className="bg-surface-container-lowest p-6 rounded-xl ambient-shadow">
                            <div className="flex items-center gap-2 mb-3">
                                <span className="material-symbols-outlined text-secondary">update</span>
                                <span className="text-xs font-label font-bold text-outline uppercase tracking-wider">
                                    更新日
                                </span>
                            </div>
                            <p className="text-xs font-semibold text-on-surface">
                                {lecture.updatedDate
                                    ? new Date(lecture.updatedDate).toLocaleDateString('ja-JP')
                                    : '—'}
                            </p>
                        </div>
                    </div>

                    {/* Delete Zone */}
                    <div className="bg-error-container/10 p-6 rounded-xl border border-error/20">
                        <div className="flex items-start gap-4">
                            <div className="bg-error-container p-2 rounded-lg">
                                <span className="material-symbols-outlined text-on-error-container">
                                    warning
                                </span>
                            </div>
                            <div className="flex-1">
                                <h4 className="font-headline font-bold text-error text-sm">
                                    危険な操作
                                </h4>
                                <p className="text-xs text-on-surface-variant leading-relaxed mt-1 mb-3">
                                    この講義を削除すると、関連するすべてのデータが完全に失われます。
                                </p>
                                <button
                                    onClick={handleDelete}
                                    className="px-4 py-2 bg-error text-on-error text-xs font-bold rounded-lg hover:opacity-90 transition-opacity"
                                >
                                    講義を削除
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}
