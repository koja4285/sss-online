import { useEffect, useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { useForm } from "react-hook-form"
import { toast } from "react-toastify"
import { fetchMe, updateMe } from "../../api/userApi"
import type { User } from "../../types/user"
import StudentBottomNav from "../../components/student/StudentBottomNav"

interface ProfileForm {
    username: string
    currentPassword: string
    newPassword: string
    confirmPassword: string
}

function formatLastLogin(dateStr: string | null): string {
    if (!dateStr) return "未ログイン"
    const d = new Date(dateStr)
    return d.toLocaleString("ja-JP", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
    })
}

function gradeLabel(grade: number): string {
    const labels: Record<number, string> = {
        1: "中1",
        2: "中2",
        3: "中3",
        4: "高1",
        5: "高2",
        6: "高3",
        7: "その他",
    }
    return labels[grade] ?? `${grade}年生`
}

export default function StudentProfile() {
    const navigate = useNavigate()
    const [user, setUser] = useState<User | null>(null)
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)

    const {
        register,
        handleSubmit,
        reset,
        watch,
        setError,
        formState: { errors },
    } = useForm<ProfileForm>({
        defaultValues: {
            username: "",
            currentPassword: "",
            newPassword: "",
            confirmPassword: "",
        },
    })

    useEffect(() => {
        const load = async () => {
            try {
                const data = await fetchMe()
                setUser(data)
                reset({
                    username: data.username,
                    currentPassword: "",
                    newPassword: "",
                    confirmPassword: "",
                })
            } catch {
                // 401 handled globally
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [reset])

    const newPassword = watch("newPassword")
    const confirmPassword = watch("confirmPassword")
    const currentPassword = watch("currentPassword")

    const onSubmit = async (values: ProfileForm) => {
        const passwordFieldsFilled =
            values.currentPassword || values.newPassword || values.confirmPassword

        // If any password field is touched, all three are required
        if (passwordFieldsFilled) {
            if (!values.currentPassword) {
                setError("currentPassword", { message: "現在のパスワードを入力してください" })
                return
            }
            if (!values.newPassword) {
                setError("newPassword", { message: "新しいパスワードを入力してください" })
                return
            }
            if (!values.confirmPassword) {
                setError("confirmPassword", { message: "確認用パスワードを入力してください" })
                return
            }
            if (values.newPassword !== values.confirmPassword) {
                setError("confirmPassword", { message: "新しいパスワードが一致しません" })
                return
            }
        }

        setSaving(true)
        try {
            // Always update username
            const updated = await updateMe({ username: values.username })
            setUser(updated)

            // Update password if fields are filled
            if (passwordFieldsFilled && values.newPassword) {
                await updateMe({ password: values.newPassword })
            }

            toast.success("プロフィールを更新しました")
            reset({
                username: updated.username,
                currentPassword: "",
                newPassword: "",
                confirmPassword: "",
            })
        } catch {
            toast.error("更新に失敗しました")
        } finally {
            setSaving(false)
        }
    }

    const handleCancel = () => {
        if (user) {
            reset({
                username: user.username,
                currentPassword: "",
                newPassword: "",
                confirmPassword: "",
            })
        }
    }

    return (
        <div className="min-h-screen bg-surface text-on-surface antialiased pb-24">
            {/* Top App Bar */}
            <header className="fixed top-0 w-full z-50 bg-surface/80 backdrop-blur-xl bg-surface-container-low shadow-[0_8px_24px_rgba(25,27,34,0.06)] flex items-center justify-between px-6 h-16">
                <button
                    className="text-primary hover:bg-surface-container/50 p-2 rounded-full transition-all duration-300 ease-in-out active:scale-95 flex items-center justify-center"
                    onClick={() => navigate({ to: "/student/dashboard" })}
                    aria-label="戻る"
                >
                    <span className="material-symbols-outlined">arrow_back</span>
                </button>
                <h1 className="font-headline tracking-[-0.02em] font-bold text-lg text-primary">
                    Academic Profile
                </h1>
                <button
                    className="text-primary hover:bg-surface-container/50 p-2 rounded-full transition-all duration-300 ease-in-out active:scale-95 flex items-center justify-center"
                    aria-label="設定"
                    disabled
                >
                    <span className="material-symbols-outlined">settings</span>
                </button>
            </header>

            <main className="pt-24 px-6 max-w-3xl mx-auto space-y-8">
                {loading ? (
                    <div className="flex items-center justify-center py-24 text-outline">
                        <span className="material-symbols-outlined text-4xl animate-spin">
                            progress_activity
                        </span>
                    </div>
                ) : (
                    <>
                        {/* Profile Header Card */}
                        <section className="relative bg-surface-container-low rounded-3xl p-8 flex flex-col items-center text-center shadow-[0_8px_24px_rgba(25,27,34,0.06)] mt-8">
                            {/* Avatar */}
                            <div className="relative -mt-16 mb-4 group">
                                <div className="w-32 h-32 rounded-full overflow-hidden border-4 border-surface shadow-[0_8px_24px_rgba(25,27,34,0.06)] bg-surface-container-highest flex items-center justify-center">
                                    <span className="material-symbols-outlined text-6xl text-outline">
                                        account_circle
                                    </span>
                                </div>
                                <div className="absolute bottom-0 right-0 bg-primary text-on-primary p-2 rounded-full shadow-lg border-2 border-surface flex items-center justify-center">
                                    <span className="material-symbols-outlined text-sm">edit</span>
                                </div>
                            </div>

                            {/* Identity */}
                            <h2 className="font-headline text-3xl font-bold tracking-tight text-primary">
                                {user?.realName}
                            </h2>
                            <div className="flex items-center gap-2 mt-2 text-on-surface-variant font-body">
                                <span className="material-symbols-outlined text-lg">school</span>
                                <span>
                                    {user?.school} • {gradeLabel(user?.grade ?? 0)}
                                </span>
                            </div>
                            <div className="mt-4 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-surface-container-highest text-on-surface-variant text-xs font-label">
                                <span className="material-symbols-outlined text-xs">schedule</span>
                                <span>最終ログイン: {formatLastLogin(user?.lastLoginDate ?? null)}</span>
                            </div>
                        </section>

                        {/* Edit Form */}
                        <form onSubmit={handleSubmit(onSubmit)} noValidate>
                            <section className="space-y-6">
                                <h3 className="font-headline text-xl font-bold text-primary pl-2">
                                    Account Settings
                                </h3>

                                <div className="bg-surface-container-lowest rounded-2xl p-6 shadow-[0_8px_24px_rgba(25,27,34,0.06)] space-y-5">
                                    {/* Username */}
                                    <div>
                                        <label
                                            className="block font-label text-xs font-medium text-on-surface-variant mb-1 ml-1"
                                            htmlFor="username"
                                        >
                                            ユーザー名
                                        </label>
                                        <div className="relative">
                                            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-outline">
                                                <span className="material-symbols-outlined text-[20px]">
                                                    alternate_email
                                                </span>
                                            </div>
                                            <input
                                                id="username"
                                                type="text"
                                                className="w-full bg-surface-container-highest border-0 rounded-xl py-3 pl-10 pr-4 text-on-surface font-body text-base placeholder-outline-variant focus:ring-0 transition-shadow"
                                                {...register("username", {
                                                    required: "ユーザー名を入力してください",
                                                })}
                                            />
                                        </div>
                                        {errors.username && (
                                            <p className="mt-1 ml-1 text-xs text-error font-label">
                                                {errors.username.message}
                                            </p>
                                        )}
                                    </div>

                                    <div className="h-px bg-surface-container-high w-full" />

                                    {/* Password Section */}
                                    <div className="space-y-4">
                                        <h4 className="font-headline text-base font-semibold text-primary flex items-center gap-2">
                                            <span className="material-symbols-outlined text-[20px]">lock</span>
                                            パスワードの変更
                                        </h4>

                                        {/* Current Password */}
                                        <div>
                                            <label
                                                className="block font-label text-xs font-medium text-on-surface-variant mb-1 ml-1"
                                                htmlFor="currentPassword"
                                            >
                                                現在のパスワード
                                            </label>
                                            <input
                                                id="currentPassword"
                                                type="password"
                                                placeholder="••••••••"
                                                className="w-full bg-surface-container-highest border-0 rounded-xl py-3 px-4 text-on-surface font-body text-base placeholder-outline-variant focus:ring-0 transition-shadow"
                                                {...register("currentPassword")}
                                            />
                                            {errors.currentPassword && (
                                                <p className="mt-1 ml-1 text-xs text-error font-label">
                                                    {errors.currentPassword.message}
                                                </p>
                                            )}
                                        </div>

                                        {/* New Password */}
                                        <div>
                                            <label
                                                className="block font-label text-xs font-medium text-on-surface-variant mb-1 ml-1"
                                                htmlFor="newPassword"
                                            >
                                                新しいパスワード
                                            </label>
                                            <input
                                                id="newPassword"
                                                type="password"
                                                placeholder="新しいパスワードを入力"
                                                className="w-full bg-surface-container-highest border-0 rounded-xl py-3 px-4 text-on-surface font-body text-base placeholder-outline-variant focus:ring-0 transition-shadow"
                                                {...register("newPassword")}
                                            />
                                            {errors.newPassword && (
                                                <p className="mt-1 ml-1 text-xs text-error font-label">
                                                    {errors.newPassword.message}
                                                </p>
                                            )}
                                        </div>

                                        {/* Confirm Password */}
                                        <div>
                                            <label
                                                className="block font-label text-xs font-medium text-on-surface-variant mb-1 ml-1"
                                                htmlFor="confirmPassword"
                                            >
                                                新しいパスワード（再入力）
                                            </label>
                                            <input
                                                id="confirmPassword"
                                                type="password"
                                                placeholder="もう一度入力してください"
                                                className={`w-full bg-surface-container-highest border-0 rounded-xl py-3 px-4 text-on-surface font-body text-base placeholder-outline-variant focus:ring-0 transition-shadow ${confirmPassword &&
                                                        newPassword !== confirmPassword
                                                        ? "ring-2 ring-error"
                                                        : ""
                                                    }`}
                                                {...register("confirmPassword")}
                                            />
                                            {errors.confirmPassword && (
                                                <p className="mt-1 ml-1 text-xs text-error font-label">
                                                    {errors.confirmPassword.message}
                                                </p>
                                            )}
                                            {!errors.confirmPassword &&
                                                confirmPassword &&
                                                newPassword !== confirmPassword && (
                                                    <p className="mt-1 ml-1 text-xs text-error font-label">
                                                        新しいパスワードが一致しません
                                                    </p>
                                                )}
                                        </div>
                                    </div>
                                </div>
                            </section>

                            {/* Actions */}
                            <div className="flex flex-col sm:flex-row gap-4 pt-6 pb-8">
                                <button
                                    type="submit"
                                    disabled={saving || (!!confirmPassword && newPassword !== confirmPassword)}
                                    className="w-full sm:w-auto flex-1 bg-gradient-to-br from-primary to-primary-container text-on-primary py-4 px-6 rounded-xl font-label font-medium text-sm tracking-wide shadow-[0_8px_24px_rgba(25,27,34,0.06)] hover:opacity-90 transition-opacity flex justify-center items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
                                >
                                    {saving ? (
                                        <span className="material-symbols-outlined text-[20px] animate-spin">
                                            progress_activity
                                        </span>
                                    ) : (
                                        <span className="material-symbols-outlined text-[20px]">save</span>
                                    )}
                                    保存
                                </button>
                                <button
                                    type="button"
                                    onClick={handleCancel}
                                    disabled={saving}
                                    className="w-full sm:w-auto bg-transparent text-primary py-4 px-6 rounded-xl font-label font-medium text-sm hover:bg-surface-container-highest/50 transition-colors flex justify-center items-center disabled:opacity-50"
                                >
                                    キャンセル
                                </button>
                            </div>
                        </form>
                    </>
                )}
            </main>

            <StudentBottomNav />
        </div>
    )
}
