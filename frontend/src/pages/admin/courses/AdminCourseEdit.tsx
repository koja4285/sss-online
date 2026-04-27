import { useNavigate, useSearch } from '@tanstack/react-router'
import { useEffect, useMemo, useState } from 'react'
import { toast } from 'react-toastify'
import { fetchCourse, updateCourse } from '../../../api/adminCourseApi'
import { deleteLecture as deleteLectureApi, fetchLectures } from '../../../api/adminLectureApi'
import { fetchUsers } from '../../../api/adminUserApi'
import { CourseUpdate } from '../../../types/courses'
import { Lecture, LectureKind } from '../../../types/lectures'
import { User } from '../../../types/user'
import { getGradeLabel } from '../../../utils/gradeLabel'

interface UsersByGrade {
    [key: number]: User[];
}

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

function getLectureLabel(kind?: LectureKind) {
    switch (kind) {
        case LectureKind.Video:
            return '動画'
        case LectureKind.Document:
            return 'PDF'
        case LectureKind.Quiz:
            return 'クイズ'
        default:
            return '—'
    }
}

function getInitials(name: string) {
    const parts = name.split(/\s+/)
    if (parts.length >= 2) {
        return (parts[0][0] + parts[1][0]).toUpperCase()
    }
    return name.slice(0, 2).toUpperCase()
}

const avatarColors = [
    'bg-slate-200 text-slate-500',
    'bg-blue-100 text-blue-600',
    'bg-emerald-100 text-emerald-600',
    'bg-amber-100 text-amber-600',
    'bg-rose-100 text-rose-600',
    'bg-violet-100 text-violet-600',
]

export default function AdminCourseEdit() {
    const navigate = useNavigate()
    const { courseKey } = useSearch({ from: '/admin/course/edit' })
    const [users, setUsers] = useState<User[]>([])
    const [lectures, setLectures] = useState<Lecture[]>([])
    const [courseData, setCourseData] = useState<CourseUpdate>({
        title: '',
        description: '',
        sortNo: 0,
        userKeys: []
    })
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)
    const [error, setError] = useState<string | null>(null)
    const [expandedGrades, setExpandedGrades] = useState<number[]>([])
    const [showAllStudents, setShowAllStudents] = useState(false)

    const usersByGrade = useMemo(() => {
        return users.reduce((acc: UsersByGrade, user) => {
            if (!acc[user.grade]) {
                acc[user.grade] = [];
            }
            acc[user.grade].push(user);
            return acc;
        }, {});
    }, [users]);

    const enrolledUsers = useMemo(() => {
        const keys = courseData.userKeys || []
        return users.filter(u => keys.includes(u.userKey))
    }, [users, courseData.userKeys])

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [courseResult, usersResult, lecturesResult] = await Promise.all([
                    fetchCourse(courseKey),
                    fetchUsers(),
                    fetchLectures(courseKey),
                ]);

                setCourseData({
                    title: courseResult.title,
                    description: courseResult.description || '',
                    sortNo: courseResult.sortNo,
                    userKeys: courseResult.userKeys || []
                });
                setUsers(usersResult);
                setLectures(lecturesResult);
                setLoading(false);
            } catch (error) {
                console.error('Failed to fetch data:', error)
                setError('データの取得に失敗しました')
                setLoading(false)
            }
        }

        if (courseKey) {
            fetchData()
        }
    }, [courseKey])

    const handleSubmit = async () => {
        setSaving(true)
        try {
            await updateCourse(courseKey, courseData)
            toast.success('コースを更新しました')
            navigate({ to: '/admin/courses' })
        } catch (error) {
            console.error('Failed to update course:', error)
            toast.error('コースの更新に失敗しました')
            setSaving(false)
        }
    }

    const handleUserSelection = (userKey: string) => {
        setCourseData(prev => {
            const currentUserKeys = prev.userKeys || []
            const newUserKeys = currentUserKeys.includes(userKey)
                ? currentUserKeys.filter(k => k !== userKey)
                : [...currentUserKeys, userKey]
            return { ...prev, userKeys: newUserKeys }
        })
    }

    const handleGradeSelection = (grade: number) => {
        const usersInGrade = usersByGrade[grade] || []
        const userKeysInGrade = usersInGrade.map(u => u.userKey)

        setCourseData(prev => {
            const currentUserKeys = prev.userKeys || []
            const allSelected = userKeysInGrade.every(k => currentUserKeys.includes(k))

            const newUserKeys = allSelected
                ? currentUserKeys.filter(k => !userKeysInGrade.includes(k))
                : [...new Set([...currentUserKeys, ...userKeysInGrade])]

            return { ...prev, userKeys: newUserKeys }
        })
    }

    const toggleGrade = (grade: number) => {
        setExpandedGrades(prev =>
            prev.includes(grade)
                ? prev.filter(g => g !== grade)
                : [...prev, grade]
        )
    }

    const isGradeSelected = (grade: number) => {
        const usersInGrade = usersByGrade[grade] || []
        return usersInGrade.length > 0 && usersInGrade.every(user => courseData.userKeys?.includes(user.userKey))
    }

    const isGradePartiallySelected = (grade: number) => {
        const usersInGrade = usersByGrade[grade] || []
        const selectedCount = usersInGrade.filter(user => courseData.userKeys?.includes(user.userKey)).length
        return selectedCount > 0 && selectedCount < usersInGrade.length
    }

    const handleDeleteLecture = async (lectureKey: string) => {
        if (!confirm('この講義を削除しますか？')) return
        try {
            await deleteLectureApi(lectureKey)
            setLectures(prev => prev.filter(l => l.lectureKey !== lectureKey))
            toast.success('講義を削除しました')
        } catch {
            toast.error('講義の削除に失敗しました')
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
            <div className="flex items-center justify-center h-64">
                <div className="text-center">
                    <span className="material-symbols-outlined text-4xl text-error mb-2 block">error</span>
                    <p className="text-error">{error}</p>
                </div>
            </div>
        )
    }

    const displayedStudents = showAllStudents ? enrolledUsers : enrolledUsers.slice(0, 5)

    return (
        <>
            {/* Header */}
            <header className="flex flex-col md:flex-row justify-between md:items-end mb-12 gap-4">
                <div className="space-y-2">
                    <button
                        onClick={() => navigate({ to: '/admin/courses' })}
                        className="flex items-center gap-2 text-primary font-medium mb-1 hover:opacity-80 transition-opacity"
                    >
                        <span className="material-symbols-outlined text-sm">arrow_back</span>
                        <span className="text-xs uppercase tracking-widest font-label">コース管理に戻る</span>
                    </button>
                    <h1 className="text-4xl font-extrabold tracking-tight text-primary font-headline">
                        コースの編集
                    </h1>
                    <p className="text-on-surface-variant max-w-xl font-body">
                        高品質な学習体験を提供するために、コースの構成と内容を慎重に設計しましょう。
                    </p>
                </div>
                <div className="flex gap-4">
                    <button
                        onClick={() => navigate({ to: '/admin/courses' })}
                        className="px-6 py-2.5 rounded-lg border border-outline-variant/50 text-on-surface-variant font-bold hover:bg-surface-container-high transition-colors active:scale-95"
                    >
                        キャンセル
                    </button>
                    <button
                        onClick={handleSubmit}
                        disabled={saving}
                        className="px-8 py-2.5 rounded-lg bg-gradient-to-r from-primary to-primary-container text-white font-bold shadow-lg shadow-primary/10 hover:shadow-primary/20 transition-all active:scale-95 disabled:opacity-50"
                    >
                        {saving ? '保存中...' : '保存'}
                    </button>
                </div>
            </header>

            {/* Bento Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                {/* Left Column */}
                <div className="lg:col-span-7 space-y-8">
                    {/* Section 1: Basic Info */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <h3 className="text-xl font-bold font-headline mb-6 flex items-center gap-3">
                            <span className="w-1.5 h-6 bg-secondary-container rounded-full" />
                            基本情報
                        </h3>
                        <div className="space-y-6">
                            <div className="space-y-2">
                                <label className="block text-sm font-bold text-on-surface font-label">
                                    コース名 <span className="text-error">*</span>
                                </label>
                                <input
                                    type="text"
                                    className="w-full bg-surface-container-highest border-none rounded-xl px-4 py-3 focus:ring-2 focus:ring-secondary/20 transition-all text-on-surface placeholder:text-outline/50"
                                    placeholder="例：現代言語学の基礎"
                                    value={courseData.title}
                                    onChange={e => setCourseData({ ...courseData, title: e.target.value })}
                                />
                            </div>
                            <div className="space-y-2">
                                <label className="block text-sm font-bold text-on-surface font-label">
                                    コースの概要
                                </label>
                                <textarea
                                    rows={6}
                                    className="w-full bg-surface-container-highest border-none rounded-xl px-4 py-3 focus:ring-2 focus:ring-secondary/20 transition-all text-on-surface placeholder:text-outline/50"
                                    placeholder="このコースで学べる内容や対象となる受講生について記述してください..."
                                    value={courseData.description}
                                    onChange={e => setCourseData({ ...courseData, description: e.target.value })}
                                />
                            </div>
                            <div className="space-y-2">
                                <label className="block text-sm font-bold text-on-surface font-label">
                                    表示順
                                </label>
                                <input
                                    type="number"
                                    className="w-full bg-surface-container-highest border-none rounded-xl px-4 py-3 focus:ring-2 focus:ring-secondary/20 transition-all text-on-surface"
                                    value={courseData.sortNo}
                                    onChange={e => setCourseData({ ...courseData, sortNo: parseInt(e.target.value) || 0 })}
                                />
                            </div>
                        </div>
                    </section>

                    {/* Section 2: Lecture List */}
                    <section className="bg-surface-container-low p-8 rounded-2xl">
                        <div className="flex justify-between items-center mb-6">
                            <h3 className="text-xl font-bold font-headline flex items-center gap-3">
                                <span className="w-1.5 h-6 bg-primary-container rounded-full" />
                                レクチャー一覧
                            </h3>
                            <button
                                onClick={() => navigate({
                                    to: '/admin/lecture/add',
                                    search: { courseKey },
                                })}
                                className="flex items-center gap-2 text-primary font-bold text-sm bg-white px-4 py-2 rounded-full shadow-sm hover:shadow-md transition-all active:scale-95"
                            >
                                <span className="material-symbols-outlined text-lg">add_circle</span>
                                レクチャーを追加
                            </button>
                        </div>
                        <div className="space-y-3">
                            {lectures.length === 0 ? (
                                <div className="bg-surface-container-lowest p-8 rounded-xl text-center text-on-surface-variant">
                                    <span className="material-symbols-outlined text-3xl mb-2 block text-outline">video_library</span>
                                    <p className="text-sm">講義がありません。「レクチャーを追加」から追加してください。</p>
                                </div>
                            ) : (
                                lectures.map(lecture => (
                                    <div
                                        key={lecture.lectureKey}
                                        className="bg-surface-container-lowest p-4 rounded-xl border border-outline-variant/10 shadow-sm flex items-center gap-4 group"
                                    >
                                        <span className="material-symbols-outlined text-outline cursor-move group-hover:text-primary transition-colors">
                                            drag_indicator
                                        </span>
                                        <div className="flex-1 flex items-center justify-between">
                                            <div className="flex items-center gap-3">
                                                <span className="material-symbols-outlined text-primary">
                                                    {getLectureIcon(lecture.kind)}
                                                </span>
                                                <span className="font-medium font-body">{lecture.title}</span>
                                            </div>
                                            <div className="flex items-center gap-4">
                                                <span className="text-xs text-outline font-label">
                                                    {getLectureLabel(lecture.kind)}
                                                </span>
                                                <div className="flex gap-1">
                                                    <button
                                                        onClick={() => navigate({
                                                            to: '/admin/lecture/preview',
                                                            search: { lectureKey: lecture.lectureKey },
                                                        })}
                                                        className="p-2 hover:bg-surface-container rounded-lg text-outline transition-colors"
                                                    >
                                                        <span className="material-symbols-outlined text-sm">edit</span>
                                                    </button>
                                                    <button
                                                        onClick={() => handleDeleteLecture(lecture.lectureKey)}
                                                        className="p-2 hover:bg-error-container/20 rounded-lg text-error transition-colors"
                                                    >
                                                        <span className="material-symbols-outlined text-sm">delete</span>
                                                    </button>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                ))
                            )}
                        </div>
                    </section>

                    {/* Section 3: Enrolled Students */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <div className="flex justify-between items-center mb-6">
                            <h3 className="text-xl font-bold font-headline flex items-center gap-3">
                                <span className="w-1.5 h-6 bg-tertiary-container rounded-full" />
                                受講生の管理
                            </h3>
                        </div>

                        {/* Enrolled Students Table */}
                        {enrolledUsers.length > 0 && (
                            <div className="border border-outline-variant/20 rounded-xl overflow-hidden mb-6">
                                <table className="w-full text-left border-collapse">
                                    <thead className="bg-surface-container-low text-on-surface-variant text-xs font-bold uppercase tracking-wider">
                                        <tr>
                                            <th className="px-6 py-4 font-label">受講生名</th>
                                            <th className="px-6 py-4 font-label">学校</th>
                                            <th className="px-6 py-4 font-label">学年</th>
                                            <th className="px-6 py-4 text-right font-label">操作</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-outline-variant/10">
                                        {displayedStudents.map((user, i) => (
                                            <tr key={user.userKey} className="hover:bg-surface-container-low/50 transition-colors">
                                                <td className="px-6 py-4">
                                                    <div className="flex items-center gap-3">
                                                        <div className={`w-8 h-8 rounded-full flex items-center justify-center font-bold text-xs ${avatarColors[i % avatarColors.length]}`}>
                                                            {getInitials(user.realName)}
                                                        </div>
                                                        <span className="text-sm font-medium">{user.realName}</span>
                                                    </div>
                                                </td>
                                                <td className="px-6 py-4 text-sm text-on-surface-variant">
                                                    {user.school || '—'}
                                                </td>
                                                <td className="px-6 py-4 text-sm text-on-surface-variant">
                                                    {user.grade ? getGradeLabel(user.grade) : '—'}
                                                </td>
                                                <td className="px-6 py-4 text-right">
                                                    <button
                                                        onClick={() => handleUserSelection(user.userKey)}
                                                        className="text-error hover:text-error/80 font-bold text-xs flex items-center gap-1 ml-auto"
                                                    >
                                                        <span className="material-symbols-outlined text-sm">person_remove</span>
                                                        解除
                                                    </button>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                                {enrolledUsers.length > 5 && (
                                    <div className="p-4 bg-surface-container-low text-center">
                                        <button
                                            onClick={() => setShowAllStudents(v => !v)}
                                            className="text-xs font-bold text-primary hover:underline"
                                        >
                                            {showAllStudents
                                                ? '折りたたむ'
                                                : `全ての受講生を表示 (${enrolledUsers.length}名)`}
                                        </button>
                                    </div>
                                )}
                            </div>
                        )}

                        {/* Grade-based user selection */}
                        <h4 className="text-sm font-bold text-on-surface font-label mb-3">受講生を追加・変更</h4>
                        <div className="border border-outline-variant/20 rounded-xl overflow-hidden divide-y divide-outline-variant/10">
                            {Object.entries(usersByGrade)
                                .sort(([a], [b]) => Number(a) - Number(b))
                                .map(([grade, gradeUsers]) => (
                                    <div key={grade} className="p-3">
                                        <div className="flex items-center gap-3">
                                            <input
                                                type="checkbox"
                                                checked={isGradeSelected(Number(grade))}
                                                ref={input => {
                                                    if (input) input.indeterminate = isGradePartiallySelected(Number(grade));
                                                }}
                                                onChange={() => handleGradeSelection(Number(grade))}
                                                className="rounded border-outline-variant text-primary focus:ring-primary/30"
                                            />
                                            <button
                                                type="button"
                                                onClick={() => toggleGrade(Number(grade))}
                                                className="flex items-center gap-2 text-sm font-medium text-on-surface hover:text-primary transition-colors"
                                            >
                                                <span>{getGradeLabel(Number(grade))}</span>
                                                <span className="text-on-surface-variant">({gradeUsers.length}名)</span>
                                                <span className={`material-symbols-outlined text-sm transition-transform ${expandedGrades.includes(Number(grade)) ? 'rotate-90' : ''}`}>
                                                    chevron_right
                                                </span>
                                            </button>
                                        </div>
                                        {expandedGrades.includes(Number(grade)) && (
                                            <div className="ml-8 mt-3 grid grid-cols-2 gap-2">
                                                {gradeUsers.map((user: User) => (
                                                    <label key={user.userKey} className="flex items-center gap-2 cursor-pointer">
                                                        <input
                                                            type="checkbox"
                                                            checked={courseData.userKeys?.includes(user.userKey) ?? false}
                                                            onChange={() => handleUserSelection(user.userKey)}
                                                            className="rounded border-outline-variant text-primary focus:ring-primary/30"
                                                        />
                                                        <span className="text-sm text-on-surface-variant">{user.realName}</span>
                                                    </label>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                ))}
                        </div>
                    </section>
                </div>

                {/* Right Column */}
                <div className="lg:col-span-5 space-y-8">
                    {/* Thumbnail Upload Placeholder */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <h3 className="text-xl font-bold font-headline mb-6 flex items-center gap-3">
                            <span className="w-1.5 h-6 bg-tertiary-container rounded-full" />
                            サムネイル画像のアップロード
                        </h3>
                        <div className="space-y-6">
                            <div className="aspect-video w-full rounded-2xl overflow-hidden bg-surface-container-highest flex items-center justify-center border-2 border-dashed border-outline-variant">
                                <div className="text-center text-outline">
                                    <span className="material-symbols-outlined text-4xl mb-2 block">add_photo_alternate</span>
                                    <p className="text-xs">サムネイル機能は準備中です</p>
                                </div>
                            </div>
                            <div className="bg-surface-container-high/30 p-4 rounded-xl space-y-3">
                                <h4 className="text-xs font-bold text-outline uppercase tracking-widest font-label">プレビュー・ヒント</h4>
                                <div className="flex gap-4">
                                    <div className="w-12 h-12 bg-white rounded-lg flex items-center justify-center flex-shrink-0 shadow-sm">
                                        <span className="material-symbols-outlined text-secondary">tips_and_updates</span>
                                    </div>
                                    <p className="text-xs text-on-surface-variant leading-relaxed font-body">
                                        高品質な画像は受講生の意欲を向上させます。テキストの少ない、象徴的な画像を選びましょう。
                                    </p>
                                </div>
                            </div>
                        </div>
                    </section>

                    {/* Course Meta / Settings Placeholder */}
                    <section className="bg-primary-container text-white p-8 rounded-2xl shadow-xl shadow-primary/10">
                        <h3 className="text-lg font-bold font-headline mb-4 flex items-center gap-3">
                            <span className="material-symbols-outlined">visibility</span>
                            公開設定
                        </h3>
                        <div className="space-y-6">
                            <div className="flex items-center justify-between">
                                <span className="text-sm font-medium opacity-90 font-body">ステータス</span>
                                <div className="bg-white/20 px-3 py-1 rounded-full text-xs font-bold backdrop-blur-md font-label">
                                    公開設定は準備中
                                </div>
                            </div>
                            <div className="flex items-center justify-between opacity-50">
                                <span className="text-sm font-medium font-body">修了証の発行</span>
                                <div className="w-12 h-6 bg-white/20 rounded-full p-1 cursor-not-allowed">
                                    <div className="w-4 h-4 bg-white/50 rounded-full" />
                                </div>
                            </div>
                            <hr className="border-white/10" />
                            <div className="space-y-2 opacity-50">
                                <label className="text-xs font-bold opacity-70 font-label">受講価格 (¥)</label>
                                <input
                                    disabled
                                    type="number"
                                    placeholder="—"
                                    className="w-full bg-white/10 border-none rounded-xl px-4 py-3 text-white font-bold text-xl placeholder:text-white/30 cursor-not-allowed"
                                />
                            </div>
                        </div>
                    </section>
                </div>
            </div>

            {/* Sticky Mobile Bottom Bar */}
            <div className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-outline-variant/10 p-4 flex gap-4 z-50">
                <button
                    onClick={() => navigate({ to: '/admin/courses' })}
                    className="flex-1 py-3 rounded-xl border border-outline-variant text-on-surface-variant font-bold"
                >
                    キャンセル
                </button>
                <button
                    onClick={handleSubmit}
                    disabled={saving}
                    className="flex-1 py-3 rounded-xl bg-primary text-white font-bold shadow-lg disabled:opacity-50"
                >
                    {saving ? '保存中...' : '保存'}
                </button>
            </div>
        </>
    )
}