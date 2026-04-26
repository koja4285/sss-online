import { useEffect, useState } from "react"
import { useNavigate } from "@tanstack/react-router"
import { fetchStudentCourses } from "../../api/studentCourseApi"
import type { Course } from "../../types/courses"
import StudentBottomNav from "../../components/student/StudentBottomNav"

export default function StudentCourses() {
    const navigate = useNavigate()
    const [courses, setCourses] = useState<Course[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const load = async () => {
            try {
                const data = await fetchStudentCourses()
                setCourses(data)
            } catch {
                // 401 handled by apiClient interceptor
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [])

    return (
        <div className="flex flex-col gap-8 pb-28">
            {/* Header Section */}
            <section className="flex flex-col gap-2">
                <h1 className="font-headline font-extrabold text-[2rem] tracking-tight text-primary">
                    マイコース
                </h1>
                <p className="font-body text-on-surface-variant text-sm">
                    あなたの知的な旅。学習の進捗を確認し、探求を続けましょう。
                </p>
            </section>

            {/* Course List */}
            {loading ? (
                <div className="flex items-center justify-center py-24 text-outline">
                    <span className="material-symbols-outlined text-4xl animate-spin">
                        progress_activity
                    </span>
                </div>
            ) : courses.length === 0 ? (
                <div className="flex items-center justify-center py-20 bg-surface-container-low rounded-2xl">
                    <div className="text-center text-outline">
                        <span className="material-symbols-outlined text-5xl mb-3 block">school</span>
                        <p className="text-lg font-headline font-bold text-on-surface mb-1">
                            コースが登録されていません
                        </p>
                        <p className="text-sm font-body">管理者にコース登録を依頼してください。</p>
                    </div>
                </div>
            ) : (
                <div className="flex flex-col gap-6">
                    {courses.map((course) => (
                        <article
                            key={course.courseKey}
                            className="bg-surface-container-lowest rounded-xl overflow-hidden shadow-[0px_8px_24px_rgba(25,27,34,0.06)] border border-outline-variant/15 flex flex-col cursor-pointer transition-transform duration-300 hover:scale-[1.01] active:scale-[0.99]"
                            onClick={() =>
                                navigate({
                                    to: "/student/course/$courseKey",
                                    params: { courseKey: course.courseKey },
                                })
                            }
                        >
                            {/* Thumbnail placeholder */}
                            <div className="h-40 w-full bg-surface-container-high flex items-center justify-center relative">
                                <span className="material-symbols-outlined text-5xl text-outline/40">
                                    menu_book
                                </span>
                            </div>

                            {/* Card Body */}
                            <div className="p-5 flex flex-col gap-3 bg-surface-container-low">
                                <h3 className="font-headline font-bold text-lg text-on-surface leading-tight">
                                    {course.title}
                                </h3>
                                {course.description && (
                                    <p className="font-body text-sm text-on-surface-variant line-clamp-2">
                                        {course.description}
                                    </p>
                                )}

                                {/* Meta */}
                                <div className="flex items-center gap-4 text-xs text-on-surface-variant font-label font-medium mt-1">
                                    <span className="flex items-center gap-1">
                                        <span className="material-symbols-outlined text-base">
                                            video_library
                                        </span>
                                        {course.lectureCount} レッスン
                                    </span>
                                </div>
                            </div>
                        </article>
                    ))}
                </div>
            )}

            <StudentBottomNav />
        </div>
    )
}
