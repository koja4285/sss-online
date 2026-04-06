import { useNavigate, useSearch } from "@tanstack/react-router"
import { useEffect, useState } from "react"
import { toast } from "react-toastify"
import { apiClient } from "../../api/apiClient"
import { Role, User, UserUpdate } from "../../types/user"

const gradeOptions = [
    { value: 1, label: '中学1年生' },
    { value: 2, label: '中学2年生' },
    { value: 3, label: '中学3年生' },
    { value: 4, label: '高校1年生' },
    { value: 5, label: '高校2年生' },
    { value: 6, label: '高校3年生' },
    { value: 7, label: 'その他' },
]

export default function AdminUserEdit() {
    const { userKey } = useSearch({ from: "/admin/user/edit" })
    const navigate = useNavigate()
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)
    const [showPassword, setShowPassword] = useState(false)
    const [userData, setUserData] = useState<User | null>(null)
    const [form, setForm] = useState<UserUpdate & { username?: string; role?: number }>({
        realName: '',
        school: '',
        grade: 4,
        email: '',
        password: '',
    })

    useEffect(() => {
        if (!userKey) return
        const fetchUser = async () => {
            try {
                const response = await apiClient.get<User>(`/admin/users/${userKey}`)
                const user = response.data
                setUserData(user)
                setForm({
                    realName: user.realName,
                    school: user.school,
                    grade: user.grade,
                    email: user.email || '',
                    password: '',
                    username: user.username,
                    role: user.role,
                })
            } catch {
                toast.error('ユーザー情報の取得に失敗しました')
            } finally {
                setLoading(false)
            }
        }
        fetchUser()
    }, [userKey])

    const handleSubmit = async () => {
        if (!form.realName?.trim()) {
            toast.error('氏名を入力してください')
            return
        }

        setSaving(true)
        try {
            const payload: UserUpdate = {
                realName: form.realName,
                school: form.school,
                grade: form.grade,
                email: form.email || undefined,
            }
            if (form.password && form.password.trim()) {
                payload.password = form.password
            }
            await apiClient.put(`/admin/users/${userKey}`, payload)
            toast.success('ユーザー情報を更新しました')
            navigate({ to: '/admin/users' })
        } catch {
            toast.error('ユーザー情報の更新に失敗しました')
        } finally {
            setSaving(false)
        }
    }

    const handleDelete = async () => {
        if (!confirm('本当にこのユーザーを削除しますか？')) return
        try {
            await apiClient.delete(`/admin/users/${userKey}`)
            toast.success('ユーザーを削除しました')
            navigate({ to: '/admin/users' })
        } catch {
            toast.error('ユーザーの削除に失敗しました')
        }
    }

    const formatDate = (dateStr: string | null) => {
        if (!dateStr) return '—'
        const d = new Date(dateStr)
        return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日`
    }

    if (loading) {
        return (
            <div className="flex items-center justify-center py-32">
                <div className="text-center space-y-4">
                    <span className="material-symbols-outlined text-5xl text-outline animate-pulse">hourglass_empty</span>
                    <p className="text-on-surface-variant font-body">読み込み中...</p>
                </div>
            </div>
        )
    }

    if (!userData) {
        return (
            <div className="flex items-center justify-center py-32">
                <div className="text-center space-y-4">
                    <span className="material-symbols-outlined text-5xl text-error">error</span>
                    <p className="text-on-surface-variant font-body">ユーザーが見つかりません</p>
                    <button
                        onClick={() => navigate({ to: '/admin/users' })}
                        className="text-primary font-bold hover:underline"
                    >
                        受講生一覧に戻る
                    </button>
                </div>
            </div>
        )
    }

    return (
        <>
            {/* Header */}
            <header className="flex flex-col md:flex-row justify-between md:items-end mb-12 gap-4">
                <div className="space-y-2">
                    <button
                        onClick={() => navigate({ to: '/admin/users' })}
                        className="flex items-center gap-2 text-primary font-medium mb-1 hover:opacity-80 transition-opacity"
                    >
                        <span className="material-symbols-outlined text-sm">arrow_back</span>
                        <span className="text-xs uppercase tracking-widest font-label">受講生管理に戻る</span>
                    </button>
                    <h1 className="text-4xl font-extrabold tracking-tight text-primary font-headline">
                        生徒の編集
                    </h1>
                    <p className="text-outline max-w-xl font-body">
                        既存のプロファイル情報を更新します。
                    </p>
                </div>
                <div className="flex gap-4">
                    <button
                        onClick={() => navigate({ to: '/admin/users' })}
                        className="px-6 py-2.5 rounded-lg border border-outline-variant/50 text-on-surface-variant font-bold hover:bg-surface-container-high transition-colors active:scale-95"
                    >
                        キャンセル
                    </button>
                    <button
                        onClick={handleSubmit}
                        disabled={saving}
                        className="px-8 py-2.5 rounded-lg bg-gradient-to-r from-primary to-primary-container text-white font-bold shadow-lg shadow-primary/10 hover:shadow-primary/20 transition-all active:scale-95 disabled:opacity-50"
                    >
                        {saving ? '更新中...' : '保存'}
                    </button>
                </div>
            </header>

            {/* Bento Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
                {/* Left Column */}
                <div className="lg:col-span-7 space-y-8">
                    {/* Section: 基本情報 */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <h3 className="text-xl font-bold font-headline mb-6 flex items-center gap-3">
                            <span className="w-1.5 h-6 bg-secondary-container rounded-full" />
                            基本情報
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">
                                    氏名 (Real Name) <span className="text-error">*</span>
                                </label>
                                <input
                                    type="text"
                                    placeholder="例: 山田 太郎"
                                    value={form.realName}
                                    onChange={e => setForm({ ...form, realName: e.target.value })}
                                    className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 focus:ring-2 focus:ring-secondary/20 transition-all text-sm placeholder:text-outline/40"
                                />
                            </div>
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">メールアドレス (Email)</label>
                                <input
                                    type="email"
                                    placeholder="student@example.jp"
                                    value={form.email ?? ''}
                                    onChange={e => setForm({ ...form, email: e.target.value })}
                                    className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 focus:ring-2 focus:ring-secondary/20 transition-all text-sm placeholder:text-outline/40"
                                />
                            </div>
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">学校名 (School)</label>
                                <input
                                    type="text"
                                    placeholder="例: 第一高等学校"
                                    value={form.school ?? ''}
                                    onChange={e => setForm({ ...form, school: e.target.value })}
                                    className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 focus:ring-2 focus:ring-secondary/20 transition-all text-sm placeholder:text-outline/40"
                                />
                            </div>
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">学年 (Grade)</label>
                                <div className="relative">
                                    <select
                                        value={form.grade}
                                        onChange={e => setForm({ ...form, grade: Number(e.target.value) })}
                                        className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 appearance-none focus:ring-2 focus:ring-secondary/20 transition-all text-sm pr-10"
                                    >
                                        {gradeOptions.map(opt => (
                                            <option key={opt.value} value={opt.value}>{opt.label}</option>
                                        ))}
                                    </select>
                                    <span className="material-symbols-outlined absolute right-3 top-3 text-outline pointer-events-none">
                                        expand_more
                                    </span>
                                </div>
                            </div>
                        </div>
                    </section>

                    {/* Section: アカウント設定 */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <h3 className="text-xl font-bold font-headline mb-6 flex items-center gap-3">
                            <span className="w-1.5 h-6 bg-primary-container rounded-full" />
                            アカウント設定
                        </h3>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">ユーザー名 (Username)</label>
                                <input
                                    type="text"
                                    value={form.username ?? ''}
                                    disabled
                                    className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 text-sm text-outline cursor-not-allowed"
                                />
                            </div>
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">新しいパスワード (Password)</label>
                                <div className="relative">
                                    <input
                                        type={showPassword ? 'text' : 'password'}
                                        placeholder="変更する場合のみ入力"
                                        value={form.password ?? ''}
                                        onChange={e => setForm({ ...form, password: e.target.value })}
                                        className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 focus:ring-2 focus:ring-secondary/20 transition-all text-sm pr-10"
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        className="absolute right-3 top-3 text-outline hover:text-primary"
                                    >
                                        <span className="material-symbols-outlined text-sm">
                                            {showPassword ? 'visibility_off' : 'visibility'}
                                        </span>
                                    </button>
                                </div>
                                <p className="text-[10px] text-outline px-1">空欄の場合はパスワードを変更しません。</p>
                            </div>
                            <div className="flex flex-col gap-2 md:col-span-2">
                                <label className="text-sm font-bold text-on-surface font-label">ロール (Role)</label>
                                <div className="flex gap-4">
                                    <div className="flex-1">
                                        <div className={`flex items-center justify-between p-4 rounded-xl transition-all ${form.role === Role.student
                                                ? 'bg-primary-fixed/30 border-2 border-primary'
                                                : 'bg-surface-container-highest border-2 border-transparent'
                                            }`}>
                                            <div className="flex items-center gap-3">
                                                <span className="material-symbols-outlined text-primary">person</span>
                                                <span className="text-sm font-medium">生徒 (Student)</span>
                                            </div>
                                            {form.role === Role.student && (
                                                <span
                                                    className="material-symbols-outlined text-primary"
                                                    style={{ fontVariationSettings: "'FILL' 1" }}
                                                >
                                                    check_circle
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                    <div className="flex-1">
                                        <div className={`flex items-center justify-between p-4 rounded-xl transition-all ${form.role === Role.admin
                                                ? 'bg-primary-fixed/30 border-2 border-primary'
                                                : 'bg-surface-container-highest border-2 border-transparent'
                                            }`}>
                                            <div className="flex items-center gap-3 text-outline">
                                                <span className="material-symbols-outlined">verified_user</span>
                                                <span className="text-sm font-medium">管理者 (Admin)</span>
                                            </div>
                                            {form.role === Role.admin && (
                                                <span
                                                    className="material-symbols-outlined text-primary"
                                                    style={{ fontVariationSettings: "'FILL' 1" }}
                                                >
                                                    check_circle
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                </div>
                                <p className="text-[10px] text-outline px-1">ロールの変更はこの画面からできません。</p>
                            </div>
                        </div>
                    </section>

                    {/* Danger Zone */}
                    <section className="bg-error-container/10 p-6 rounded-2xl border border-error/10">
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                <span className="material-symbols-outlined text-error">warning</span>
                                <div>
                                    <p className="text-sm font-bold text-error">アカウントの削除</p>
                                    <p className="text-xs text-on-surface-variant">この操作は取り消せません。</p>
                                </div>
                            </div>
                            <button
                                onClick={handleDelete}
                                className="px-5 py-2 rounded-lg border border-error text-error font-bold text-sm hover:bg-error hover:text-on-error transition-colors active:scale-95"
                            >
                                削除
                            </button>
                        </div>
                    </section>
                </div>

                {/* Right Column */}
                <div className="lg:col-span-5 space-y-8">
                    {/* Profile Photo Placeholder */}
                    <section className="bg-surface-container-lowest p-8 rounded-2xl shadow-sm border border-outline-variant/5">
                        <h3 className="text-xl font-bold font-headline mb-6 flex items-center gap-3">
                            <span className="w-1.5 h-6 bg-tertiary-container rounded-full" />
                            プロフィール写真のアップロード
                        </h3>
                        <div className="space-y-6">
                            <div className="aspect-square w-48 mx-auto rounded-3xl overflow-hidden bg-surface-container-highest flex items-center justify-center border-2 border-dashed border-outline-variant">
                                <div className="text-center text-outline">
                                    <span className="material-symbols-outlined text-4xl mb-2 block">add_a_photo</span>
                                    <p className="text-xs">写真機能は準備中です</p>
                                </div>
                            </div>
                            <div className="bg-surface-container-high/30 p-4 rounded-xl space-y-3">
                                <h4 className="text-xs font-bold text-outline uppercase tracking-widest font-label">プレビュー・ヒント</h4>
                                <div className="flex gap-4">
                                    <div className="w-12 h-12 bg-white rounded-lg flex items-center justify-center flex-shrink-0 shadow-sm">
                                        <span className="material-symbols-outlined text-secondary">tips_and_updates</span>
                                    </div>
                                    <p className="text-xs text-on-surface-variant leading-relaxed font-body">
                                        推奨サイズ: 400x400px (JPG/PNG)。明るく、顔がはっきりとわかる写真を選びましょう。
                                    </p>
                                </div>
                            </div>
                        </div>
                    </section>

                    {/* Account Status Card */}
                    <section className="bg-primary-container text-white p-8 rounded-2xl shadow-xl shadow-primary/10">
                        <h3 className="text-lg font-bold font-headline mb-4 flex items-center gap-3">
                            <span className="material-symbols-outlined">visibility</span>
                            アカウント状態
                        </h3>
                        <div className="space-y-6">
                            <div className="flex items-center justify-between">
                                <span className="text-sm font-medium opacity-90 font-body">ステータス</span>
                                <div className="bg-white/20 px-3 py-1 rounded-full text-xs font-bold backdrop-blur-md font-label">
                                    有効
                                </div>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-sm font-medium opacity-90 font-body">最終ログイン</span>
                                <span className="text-xs font-bold font-label">
                                    {userData.lastLoginDate ? formatDate(userData.lastLoginDate) : 'なし'}
                                </span>
                            </div>
                            <hr className="border-white/10" />
                            <div className="space-y-2">
                                <label className="text-xs font-bold opacity-70 font-label">登録日</label>
                                <p className="font-bold text-lg font-headline">{formatDate(userData.createdDate)}</p>
                            </div>
                        </div>
                    </section>

                    {/* Manager Memo */}
                    <div className="bg-tertiary-container/10 p-5 rounded-2xl flex gap-3 items-start border border-tertiary-container/10">
                        <span className="material-symbols-outlined text-tertiary-container mt-0.5">lightbulb</span>
                        <div>
                            <p className="text-sm font-bold text-tertiary-container mb-1">管理者メモ</p>
                            <p className="text-xs text-on-tertiary-fixed leading-relaxed font-body">
                                アカウント作成後、登録されたメールアドレスにログイン情報とウェルカムガイドが自動送信されます。
                            </p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Sticky Mobile Bottom Bar */}
            <div className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-outline-variant/10 p-4 flex gap-4 z-50">
                <button
                    onClick={() => navigate({ to: '/admin/users' })}
                    className="flex-1 py-3 rounded-xl border border-outline-variant text-on-surface-variant font-bold"
                >
                    キャンセル
                </button>
                <button
                    onClick={handleSubmit}
                    disabled={saving}
                    className="flex-1 py-3 rounded-xl bg-primary text-white font-bold shadow-lg disabled:opacity-50"
                >
                    {saving ? '更新中...' : '保存'}
                </button>
            </div>
        </>
    )
}
