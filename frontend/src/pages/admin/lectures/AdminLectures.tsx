import { useNavigate, useSearch } from '@tanstack/react-router'
import { useEffect, useMemo, useState } from 'react'
import { toast } from 'react-toastify'
import { fetchCourse } from '../../../api/adminCourseApi'
import { deleteLecture, fetchLectures } from '../../../api/adminLectureApi'
import { retryProcessingByLectureKey } from '../../../api/videoProcessingApi'
import { Course } from '../../../types/courses'
import { Lecture, LectureKind } from '../../../types/lectures'
import { ProcessingStatus } from '../../../types/videoProcessing'

function getLectureIcon(kind?: LectureKind) {
    switch (kind) {
        case LectureKind.Video:
            return 'play_circle'
        case LectureKind.Document:
            return 'description'
        case LectureKind.Quiz:
            return 'quiz'
        default:
            return 'article'
    }
}

function getLectureIconStyle(kind?: LectureKind) {
    if (kind === LectureKind.Video) {
        return {
            bg: 'bg-primary-fixed',
            text: 'text-primary',
            fill: "font-variation-settings: 'FILL' 1;",
        }
    }
    return {
        bg: 'bg-surface-container-highest',
        text: 'text-outline',
        fill: '',
    }
}

function getTypeIcons(kind?: LectureKind) {
    switch (kind) {
        case LectureKind.Video:
            return [{ icon: 'movie', color: 'text-secondary' }]
        case LectureKind.Document:
            return [{ icon: 'description', color: 'text-outline-variant' }]
        case LectureKind.Quiz:
            return [{ icon: 'quiz', color: 'text-tertiary' }]
        default:
            return [{ icon: 'article', color: 'text-outline-variant' }]
    }
}

function getLectureLabel(kind?: LectureKind) {
    switch (kind) {
        case LectureKind.Video:
            return '動画'
        case LectureKind.Document:
            return '資料'
        case LectureKind.Quiz:
            return 'クイズ'
        default:
            return '—'
    }
}

function getProcessingStatusBadge(kind?: LectureKind, status?: ProcessingStatus) {
    if (kind !== LectureKind.Video) return null
    if (!status) return { label: '未処理', className: 'bg-surface-container-high text-on-surface-variant' }
    switch (status) {
        case ProcessingStatus.COMPLETED:
            return { label: '準備完了', className: 'bg-tertiary-container/40 text-tertiary' }
        case ProcessingStatus.PROCESSING:
            return { label: '変換中', className: 'bg-primary-container/30 text-primary', spinning: true }
        case ProcessingStatus.PENDING:
            return { label: '処理待ち', className: 'bg-secondary-container/30 text-secondary' }
        case ProcessingStatus.FAILED:
            return { label: 'エラー', className: 'bg-error-container/30 text-error', retry: true }
    }
}

export default function AdminLectures() {
    const { courseKey } = useSearch({ from: '/admin/lectures' })
    const navigate = useNavigate()
    const [lectures, setLectures] = useState<Lecture[]>([])
    const [course, setCourse] = useState<Course | null>(null)
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)
    const [filter, setFilter] = useState('')

    useEffect(() => {
        const loadData = async () => {
            try {
                const [courseData, lecturesData] = await Promise.all([
                    fetchCourse(courseKey),
                    fetchLectures(courseKey),
                ])
                setCourse(courseData)
                setLectures(lecturesData)
            } catch {
                setError('講義一覧の取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }
        loadData()
    }, [courseKey])

    const filteredLectures = useMemo(() => {
        if (!filter.trim()) return lectures
        const q = filter.toLowerCase()
        return lectures.filter(l => l.title.toLowerCase().includes(q))
    }, [lectures, filter])

    const handleDelete = async (lecture: Lecture) => {
        if (!confirm(`「${lecture.title}」を削除しますか？`)) return
        try {
            await deleteLecture(lecture.lectureKey)
            setLectures(prev => prev.filter(l => l.lectureKey !== lecture.lectureKey))
            toast.success('講義を削除しました')
        } catch {
            toast.error('講義の削除に失敗しました')
        }
    }

    const handleRetryProcessing = async (lecture: Lecture) => {
        try {
            await retryProcessingByLectureKey(lecture.lectureKey)
            setLectures(prev => prev.map(l =>
                l.lectureKey === lecture.lectureKey
                    ? { ...l, videoProcessingStatus: ProcessingStatus.PENDING }
                    : l
            ))
            toast.success('動画処理を再開しました')
        } catch {
            toast.error('動画処理の再開に失敗しました')
        }
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <span className="material-symbols-outlined text-4xl text-outline animate-spin">progress_activity</span>
            </div>
        )
    }

    if (error) {
        return (
            <div className="flex flex-col items-center justify-center h-64 gap-4">
                <span className="material-symbols-outlined text-5xl text-error">error</span>
                <p className="text-on-surface-variant font-body">{error}</p>
            </div>
        )
    }

    return (
        <>
            {/* Breadcrumbs & Header */}
            <div className="mb-10">
                <nav className="flex items-center gap-2 text-xs font-label text-outline mb-4">
                    <span
                        className="hover:text-primary cursor-pointer transition-colors"
                        onClick={() => navigate({ to: '/admin/courses' })}
                    >
                        コース管理
                    </span>
                    <span className="material-symbols-outlined text-[14px]">chevron_right</span>
                    <span
                        className="hover:text-primary cursor-pointer transition-colors"
                        onClick={() => navigate({ to: '/admin/course/edit', search: { courseKey } })}
                    >
                        {course?.title ?? 'コース'}
                    </span>
                    <span className="material-symbols-outlined text-[14px]">chevron_right</span>
                    <span className="text-on-surface font-semibold">講義一覧</span>
                </nav>
                <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
                    <div>
                        <button
                            className="group flex items-center gap-2 text-primary font-medium text-sm mb-2 hover:translate-x-[-4px] transition-transform"
                            onClick={() => navigate({ to: '/admin/course/edit', search: { courseKey } })}
                        >
                            <span className="material-symbols-outlined text-sm">arrow_back</span>
                            コース詳細に戻る
                        </button>
                        <h1 className="text-4xl font-headline font-extrabold tracking-tight text-primary leading-tight">
                            {course?.title}
                        </h1>
                        <p className="text-on-surface-variant font-body mt-1">
                            講義の管理・カリキュラム構成
                        </p>
                    </div>
                    <div className="flex items-center gap-3">
                        <div className="relative">
                            <span className="absolute left-3 top-1/2 -translate-y-1/2 material-symbols-outlined text-outline text-sm">search</span>
                            <input
                                className="pl-10 pr-4 py-2.5 bg-surface-container-low border-none rounded-lg text-sm w-64 focus:ring-2 focus:ring-secondary/20 transition-all font-label"
                                placeholder="講義を検索..."
                                type="text"
                                value={filter}
                                onChange={(e) => setFilter(e.target.value)}
                            />
                        </div>
                        <button
                            className="bg-gradient-to-br from-primary to-primary-container text-on-primary px-5 py-2.5 rounded-lg font-label font-semibold flex items-center gap-2 ambient-shadow active:scale-95 transition-all"
                            onClick={() => navigate({ to: '/admin/lecture/add', search: { courseKey } })}
                        >
                            <span className="material-symbols-outlined text-[20px]">add</span>
                            講義を追加
                        </button>
                    </div>
                </div>
            </div>

            {/* Table Container */}
            <div className="bg-surface-container-low rounded-3xl p-1 overflow-hidden">
                <div className="bg-surface-container-lowest rounded-[1.4rem] overflow-hidden ambient-shadow">
                    {/* Table Header */}
                    <div className="px-8 py-6 flex items-center justify-between border-b border-slate-100">
                        <div className="flex items-center gap-4">
                            <h3 className="font-headline font-bold text-lg text-primary">カリキュラム</h3>
                            <span className="px-2.5 py-0.5 bg-secondary-fixed text-on-secondary-fixed rounded-full text-[10px] font-bold tracking-wider uppercase">
                                {filteredLectures.length} 講義
                            </span>
                        </div>
                    </div>

                    {/* Table */}
                    {filteredLectures.length === 0 ? (
                        <div className="p-16 flex flex-col items-center justify-center text-center">
                            <span className="material-symbols-outlined text-5xl text-outline mb-4">school</span>
                            <p className="text-on-surface-variant font-body text-lg font-semibold mb-1">講義がありません</p>
                            <p className="text-outline text-sm">「講義を追加」ボタンから新しい講義を作成してください</p>
                        </div>
                    ) : (
                        <div className="overflow-x-auto">
                            <table className="w-full border-collapse">
                                <thead>
                                    <tr className="text-left font-label text-[11px] text-outline uppercase tracking-widest bg-slate-50/50">
                                        <th className="px-6 py-4 font-semibold w-16">#</th>
                                        <th className="px-6 py-4 font-semibold">講義タイトル</th>
                                        <th className="px-6 py-4 font-semibold text-center">タイプ</th>
                                        <th className="px-6 py-4 font-semibold text-center">動画状態</th>
                                        <th className="px-6 py-4 font-semibold">ファイル</th>
                                        <th className="px-6 py-4 font-semibold">更新日</th>
                                        <th className="px-8 py-4 font-semibold text-right">アクション</th>
                                    </tr>
                                </thead>
                                <tbody className="font-body text-sm divide-y divide-slate-50">
                                    {filteredLectures.map((lecture, index) => {
                                        const iconStyle = getLectureIconStyle(lecture.kind)
                                        const typeIcons = getTypeIcons(lecture.kind)
                                        return (
                                            <tr key={lecture.lectureKey} className="hover:bg-slate-50/80 transition-colors group">
                                                <td className="px-6 py-5 text-outline-variant font-headline font-bold">
                                                    {String(index + 1).padStart(2, '0')}
                                                </td>
                                                <td className="px-6 py-5">
                                                    <div className="flex items-center gap-3">
                                                        <div className={`w-8 h-8 rounded ${iconStyle.bg} flex items-center justify-center ${iconStyle.text}`}>
                                                            <span
                                                                className="material-symbols-outlined text-sm"
                                                                style={iconStyle.fill ? { fontVariationSettings: "'FILL' 1" } : undefined}
                                                            >
                                                                {getLectureIcon(lecture.kind)}
                                                            </span>
                                                        </div>
                                                        <span
                                                            className="font-semibold text-on-surface group-hover:text-primary transition-colors cursor-pointer"
                                                            onClick={() => navigate({ to: '/admin/lecture/edit', search: { lectureKey: lecture.lectureKey } })}
                                                        >
                                                            {lecture.title}
                                                        </span>
                                                    </div>
                                                </td>
                                                <td className="px-6 py-5">
                                                    <div className="flex justify-center gap-1.5">
                                                        {typeIcons.map((t, i) => (
                                                            <span
                                                                key={i}
                                                                className={`material-symbols-outlined ${t.color} text-lg`}
                                                                title={getLectureLabel(lecture.kind)}
                                                            >
                                                                {t.icon}
                                                            </span>
                                                        ))}
                                                    </div>
                                                </td>
                                                <td className="px-6 py-5">
                                                    {(() => {
                                                        const badge = getProcessingStatusBadge(lecture.kind, lecture.videoProcessingStatus)
                                                        if (!badge) return <span className="text-on-surface-variant/40">—</span>
                                                        return (
                                                            <div className="flex items-center justify-center gap-1.5">
                                                                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${badge.className}`}>
                                                                    {badge.spinning && (
                                                                        <span className="material-symbols-outlined text-[10px] animate-spin mr-0.5">progress_activity</span>
                                                                    )}
                                                                    {badge.label}
                                                                </span>
                                                                {badge.retry && (
                                                                    <button
                                                                        className="p-1 rounded hover:bg-error-container/20 text-error transition-all"
                                                                        title="処理を再開"
                                                                        onClick={() => handleRetryProcessing(lecture)}
                                                                    >
                                                                        <span className="material-symbols-outlined text-sm">restart_alt</span>
                                                                    </button>
                                                                )}
                                                            </div>
                                                        )
                                                    })()}
                                                </td>
                                                <td className="px-6 py-5 text-on-surface-variant text-xs max-w-[200px] truncate">
                                                    {lecture.fileName ?? '—'}
                                                </td>
                                                <td className="px-6 py-5 text-on-surface-variant text-xs">
                                                    {lecture.updatedDate
                                                        ? new Date(lecture.updatedDate).toLocaleDateString('ja-JP')
                                                        : new Date(lecture.createdDate).toLocaleDateString('ja-JP')}
                                                </td>
                                                <td className="px-8 py-5">
                                                    <div className="flex items-center justify-end gap-2">
                                                        <button
                                                            className="p-2 rounded-lg hover:bg-surface-container-high text-outline transition-all"
                                                            title="プレビュー"
                                                            onClick={() => navigate({ to: '/admin/lecture/preview', search: { lectureKey: lecture.lectureKey } })}
                                                        >
                                                            <span className="material-symbols-outlined text-sm">visibility</span>
                                                        </button>
                                                        <button
                                                            className="p-2 rounded-lg hover:bg-surface-container-high text-primary transition-all"
                                                            title="編集"
                                                            onClick={() => navigate({ to: '/admin/lecture/edit', search: { lectureKey: lecture.lectureKey } })}
                                                        >
                                                            <span className="material-symbols-outlined text-sm">edit</span>
                                                        </button>
                                                        <button
                                                            className="p-2 rounded-lg hover:bg-error-container/20 text-error transition-all"
                                                            title="削除"
                                                            onClick={() => handleDelete(lecture)}
                                                        >
                                                            <span className="material-symbols-outlined text-sm">delete</span>
                                                        </button>
                                                    </div>
                                                </td>
                                            </tr>
                                        )
                                    })}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>
            </div>

            {/* Course Info Bento Card */}
            <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="md:col-span-3 bg-surface-container-low rounded-3xl p-8 flex flex-col justify-between relative overflow-hidden group min-h-[200px]">
                    <div className="absolute right-0 top-0 w-1/3 h-full opacity-10 pointer-events-none group-hover:opacity-20 transition-opacity flex items-center justify-center">
                        <span
                            className="material-symbols-outlined text-[200px] text-primary"
                            style={{ fontVariationSettings: "'wght' 100" }}
                        >
                            stars
                        </span>
                    </div>
                    <div>
                        <h4 className="font-headline font-bold text-xl text-primary mb-2">コース概要</h4>
                        <p className="text-on-surface-variant text-sm max-w-2xl">
                            {course?.description ?? '講義の追加・編集・並べ替えを行い、カリキュラムを構成してください。'}
                        </p>
                    </div>
                    <div className="flex gap-4 mt-6 max-w-md">
                        <div className="bg-surface-container-lowest p-4 rounded-2xl flex-1 border border-outline-variant/10">
                            <p className="text-xs text-outline font-label uppercase tracking-wider mb-1">講義数</p>
                            <p className="text-2xl font-headline font-bold text-primary">{lectures.length}</p>
                        </div>
                        <div className="bg-surface-container-lowest p-4 rounded-2xl flex-1 border border-outline-variant/10">
                            <p className="text-xs text-outline font-label uppercase tracking-wider mb-1">受講者数</p>
                            <p className="text-2xl font-headline font-bold text-secondary">{course?.userCount ?? 0}</p>
                        </div>
                    </div>
                </div>
            </div>
        </>
    )
}
