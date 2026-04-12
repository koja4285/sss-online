import { useEffect, useState } from "react"
import { useParams, useNavigate } from "@tanstack/react-router"
import { fetchStudentCourses } from "../../api/studentCourseApi"
import { fetchStudentLectures } from "../../api/studentLectureApi"
import type { Course } from "../../types/courses"
import type { Lecture, LectureKind } from "../../types/lectures"

function lectureIcon(kind?: LectureKind) {
    switch (kind) {
        case 2: // Document
            return "description"
        default: // Video or undefined
            return "videocam"
    }
}

export default function StudentCourse() {
    const { courseKey } = useParams({ strict: false }) as { courseKey: string }
    const navigate = useNavigate()
    const [course, setCourse] = useState<Course | null>(null)
    const [lectures, setLectures] = useState<Lecture[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const load = async () => {
            try {
                const [courses, lectureData] = await Promise.all([
                    fetchStudentCourses(),
                    fetchStudentLectures(courseKey),
                ])
                setCourse(courses.find((c) => c.courseKey === courseKey) ?? null)
                setLectures(lectureData)
            } catch {
                // 401 handled by interceptor
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [courseKey])

    if (loading) {
        return (
            <div className="flex items-center justify-center py-24 text-outline">
                <span className="material-symbols-outlined text-4xl animate-spin">progress_activity</span>
            </div>
        )
    }

    return (
        <div className="w-full">
            {/* Top App Bar */}
            <header className="fixed top-0 w-full z-50 bg-background/80 backdrop-blur-md flex items-center justify-between px-6 h-16">
                <div className="flex items-center gap-4">
                    <button
                        className="text-primary flex items-center justify-center w-10 h-10 rounded-full hover:bg-surface-container-high/50 active:scale-95 transition-all"
                        onClick={() => navigate({ to: "/student/dashboard" })}
                    >
                        <span className="material-symbols-outlined">arrow_back</span>
                    </button>
                    <h1 className="font-headline font-bold tracking-tight text-primary text-xl">コース概要</h1>
                </div>
                <button className="text-primary flex items-center justify-center w-10 h-10 rounded-full hover:bg-surface-container-high/50 active:scale-95 transition-all">
                    <span className="material-symbols-outlined">more_vert</span>
                </button>
            </header>

            <main className="pt-20 pb-32 px-4 md:max-w-2xl md:mx-auto">
                {/* Course Hero Section */}
                <section className="relative overflow-hidden rounded-3xl bg-surface-container-low p-6 mb-8">
                    <div className="absolute -top-12 -right-12 w-48 h-48 rounded-full bg-primary/5 blur-3xl" />
                    <div className="relative z-10">
                        <h2 className="font-headline text-2xl font-extrabold text-primary mb-2 leading-tight tracking-tight">
                            {course?.title ?? "コース"}
                        </h2>
                        {course?.description && (
                            <p className="text-sm text-on-surface-variant mb-4 leading-relaxed">
                                {course.description}
                            </p>
                        )}

                        {/* Progress Section — placeholder until backend supports progress */}
                        <div className="bg-surface-container-lowest rounded-2xl p-4 shadow-sm">
                            <div className="flex justify-between items-center mb-3">
                                <span className="text-xs font-label font-bold text-on-surface-variant uppercase tracking-widest">
                                    Progress
                                </span>
                                <span className="text-lg font-headline font-extrabold text-secondary">—</span>
                            </div>
                            <div className="w-full h-2 bg-secondary-fixed rounded-full overflow-hidden">
                                <div className="h-full bg-secondary transition-all duration-1000" style={{ width: "0%" }} />
                            </div>
                            <p className="mt-3 text-[11px] text-on-surface-variant/70 leading-relaxed">
                                {lectures.length > 0
                                    ? `全${lectures.length}レッスン`
                                    : "レッスンはまだありません"}
                            </p>
                        </div>
                    </div>
                </section>

                {/* Primary CTA */}
                {lectures.length > 0 && (
                    <div className="mb-10 px-2">
                        <button
                            className="w-full py-4 rounded-xl bg-gradient-to-br from-primary to-primary-container text-on-primary font-headline font-bold text-lg shadow-xl shadow-primary/10 transition-all active:scale-[0.98] flex items-center justify-center gap-3"
                            onClick={() =>
                                navigate({
                                    to: "/student/course/$courseKey/$lectureKey",
                                    params: { courseKey, lectureKey: lectures[0].lectureKey },
                                })
                            }
                        >
                            <span
                                className="material-symbols-outlined"
                                style={{ fontVariationSettings: "'FILL' 1" }}
                            >
                                play_arrow
                            </span>
                            学習を再開する
                        </button>
                    </div>
                )}

                {/* Lecture List */}
                <section>
                    <div className="flex items-center justify-between mb-6 px-2">
                        <h3 className="font-headline font-extrabold text-xl text-primary tracking-tight">カリキュラム</h3>
                        <span className="text-xs font-label font-medium text-on-surface-variant/60">
                            {lectures.length} レッスン
                        </span>
                    </div>

                    {lectures.length === 0 ? (
                        <div className="flex items-center justify-center py-12 text-outline">
                            <div className="text-center">
                                <span className="material-symbols-outlined text-4xl mb-2 block">playlist_play</span>
                                <p className="text-sm font-body">レッスンはまだありません</p>
                            </div>
                        </div>
                    ) : (
                        <div className="space-y-3">
                            {lectures.map((lecture, index) => (
                                <button
                                    key={lecture.lectureKey}
                                    type="button"
                                    className="w-full group bg-surface-container-lowest p-4 rounded-2xl flex items-center gap-4 transition-all hover:bg-surface-container-low text-left"
                                    onClick={() =>
                                        navigate({
                                            to: "/student/course/$courseKey/$lectureKey",
                                            params: { courseKey, lectureKey: lecture.lectureKey },
                                        })
                                    }
                                >
                                    <div className="w-10 h-10 rounded-full bg-surface-container-highest text-on-surface-variant flex items-center justify-center shrink-0">
                                        <span className="material-symbols-outlined">{lectureIcon(lecture.kind)}</span>
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <p className="text-[10px] font-label font-bold text-on-surface-variant/60 uppercase tracking-widest mb-0.5">
                                            Lesson {String(index + 1).padStart(2, "0")}
                                        </p>
                                        <h4 className="font-body font-semibold text-on-surface truncate">{lecture.title}</h4>
                                        <div className="flex items-center gap-2 mt-1">
                                            <span className="material-symbols-outlined text-[14px] text-on-surface-variant/40">
                                                {lectureIcon(lecture.kind)}
                                            </span>
                                            <span className="text-xs text-on-surface-variant/60">
                                                {lecture.kind === 2 ? "ドキュメント" : "動画"}
                                            </span>
                                        </div>
                                    </div>
                                </button>
                            ))}
                        </div>
                    )}
                </section>
            </main>

            {/* Bottom Nav Bar — mobile only */}
            <nav className="fixed bottom-0 left-0 w-full z-50 bg-background/80 backdrop-blur-md flex justify-around items-center px-4 pt-2 pb-6 rounded-t-2xl shadow-[0_-8px_24px_rgba(25,27,34,0.06)] md:hidden">
                <button
                    className="flex flex-col items-center justify-center bg-primary-container/10 text-primary rounded-xl px-4 py-1 active:scale-90 transition-transform"
                    onClick={() => navigate({ to: "/student/dashboard" })}
                >
                    <span className="material-symbols-outlined" style={{ fontVariationSettings: "'FILL' 1" }}>school</span>
                    <span className="font-label text-[10px] font-medium uppercase tracking-wider mt-1">Learn</span>
                </button>
                <button className="flex flex-col items-center justify-center text-outline hover:text-primary active:scale-90 transition-transform">
                    <span className="material-symbols-outlined">search</span>
                    <span className="font-label text-[10px] font-medium uppercase tracking-wider mt-1">Search</span>
                </button>
                <button
                    className="flex flex-col items-center justify-center text-outline hover:text-primary active:scale-90 transition-transform"
                    onClick={() => navigate({ to: "/student/library" })}
                >
                    <span className="material-symbols-outlined">local_library</span>
                    <span className="font-label text-[10px] font-medium uppercase tracking-wider mt-1">Library</span>
                </button>
                <button className="flex flex-col items-center justify-center text-outline hover:text-primary active:scale-90 transition-transform">
                    <span className="material-symbols-outlined">person</span>
                    <span className="font-label text-[10px] font-medium uppercase tracking-wider mt-1">Profile</span>
                </button>
            </nav>
        </div>
    )
}
