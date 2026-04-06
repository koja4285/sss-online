import { useNavigate } from '@tanstack/react-router'
import { useEffect, useMemo, useState } from 'react'
import { toast } from 'react-toastify'
import { createCourse } from '../../../api/adminCourseApi'
import { fetchUsers as fetchUsersApi } from '../../../api/adminUserApi'
import { CourseCreate } from '../../../types/courses'
import { User } from '../../../types/user'

interface UsersByGrade {
    [key: number]: User[];
}

const gradeLabels: { [key: number]: string } = {
    1: '中1',
    2: '中2',
    3: '中3',
    4: '高1',
    5: '高2',
    6: '高3',
    7: 'その他',
}

export default function AdminCourseAdd() {
    const navigate = useNavigate()
    const [users, setUsers] = useState<User[]>([])
    const [courseData, setCourseData] = useState<CourseCreate>({
        title: '',
        description: '',
        sortNo: 0,
        userKeys: []
    })
    const [saving, setSaving] = useState(false)
    const [expandedGrades, setExpandedGrades] = useState<number[]>([])

    const usersByGrade = useMemo(() => {
        return users.reduce((acc: UsersByGrade, user) => {
            if (!acc[user.grade]) {
                acc[user.grade] = [];
            }
            acc[user.grade].push(user);
            return acc;
        }, {});
    }, [users]);

    useEffect(() => {
        const fetchUsers = async () => {
            try {
                const data = await fetchUsersApi()
                setUsers(data)
            } catch (error) {
                console.error('Failed to fetch users:', error)
                toast.error('ユーザー一覧の取得に失敗しました')
            }
        }
        fetchUsers()
    }, [])

    const handleSubmit = async () => {
        if (!courseData.title.trim()) {
            toast.error('コース名を入力してください')
            return
        }
        setSaving(true)
        try {
            await createCourse(courseData)
            toast.success('コースを作成しました')
            navigate({ to: '/admin/courses' })
        } catch (error) {
            console.error('Failed to create course:', error)
            toast.error('コースの作成に失敗しました')
        } finally {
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
                        コースの作成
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
                        {saving ? '作成中...' : '作成'}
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

                    {/* Section 2: Student Selection */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <h3 className="text-xl font-bold font-headline mb-6 flex items-center gap-3">
                            <span className="w-1.5 h-6 bg-tertiary-container rounded-full" />
                            受講生の管理
                        </h3>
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
                                                <span>{gradeLabels[Number(grade)]}</span>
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

                    {/* Course Meta Placeholder */}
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
                    {saving ? '作成中...' : '作成'}
                </button>
            </div>
        </>
    )
}