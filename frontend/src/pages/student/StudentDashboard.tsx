import { useEffect, useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { fetchMe } from "../../api/userApi"
import { fetchStudentCourses } from "../../api/studentCourseApi"
import type { User } from "../../types/user"
import type { Course } from "../../types/courses"
import StudentBottomNav from "../../components/student/StudentBottomNav"

export default function StudentDashboard() {
    const navigate = useNavigate()
    const [user, setUser] = useState<User | null>(null)
    const [courses, setCourses] = useState<Course[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const load = async () => {
            try {
                const [userData, courseData] = await Promise.all([
                    fetchMe(),
                    fetchStudentCourses(),
                ])
                setUser(userData)
                setCourses(courseData)
            } catch {
                // 401 is handled by apiClient interceptor (redirects to login)
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [])

    const realName = user?.realName ?? ""

    return (
        <div className="flex flex-col gap-12 pb-20 md:pb-0">
            {loading ? (
                <div className="flex items-center justify-center py-24 text-outline">
                    <span className="material-symbols-outlined text-4xl animate-spin">progress_activity</span>
                </div>
            ) : (
                <>
                    {/* Hero / Quick Resume Section */}
                    <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
                        <div className="lg:col-span-7 flex flex-col gap-4">
                            <span className="text-primary font-bold font-label tracking-widest text-xs uppercase">
                                おかえりなさい、{realName}
                            </span>
                            <h1 className="text-4xl md:text-5xl font-headline font-extrabold tracking-tight text-on-surface">
                                <span className="text-primary-container">学びの旅</span>を続けましょう。
                            </h1>
                            <p className="text-lg text-on-surface-variant max-w-2xl leading-relaxed font-body">
                                コースに登録して、新しい知識を習得しましょう。
                            </p>
                            <div className="flex items-center gap-4 mt-2">
                                <button
                                    className="bg-surface-container-high text-primary px-6 py-4 rounded-xl font-semibold hover:bg-surface-container-highest transition-colors cursor-default opacity-60"
                                    disabled
                                >
                                    コース一覧を見る
                                </button>
                            </div>
                        </div>
                        <div className="lg:col-span-5 relative group">
                            <div className="absolute -inset-4 bg-secondary-fixed/30 rounded-[2rem] -rotate-2 group-hover:rotate-0 transition-transform duration-500" />
                            <div className="relative aspect-video rounded-2xl overflow-hidden ambient-shadow bg-surface-container-low flex items-center justify-center">
                                <div className="text-center text-outline">
                                    <span className="material-symbols-outlined text-5xl mb-2 block">play_circle</span>
                                    <p className="text-sm font-body">受講中のレッスンはありません</p>
                                </div>
                            </div>
                        </div>
                    </section>

                    {/* Bento Stats & Activity Grid */}
                    <section className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-4 gap-6">
                        {/* Learning Streak — needs backend support */}
                        <div className="bg-surface-container-low p-6 rounded-2xl flex flex-col justify-between">
                            <div className="flex justify-between items-start">
                                <div className="w-12 h-12 rounded-xl bg-tertiary-container flex items-center justify-center text-on-tertiary-container">
                                    <span className="material-symbols-outlined">local_fire_department</span>
                                </div>
                                <span className="text-on-surface-variant font-medium text-sm">—</span>
                            </div>
                            <div className="mt-4">
                                <h4 className="text-3xl font-headline font-extrabold text-outline/40">—</h4>
                                <p className="text-on-surface-variant text-sm font-medium">連続学習日数</p>
                            </div>
                        </div>

                        {/* Recent Activity Feed — needs backend support */}
                        <div className="md:col-span-2 bg-surface-container-low p-6 rounded-2xl">
                            <h3 className="text-lg font-headline font-bold text-on-surface mb-4 flex items-center gap-2">
                                <span className="material-symbols-outlined text-primary">history</span>
                                最近のアクティビティ
                            </h3>
                            <div className="flex items-center justify-center py-8 text-outline">
                                <div className="text-center">
                                    <span className="material-symbols-outlined text-3xl mb-2 block">inbox</span>
                                    <p className="text-sm font-body">アクティビティはまだありません</p>
                                </div>
                            </div>
                        </div>

                        {/* Progress Summary — needs backend support */}
                        <div className="bg-primary-container p-6 rounded-2xl text-white flex flex-col justify-between">
                            <h3 className="text-sm font-headline font-bold uppercase tracking-widest text-on-primary-container">
                                全体の進捗
                            </h3>
                            <div className="relative w-32 h-32 mx-auto mt-4">
                                <svg className="w-full h-full" viewBox="0 0 36 36">
                                    <path
                                        className="stroke-on-primary-fixed-variant"
                                        d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                                        fill="none"
                                        strokeWidth="4"
                                    />
                                    <path
                                        className="stroke-white"
                                        d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                                        fill="none"
                                        strokeDasharray="0, 100"
                                        strokeLinecap="round"
                                        strokeWidth="4"
                                    />
                                </svg>
                                <div className="absolute inset-0 flex flex-col items-center justify-center">
                                    <span className="text-2xl font-black">0%</span>
                                </div>
                            </div>
                            <p className="text-center text-xs mt-4 font-medium opacity-80">コース未登録</p>
                        </div>
                    </section>

                    {/* Enrolled Courses */}
                    <section>
                        <div className="flex justify-between items-end mb-8">
                            <div>
                                <h2 className="text-2xl font-headline font-extrabold text-on-surface">受講中のコース</h2>
                                <p className="text-on-surface-variant font-body">登録したコースがここに表示されます。</p>
                            </div>
                        </div>
                        {courses.length === 0 ? (
                            <div className="flex items-center justify-center py-16 bg-surface-container-low rounded-2xl">
                                <div className="text-center text-outline">
                                    <span className="material-symbols-outlined text-5xl mb-3 block">school</span>
                                    <p className="text-lg font-headline font-bold text-on-surface mb-1">コースが登録されていません</p>
                                    <p className="text-sm font-body">コース一覧から受講するコースを選択できます。</p>
                                </div>
                            </div>
                        ) : (
                            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                                {courses.map((course) => (
                                    <button
                                        key={course.courseKey}
                                        type="button"
                                        className="bg-surface-container-low p-6 rounded-2xl text-left hover:bg-surface-container transition-colors group"
                                        onClick={() =>
                                            navigate({
                                                to: "/student/course/$courseKey",
                                                params: { courseKey: course.courseKey },
                                            })
                                        }
                                    >
                                        <div className="flex items-start justify-between mb-3">
                                            <div className="w-10 h-10 rounded-xl bg-primary-container flex items-center justify-center text-on-primary-container">
                                                <span className="material-symbols-outlined">menu_book</span>
                                            </div>
                                            <span className="material-symbols-outlined text-outline group-hover:text-primary transition-colors">
                                                arrow_forward
                                            </span>
                                        </div>
                                        <h3 className="text-lg font-headline font-bold text-on-surface mb-1 line-clamp-2">
                                            {course.title}
                                        </h3>
                                        {course.description && (
                                            <p className="text-sm text-on-surface-variant font-body line-clamp-2 mb-4">
                                                {course.description}
                                            </p>
                                        )}
                                        <div className="flex items-center gap-4 text-xs text-on-surface-variant font-medium">
                                            <span className="flex items-center gap-1">
                                                <span className="material-symbols-outlined text-base">video_library</span>
                                                {course.lectureCount} レッスン
                                            </span>
                                            <span className="flex items-center gap-1">
                                                <span className="material-symbols-outlined text-base">group</span>
                                                {course.userCount} 人
                                            </span>
                                        </div>
                                    </button>
                                ))}
                            </div>
                        )}
                    </section>

                    {/* Recommended Courses — needs recommendation engine */}
                    <section className="bg-surface-container-low rounded-[2rem] p-8 md:p-12 overflow-hidden relative">
                        <div className="flex justify-between items-center mb-8 relative z-10">
                            <div>
                                <h2 className="text-2xl font-headline font-extrabold text-on-surface">あなたへのおすすめ</h2>
                                <p className="text-on-surface-variant font-body">おすすめ機能は準備中です。</p>
                            </div>
                        </div>
                        <div className="flex items-center justify-center py-8 relative z-10 text-outline">
                            <div className="text-center">
                                <span className="material-symbols-outlined text-4xl mb-2 block">auto_awesome</span>
                                <p className="text-sm font-body">おすすめコースは準備中です</p>
                            </div>
                        </div>
                        {/* Decorative Element */}
                        <div className="absolute -bottom-12 -right-12 w-64 h-64 bg-secondary-container/10 rounded-full blur-3xl" />
                    </section>
                </>
            )}
            <StudentBottomNav />
        </div>
    )
}
