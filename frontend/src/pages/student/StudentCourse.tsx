import { useEffect, useState } from "react"
import { useParams, useNavigate } from "@tanstack/react-router"
import { fetchStudentCourses } from "../../api/studentCourseApi"
import { fetchStudentLectures } from "../../api/studentLectureApi"
import type { Course } from "../../types/courses"
import type { LectureKind, StudentLectureResponse, UserLectureStatus } from "../../types/lectures"
import { toast } from "react-toastify"
import StudentBottomNav from "../../components/student/StudentBottomNav"

function lectureIcon(kind?: LectureKind) {
    switch (kind) {
        case 2: // Document
            return "description"
        default: // Video or undefined
            return "videocam"
    }
}

function isVideoReady(lecture: StudentLectureResponse): boolean {
    // Non-video lectures are always accessible
    if (lecture.kind !== 1) return true
    // Video lectures are ready only when processing is COMPLETED or no processing record exists
    const s = lecture.videoProcessingStatus
    return !s || s === 'COMPLETED'
}

function lectureStatusLabel(status?: UserLectureStatus | null) {
    if (status === "COMPLETED") return "完了"
    if (status === "IN_PROGRESS") return "学習中"
    return "未開始"
}

function lectureStatusClassName(status?: UserLectureStatus | null) {
    if (status === "COMPLETED") {
        return "bg-tertiary-container/40 text-tertiary"
    }
    if (status === "IN_PROGRESS") {
        return "bg-primary-container/30 text-primary"
    }
    return "bg-surface-container-high text-on-surface-variant"
}

function lectureItemClassName(status?: UserLectureStatus | null) {
    if (status === "IN_PROGRESS") {
        return "bg-surface-container p-4 rounded-2xl flex items-center gap-4 transition-all ring-2 ring-primary/20 text-left"
    }
    if (status === "COMPLETED") {
        return "bg-surface-container-lowest p-4 rounded-2xl flex items-center gap-4 transition-all hover:bg-surface-container-low text-left"
    }
    return "bg-surface-container-low/50 p-4 rounded-2xl flex items-center gap-4 transition-all opacity-70 text-left"
}

function lectureLeadingIcon(status?: UserLectureStatus | null) {
    if (status === "COMPLETED") return "check_circle"
    return "play_circle"
}

function lectureLeadingIconWrapperClassName(status?: UserLectureStatus | null) {
    if (status === "COMPLETED") {
        return "w-10 h-10 rounded-full bg-secondary-container/20 text-secondary flex items-center justify-center shrink-0"
    }
    if (status === "IN_PROGRESS") {
        return "w-10 h-10 rounded-full bg-primary text-on-primary flex items-center justify-center shrink-0"
    }
    return "w-10 h-10 rounded-full bg-surface-container-highest text-on-surface-variant/40 flex items-center justify-center shrink-0"
}

function lectureTitleClassName(status?: UserLectureStatus | null) {
    if (status === "IN_PROGRESS" || status === "COMPLETED") {
        return "font-body font-semibold text-on-surface truncate"
    }
    return "font-body font-semibold text-on-surface/60 truncate"
}

function lectureLabelClassName(status?: UserLectureStatus | null) {
    if (status === "COMPLETED") {
        return "text-[10px] font-label font-bold text-secondary uppercase tracking-widest"
    }
    if (status === "IN_PROGRESS") {
        return "text-[10px] font-label font-bold text-primary uppercase tracking-widest"
    }
    return "text-[10px] font-label font-bold text-on-surface-variant/40 uppercase tracking-widest"
}

function lectureLabelText(status: UserLectureStatus | null | undefined, index: number) {
    const baseLabel = `Lesson ${String(index + 1).padStart(2, "0")}`
    if (status === "IN_PROGRESS") return `${baseLabel} • 再開`
    return baseLabel
}

function courseStatusLabel(progressPercentage: number) {
    if (progressPercentage >= 100) return "完了"
    if (progressPercentage > 0) return "進行中"
    return "未着手"
}

export default function StudentCourse() {
    const { courseKey } = useParams({ strict: false }) as { courseKey: string }
    const navigate = useNavigate()
    const [course, setCourse] = useState<Course | null>(null)
    const [lectures, setLectures] = useState<StudentLectureResponse[]>([])
    const [progressPercentage, setProgressPercentage] = useState(0)
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        const load = async () => {
            try {
                const [courses, lectureData] = await Promise.all([
                    fetchStudentCourses(),
                    fetchStudentLectures(courseKey),
                ])
                setCourse(courses.find((c) => c.courseKey === courseKey) ?? null)
                setLectures(lectureData.lectures)
                setProgressPercentage(lectureData.progressPercentage)
            } catch {
                // 401 handled by interceptor
            } finally {
                setLoading(false)
            }
        }
        load()
    }, [courseKey])

    const resumeLecture = lectures.find((lecture) => lecture.status === "IN_PROGRESS") ?? lectures[0]
    const courseStatus = courseStatusLabel(progressPercentage)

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
            </header>

            <main className="pt-5 pb-32 px-4 md:max-w-2xl md:mx-auto">
                {/* Course Hero Section */}
                <section className="bg-surface-container-lowest rounded-xl overflow-hidden shadow-[0px_8px_24px_rgba(25,27,34,0.06)] border border-outline-variant/15 mb-8">
                    <div className="h-36 w-full relative bg-gradient-to-br from-primary-container/15 to-secondary-fixed/20 flex items-center justify-center">
                        <div className="absolute top-3 left-3 bg-surface/90 backdrop-blur-md px-3 py-1 rounded-full border border-outline-variant/20">
                            <span className="font-label text-[10px] font-bold text-primary tracking-wider uppercase">
                                {courseStatus}
                            </span>
                        </div>
                        <span className="material-symbols-outlined text-5xl text-primary/70">auto_stories</span>
                    </div>

                    <div className="p-5 bg-surface-container-low">
                        <h2 className="font-headline text-2xl font-extrabold text-primary mb-2 leading-tight tracking-tight">
                            {course?.title ?? "コース"}
                        </h2>
                        {course?.description && (
                            <p className="text-sm text-on-surface-variant mb-4 leading-relaxed line-clamp-2">
                                {course.description}
                            </p>
                        )}

                        <div className="mt-auto">
                            <div className="flex justify-between items-center mb-3">
                                <span className="text-xs font-label font-bold text-on-surface-variant uppercase tracking-widest">
                                    Progress
                                </span>
                                <span className="text-lg font-headline font-extrabold text-secondary">
                                    {progressPercentage}%
                                </span>
                            </div>
                            <div className="w-full h-2 bg-secondary-fixed rounded-full overflow-hidden">
                                <div
                                    className="h-full bg-secondary transition-all duration-1000"
                                    style={{ width: `${progressPercentage}%` }}
                                />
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
                {resumeLecture && isVideoReady(resumeLecture) && (
                    <div className="mb-10 px-2">
                        <button
                            className="w-full py-4 rounded-xl bg-gradient-to-br from-primary to-primary-container text-on-primary font-headline font-bold text-lg shadow-xl shadow-primary/10 transition-all active:scale-[0.98] flex items-center justify-center gap-3"
                            onClick={() =>
                                navigate({
                                    to: "/student/course/$courseKey/$lectureKey",
                                    params: { courseKey, lectureKey: resumeLecture.lectureKey },
                                })
                            }
                        >
                            <span
                                className="material-symbols-outlined"
                                style={{ fontVariationSettings: "'FILL' 1" }}
                            >
                                play_arrow
                            </span>
                            {resumeLecture.title}を再開する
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
                            {lectures.map((lecture, index) => {
                                const ready = isVideoReady(lecture)
                                return (
                                    <button
                                        key={lecture.lectureKey}
                                        type="button"
                                        className={`w-full group ${lectureItemClassName(lecture.status)} ${!ready ? 'opacity-60 cursor-not-allowed' : ''}`}
                                        onClick={() => {
                                            if (!ready) {
                                                toast.info('この動画はまだ準備中です。しばらくお待ちください。')
                                                return
                                            }
                                            navigate({
                                                to: "/student/course/$courseKey/$lectureKey",
                                                params: { courseKey, lectureKey: lecture.lectureKey },
                                            })
                                        }}
                                    >
                                        <div className={lectureLeadingIconWrapperClassName(lecture.status)}>
                                            <span className="material-symbols-outlined">{lectureLeadingIcon(lecture.status)}</span>
                                        </div>
                                        <div className="flex-1 min-w-0">
                                            <div className="flex items-center justify-between gap-2 mb-0.5">
                                                <p className={lectureLabelClassName(lecture.status)}>
                                                    {lectureLabelText(lecture.status, index)}
                                                </p>
                                                {!ready ? (
                                                    <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-surface-container-highest text-on-surface-variant/60">
                                                        準備中
                                                    </span>
                                                ) : (
                                                    <span
                                                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${lectureStatusClassName(lecture.status)}`}
                                                    >
                                                        {lectureStatusLabel(lecture.status)}
                                                    </span>
                                                )}
                                            </div>
                                            <h4 className={lectureTitleClassName(lecture.status)}>{lecture.title}</h4>
                                            <div className="flex items-center gap-2 mt-1">
                                                <span className="material-symbols-outlined text-[14px] text-on-surface-variant/40">
                                                    {lectureIcon(lecture.kind)}
                                                </span>
                                                <span className="text-xs text-on-surface-variant/60">
                                                    {lecture.kind === 2 ? "ドキュメント" : "動画"}
                                                </span>
                                            </div>
                                            {lecture.status === "IN_PROGRESS"
                                                && lecture.kind === 1
                                                && lecture.lastWatchedProgressPercentage != null && (
                                                    <div className="mt-2 flex items-center gap-2">
                                                        <div className="flex-1 h-1 bg-primary-container/30 rounded-full overflow-hidden">
                                                            <div
                                                                className="h-full bg-primary transition-all duration-700"
                                                                style={{ width: `${Math.min(100, lecture.lastWatchedProgressPercentage)}%` }}
                                                            />
                                                        </div>
                                                        <span className="text-[10px] font-label font-bold text-primary tabular-nums shrink-0">
                                                            {Math.round(lecture.lastWatchedProgressPercentage)}%
                                                        </span>
                                                    </div>
                                                )}
                                        </div>
                                    </button>
                                )
                            })}
                        </div>
                    )}
                </section>
            </main>

            {/* Bottom Nav Bar — mobile only */}
            <StudentBottomNav />
        </div>
    )
}
