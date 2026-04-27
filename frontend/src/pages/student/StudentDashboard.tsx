import { useEffect, useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { fetchMe } from "../../api/userApi"
import { fetchStudentCourses } from "../../api/studentCourseApi"
import { fetchInProgressLectures, fetchStudentLectures } from "../../api/studentLectureApi"
import type { User } from "../../types/user"
import type { Course } from "../../types/courses"
import type { StudentLectureResponse } from "../../types/lectures"
import StudentBottomNav from "../../components/student/StudentBottomNav"

export default function StudentDashboard() {
    const navigate = useNavigate()
    const [user, setUser] = useState<User | null>(null)
    const [courses, setCourses] = useState<Course[]>([])
    const [inProgressLectures, setInProgressLectures] = useState<StudentLectureResponse[]>([])
    const [courseProgressMap, setCourseProgressMap] = useState<Record<string, number>>({})
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const load = async () => {
            try {
                const [userData, courseData, inProgressData] = await Promise.all([
                    fetchMe(),
                    fetchStudentCourses(),
                    fetchInProgressLectures(),
                ])

                const progressResults = await Promise.allSettled(
                    courseData.map((course) => fetchStudentLectures(course.courseKey)),
                )
                const nextProgressMap: Record<string, number> = {}
                progressResults.forEach((result, index) => {
                    if (result.status === "fulfilled") {
                        nextProgressMap[courseData[index].courseKey] = result.value.progressPercentage
                    }
                })

                setUser(userData)
                setCourses(courseData)
                setInProgressLectures(inProgressData)
                setCourseProgressMap(nextProgressMap)
            } catch {
                // 401 is handled by apiClient interceptor (redirects to login)
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [])

    const realName = user?.realName ?? ""
    const courseTitleMap = new Map(courses.map((course) => [course.courseKey, course.title]))
    const inProgressCourseKeys = new Set(inProgressLectures.map((lecture) => lecture.courseKey))

    const getCourseStatusLabel = (progressPercentage: number, courseKey: string) => {
        if (progressPercentage >= 100) return "完了"
        if (inProgressCourseKeys.has(courseKey) || progressPercentage > 0) return "進行中"
        return "未着手"
    }

    return (
        <div className="flex flex-col gap-12 pb-20 md:pb-0">
            {loading ? (
                <div className="flex items-center justify-center py-24 text-outline">
                    <span className="material-symbols-outlined text-4xl animate-spin">progress_activity</span>
                </div>
            ) : (
                <>
                    {/* Hero / Quick Resume Section */}
                    <section className="flex flex-col gap-4">
                        <div className="flex flex-col gap-4">
                            <span className="text-primary font-bold font-label tracking-widest text-xs uppercase">
                                おかえりなさい、{realName}
                            </span>
                            <h1 className="text-4xl md:text-5xl font-headline font-extrabold tracking-tight text-on-surface">
                                <span className="text-primary-container">学びの旅</span>を続けましょう。
                            </h1>
                            <p className="text-lg text-on-surface-variant max-w-2xl leading-relaxed font-body">
                                コースに登録して、新しい知識を習得しましょう。
                            </p>
                        </div>
                    </section>

                    <section className="bg-surface-container-low p-6 rounded-2xl">
                        <div className="mb-4">
                            <h3 className="text-lg font-headline font-bold text-on-surface mb-4 flex items-center gap-2">
                                <span className="material-symbols-outlined text-primary">history</span>
                                学習中の講義
                            </h3>
                            <p className="text-sm text-on-surface-variant font-body">
                                途中まで学習した講義です。タップして続きを再開できます。
                            </p>
                        </div>
                        <div>
                            {inProgressLectures.length === 0 ? (
                                <div className="flex items-center justify-center py-8 text-outline">
                                    <div className="text-center">
                                        <span className="material-symbols-outlined text-3xl mb-2 block">inbox</span>
                                        <p className="text-sm font-body">進行中の講義はありません</p>
                                    </div>
                                </div>
                            ) : (
                                <div className="space-y-2">
                                    {inProgressLectures.map((lecture) => (
                                        <button
                                            key={lecture.lectureKey}
                                            type="button"
                                            className="w-full bg-surface-container-high/40 rounded-xl px-4 py-3 text-left hover:bg-surface-container-high transition-colors"
                                            onClick={() =>
                                                navigate({
                                                    to: "/student/course/$courseKey/$lectureKey",
                                                    params: {
                                                        courseKey: lecture.courseKey,
                                                        lectureKey: lecture.lectureKey,
                                                    },
                                                })
                                            }
                                        >
                                            <p className="text-[11px] font-label font-bold text-on-surface-variant/70 uppercase tracking-widest">
                                                {courseTitleMap.get(lecture.courseKey) ?? "コース情報"}
                                            </p>
                                            <div className="flex items-center justify-between gap-3 mt-0.5">
                                                <p className="text-sm font-body font-semibold text-on-surface truncate">{lecture.title}</p>
                                                <span className="text-xs font-label font-bold text-primary whitespace-nowrap flex items-center gap-1">
                                                    再開する
                                                    <span className="material-symbols-outlined text-base">arrow_forward</span>
                                                </span>
                                            </div>
                                        </button>
                                    ))}
                                </div>
                            )}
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
                                    (() => {
                                        const progressPercentage = courseProgressMap[course.courseKey] ?? 0
                                        const statusLabel = getCourseStatusLabel(progressPercentage, course.courseKey)
                                        const progressBarClass = progressPercentage >= 100 ? "bg-secondary-container" : "bg-secondary"

                                        return (
                                            <button
                                                key={course.courseKey}
                                                type="button"
                                                className="bg-surface-container-lowest rounded-xl overflow-hidden shadow-[0px_8px_24px_rgba(25,27,34,0.06)] border border-outline-variant/15 text-left transition-transform duration-300 hover:scale-[1.01] group"
                                                onClick={() =>
                                                    navigate({
                                                        to: "/student/course/$courseKey",
                                                        params: { courseKey: course.courseKey },
                                                    })
                                                }
                                            >
                                                <div className="h-36 w-full relative bg-gradient-to-br from-primary-container/15 to-secondary-fixed/20 flex items-center justify-center">
                                                    <div className="absolute top-3 left-3 bg-surface/90 backdrop-blur-md px-3 py-1 rounded-full border border-outline-variant/20">
                                                        <span className="font-label text-[10px] font-bold text-primary tracking-wider uppercase">
                                                            {statusLabel}
                                                        </span>
                                                    </div>
                                                    <span className="material-symbols-outlined text-5xl text-primary/70">
                                                        auto_stories
                                                    </span>
                                                </div>
                                                <div className="p-5 bg-surface-container-low">
                                                    <h3 className="text-lg font-headline font-bold text-on-surface mb-2 line-clamp-2 leading-tight">
                                                        {course.title}
                                                    </h3>
                                                    {course.description && (
                                                        <p className="text-sm text-on-surface-variant font-body line-clamp-2 mb-5">
                                                            {course.description}
                                                        </p>
                                                    )}
                                                    <div className="mt-auto">
                                                        <div className="flex justify-between items-center mb-2">
                                                            <span className="font-label text-xs text-on-surface-variant">進捗</span>
                                                            <span className="font-label text-xs font-semibold text-secondary">
                                                                {progressPercentage}%
                                                            </span>
                                                        </div>
                                                        <div className="w-full h-2 bg-secondary-fixed rounded-full overflow-hidden">
                                                            <div
                                                                className={`h-full rounded-full ${progressBarClass}`}
                                                                style={{ width: `${progressPercentage}%` }}
                                                            />
                                                        </div>
                                                        <div className="flex items-center justify-between mt-3 text-xs text-on-surface-variant">
                                                            <span>{course.lectureCount} レッスン</span>
                                                            <span className="font-label font-semibold text-primary flex items-center gap-1">
                                                                詳細を見る
                                                                <span className="material-symbols-outlined text-base">arrow_forward</span>
                                                            </span>
                                                        </div>
                                                    </div>
                                                </div>
                                            </button>
                                        )
                                    })()
                                ))}
                            </div>
                        )}
                    </section>

                </>
            )}
            <StudentBottomNav />
        </div>
    )
}
