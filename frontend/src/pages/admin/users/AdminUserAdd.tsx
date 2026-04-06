import { useNavigate } from "@tanstack/react-router"
import { useState } from "react"
import { toast } from "react-toastify"
import { apiClient } from "../../../api/apiClient"
import { Role, UserCreate } from "../../../types/user"

const gradeOptions = [
    { value: 1, label: '中学1年生' },
    { value: 2, label: '中学2年生' },
    { value: 3, label: '中学3年生' },
    { value: 4, label: '高校1年生' },
    { value: 5, label: '高校2年生' },
    { value: 6, label: '高校3年生' },
    { value: 7, label: 'その他' },
]

export default function AdminUserAdd() {
    const navigate = useNavigate()
    const [saving, setSaving] = useState(false)
    const [showPassword, setShowPassword] = useState(false)
    const [form, setForm] = useState<UserCreate>({
        username: '',
        password: '',
        realName: '',
        school: '',
        grade: 4,
        email: '',
        role: Role.student,
    })

    const handleSubmit = async () => {
        if (!form.username.trim()) {
            toast.error('ユーザー名を入力してください')
            return
        }
        if (!form.realName.trim()) {
            toast.error('氏名を入力してください')
            return
        }

        setSaving(true)
        try {
            await apiClient.post('/admin/users', form)
            toast.success('生徒を登録しました')
            navigate({ to: '/admin/users' })
        } catch (err: any) {
            const detail = err.response?.data?.detail
            toast.error(detail || '登録に失敗しました')
        } finally {
            setSaving(false)
        }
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
                        生徒の追加
                    </h1>
                    <p className="text-outline max-w-xl font-body">
                        新しい生徒のアカウントを作成します。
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
                        {saving ? '登録中...' : '保存'}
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
                                    value={form.email}
                                    onChange={e => setForm({ ...form, email: e.target.value })}
                                    className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 focus:ring-2 focus:ring-secondary/20 transition-all text-sm placeholder:text-outline/40"
                                />
                            </div>
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">学校名 (School)</label>
                                <input
                                    type="text"
                                    placeholder="例: 第一高等学校"
                                    value={form.school}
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
                                <label className="text-sm font-bold text-on-surface font-label">
                                    ユーザー名 (Username) <span className="text-error">*</span>
                                </label>
                                <input
                                    type="text"
                                    placeholder="student_2024"
                                    value={form.username}
                                    onChange={e => setForm({ ...form, username: e.target.value })}
                                    className="w-full bg-surface-container-highest border-none rounded-xl py-3 px-4 focus:ring-2 focus:ring-secondary/20 transition-all text-sm"
                                />
                            </div>
                            <div className="flex flex-col gap-2">
                                <label className="text-sm font-bold text-on-surface font-label">パスワード (Password)</label>
                                <div className="relative">
                                    <input
                                        type={showPassword ? 'text' : 'password'}
                                        placeholder="空欄の場合はデフォルト値"
                                        value={form.password}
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
                                <p className="text-[10px] text-outline px-1">8文字以上の英数字を入力してください。</p>
                            </div>
                            <div className="flex flex-col gap-2 md:col-span-2">
                                <label className="text-sm font-bold text-on-surface font-label">ロール (Role)</label>
                                <div className="flex gap-4">
                                    <label className="flex-1 cursor-pointer">
                                        <input
                                            type="radio"
                                            name="role"
                                            checked={form.role === Role.student}
                                            onChange={() => setForm({ ...form, role: Role.student })}
                                            className="hidden peer"
                                        />
                                        <div className="flex items-center justify-between p-4 bg-surface-container-highest border-2 border-transparent rounded-xl peer-checked:border-primary peer-checked:bg-primary-fixed/30 transition-all">
                                            <div className="flex items-center gap-3">
                                                <span className="material-symbols-outlined text-primary">person</span>
                                                <span className="text-sm font-medium">生徒 (Student)</span>
                                            </div>
                                            <span
                                                className="material-symbols-outlined text-primary"
                                                style={{ fontVariationSettings: "'FILL' 1", opacity: form.role === Role.student ? 1 : 0 }}
                                            >
                                                check_circle
                                            </span>
                                        </div>
                                    </label>
                                    <label className="flex-1 cursor-pointer">
                                        <input
                                            type="radio"
                                            name="role"
                                            checked={form.role === Role.admin}
                                            onChange={() => setForm({ ...form, role: Role.admin })}
                                            className="hidden peer"
                                        />
                                        <div className="flex items-center justify-between p-4 bg-surface-container-highest border-2 border-transparent rounded-xl peer-checked:border-primary peer-checked:bg-primary-fixed/30 transition-all">
                                            <div className="flex items-center gap-3 text-outline">
                                                <span className="material-symbols-outlined">verified_user</span>
                                                <span className="text-sm font-medium">管理者 (Admin)</span>
                                            </div>
                                            <span
                                                className="material-symbols-outlined text-primary"
                                                style={{ fontVariationSettings: "'FILL' 1", opacity: form.role === Role.admin ? 1 : 0 }}
                                            >
                                                check_circle
                                            </span>
                                        </div>
                                    </label>
                                </div>
                            </div>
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
                    {saving ? '登録中...' : '保存'}
                </button>
            </div>
        </>
    )
}
