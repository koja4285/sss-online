import { useEffect, useState } from "react"
import { Link } from "@tanstack/react-router"
import { jwtDecode } from "jwt-decode"
import { apiClient } from "../../api/apiClient"
import { fetchRecentUserLectureActivities } from "../../api/adminUserApi"
import { User, Role } from "../../types/user"
import { Course } from "../../types/courses"
import { AdminUserLectureActivity } from "../../types/lectures"

function getRealName(): string {
    const token = localStorage.getItem("accessToken")
    if (!token) return ""
    try {
        const decoded = jwtDecode<{ real_name?: string; sub?: string }>(token)
        return decoded.real_name ?? decoded.sub ?? ""
    } catch {
        return ""
    }
}

export default function AdminDashboard() {
    const [students, setStudents] = useState<User[]>([])
    const [courses, setCourses] = useState<Course[]>([])
    const [recentActivities, setRecentActivities] = useState<AdminUserLectureActivity[]>([])
    const [loading, setLoading] = useState(true)
    const realName = getRealName()

    useEffect(() => {
        const fetchData = async () => {
            try {
                const [usersRes, coursesRes, recentActivitiesRes] = await Promise.all([
                    apiClient.get<User[]>("/admin/users"),
                    apiClient.get<Course[]>("/admin/courses"),
                    fetchRecentUserLectureActivities(5),
                ])
                setStudents(usersRes.data.filter((u) => u.role === Role.student))
                setCourses(coursesRes.data)
                setRecentActivities(recentActivitiesRes)
            } catch (error) {
                console.error("ダッシュボードデータの取得に失敗しました:", error)
            } finally {
                setLoading(false)
            }
        }
        fetchData()
    }, [])

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <span className="material-symbols-outlined text-4xl text-outline animate-spin">progress_activity</span>
            </div>
        )
    }

    return (
        <>
            {/* Welcome Header */}
            <header className="mb-10 max-w-5xl">
                <h1 className="text-4xl font-headline font-extrabold tracking-tight text-primary mb-2">
                    おかえりなさい、{realName}
                </h1>
                <p className="text-on-surface-variant max-w-2xl">
                    ダッシュボードから学生やコースの管理状況を確認できます。
                </p>
            </header>

            {/* Bento Grid Layout */}
            <div className="grid grid-cols-12 gap-6 max-w-7xl">
                {/* Stat Card: Total Students */}
                <div className="col-span-12 md:col-span-4 bg-surface-container-lowest p-6 rounded-2xl ambient-shadow flex flex-col justify-between">
                    <div>
                        <span className="material-symbols-outlined text-secondary mb-4 p-2 bg-secondary-fixed rounded-lg">
                            group
                        </span>
                        <h3 className="font-label text-xs font-semibold text-outline tracking-wider uppercase">
                            総学生数
                        </h3>
                        <p className="text-4xl font-headline font-black text-primary mt-1">
                            {students.length.toLocaleString()}
                        </p>
                    </div>
                    <div className="mt-4 text-xs text-outline font-medium">
                        登録済み学生数
                    </div>
                </div>

                {/* Stat Card: Courses */}
                <div className="col-span-12 md:col-span-4 bg-surface-container-lowest p-6 rounded-2xl ambient-shadow flex flex-col justify-between">
                    <div>
                        <span className="material-symbols-outlined text-tertiary mb-4 p-2 bg-tertiary-fixed rounded-lg">
                            menu_book
                        </span>
                        <h3 className="font-label text-xs font-semibold text-outline tracking-wider uppercase">
                            作成済みコース
                        </h3>
                        <p className="text-4xl font-headline font-black text-primary mt-1">
                            {courses.length}
                        </p>
                    </div>
                    <div className="mt-4 text-xs text-outline font-medium">
                        公開済みコース数
                    </div>
                </div>

                {/* Stat Card: Average Rating — needs backend support */}
                <div className="col-span-12 md:col-span-4 bg-surface-container-lowest p-6 rounded-2xl ambient-shadow flex flex-col justify-between">
                    <div>
                        <span className="material-symbols-outlined text-secondary mb-4 p-2 bg-secondary-fixed rounded-lg">
                            star
                        </span>
                        <h3 className="font-label text-xs font-semibold text-outline tracking-wider uppercase">
                            平均コース評価
                        </h3>
                        <p className="text-4xl font-headline font-black text-outline/40 mt-1">—</p>
                    </div>
                    <div className="mt-4 text-xs text-outline font-medium">
                        評価機能は準備中です
                    </div>
                </div>

                {/* Course Progress Chart — needs backend support */}
                <div className="col-span-12 lg:col-span-8 bg-surface-container-low p-8 rounded-3xl relative overflow-hidden">
                    <div className="relative z-10">
                        <h2 className="text-xl font-headline font-bold text-primary mb-6">
                            コース進捗状況の概要
                        </h2>
                        <div className="flex items-center justify-center h-48 mt-8">
                            <div className="text-center text-outline">
                                <span className="material-symbols-outlined text-4xl mb-2 block">bar_chart</span>
                                <p className="text-sm">進捗データは準備中です</p>
                            </div>
                        </div>
                    </div>
                    {/* Decorative circle */}
                    <div className="absolute top-0 right-0 p-8">
                        <div className="w-32 h-32 rounded-full border-[20px] border-secondary/5 -mr-16 -mt-16" />
                    </div>
                </div>

                {/* Quick Actions */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    <h2 className="text-sm font-label font-bold text-outline tracking-widest uppercase px-2">
                        クイックアクション
                    </h2>
                    <Link
                        to="/admin/user/add"
                        className="w-full flex items-center justify-between p-5 bg-white rounded-2xl shadow-sm hover:translate-x-1 transition-transform group"
                    >
                        <div className="flex items-center gap-4">
                            <span className="material-symbols-outlined text-primary-container">add_circle</span>
                            <span className="font-body font-medium">新規学生を追加</span>
                        </div>
                        <span className="material-symbols-outlined text-outline opacity-0 group-hover:opacity-100 transition-opacity">
                            chevron_right
                        </span>
                    </Link>
                    <Link
                        to="/admin/courses"
                        className="w-full flex items-center justify-between p-5 bg-white rounded-2xl shadow-sm hover:translate-x-1 transition-transform group"
                    >
                        <div className="flex items-center gap-4">
                            <span className="material-symbols-outlined text-primary-container">video_call</span>
                            <span className="font-body font-medium">講義の管理</span>
                        </div>
                        <span className="material-symbols-outlined text-outline opacity-0 group-hover:opacity-100 transition-opacity">
                            chevron_right
                        </span>
                    </Link>
                    <button
                        className="w-full flex items-center justify-between p-5 bg-white rounded-2xl shadow-sm hover:translate-x-1 transition-transform group cursor-default opacity-60"
                        disabled
                    >
                        <div className="flex items-center gap-4">
                            <span className="material-symbols-outlined text-primary-container">assessment</span>
                            <span className="font-body font-medium">レポートの書き出し</span>
                        </div>
                        <span className="material-symbols-outlined text-outline opacity-0 group-hover:opacity-100 transition-opacity">
                            chevron_right
                        </span>
                    </button>
                </div>

                {/* Recent Student Activity Table */}
                <div className="col-span-12 bg-white rounded-3xl p-8 ambient-shadow">
                    <div className="flex justify-between items-center mb-8">
                        <h2 className="text-2xl font-headline font-bold text-primary">
                            最近の学生のアクティビティ
                        </h2>
                        <Link
                            to="/admin/users"
                            className="text-secondary font-semibold flex items-center gap-1 hover:underline"
                        >
                            すべてのアクティビティを表示
                            <span className="material-symbols-outlined text-sm">open_in_new</span>
                        </Link>
                    </div>
                    <div className="overflow-x-auto">
                        <table className="w-full text-left">
                            <thead>
                                <tr className="border-b border-surface-container-high">
                                    <th className="pb-4 font-label text-xs text-outline uppercase tracking-wider">
                                        学生名
                                    </th>
                                    <th className="pb-4 font-label text-xs text-outline uppercase tracking-wider">
                                        コース
                                    </th>
                                    <th className="pb-4 font-label text-xs text-outline uppercase tracking-wider">
                                        講義
                                    </th>
                                    <th className="pb-4 font-label text-xs text-outline uppercase tracking-wider">
                                        ステータス
                                    </th>
                                    <th className="pb-4 font-label text-xs text-outline uppercase tracking-wider">

                                    </th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-surface-container-low">
                                {recentActivities.length === 0 ? (
                                    <tr>
                                        <td colSpan={5} className="py-8 text-center text-outline">
                                            最近のアクティビティがありません
                                        </td>
                                    </tr>
                                ) : (
                                    recentActivities.map((activity, idx) => {
                                        const bgColors = [
                                            "bg-primary-fixed",
                                            "bg-secondary-fixed",
                                            "bg-tertiary-fixed",
                                            "bg-red-500",
                                            "bg-green-500",
                                            "bg-blue-500",
                                            "bg-yellow-500",
                                            "bg-purple-500",
                                            "bg-pink-500",
                                        ]
                                        const statusLabel = activity.status === "COMPLETED" ? "完了" : "学習中"
                                        const statusClassName =
                                            activity.status === "COMPLETED"
                                                ? "bg-tertiary-container/40 text-tertiary"
                                                : "bg-primary-container/30 text-primary"
                                        const when = new Date(activity.when).toLocaleString("ja-JP", {
                                            year: "numeric",
                                            month: "2-digit",
                                            day: "2-digit",
                                            hour: "2-digit",
                                            minute: "2-digit",
                                        })

                                        return (
                                            <tr key={`${activity.userKey ?? "unknown"}-${activity.lectureKey ?? idx}-${activity.when}`}>
                                                <td className="py-5 flex items-center gap-3">
                                                    <div
                                                        className={`w-8 h-8 rounded-full ${bgColors[activity.studentName.charCodeAt(0) % bgColors.length]} flex items-center justify-center text-xs font-bold text-primary`}
                                                    >
                                                        {activity.studentName.charAt(0)}
                                                    </div>
                                                    <span className="font-medium text-on-surface">
                                                        {activity.studentName}
                                                    </span>
                                                </td>
                                                <td className="py-5 text-sm text-on-surface">
                                                    {activity.courseTitle}
                                                </td>
                                                <td className="py-5 text-sm text-on-surface">
                                                    {activity.lectureTitle}
                                                </td>
                                                <td className="py-5">
                                                    <span
                                                        className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-semibold ${statusClassName}`}
                                                    >
                                                        {statusLabel}
                                                    </span>
                                                </td>
                                                <td className="py-5 text-sm text-outline">
                                                    {when}
                                                </td>
                                            </tr>
                                        )
                                    })
                                )}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>

            {/* Floating Action Button */}
            <Link
                to="/admin/courses/add"
                className="fixed bottom-8 right-8 w-14 h-14 bg-primary text-white rounded-full flex items-center justify-center shadow-[0_8px_24px_rgba(25,27,34,0.15)] hover:scale-110 transition-transform z-50"
            >
                <span className="material-symbols-outlined">add</span>
            </Link>
        </>
    )
}
