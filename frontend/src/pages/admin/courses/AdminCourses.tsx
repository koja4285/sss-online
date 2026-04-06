import { useNavigate } from '@tanstack/react-router'
import { useEffect, useState } from 'react'
import { apiClient } from '../../../api/apiClient'
import { Course } from '../../../types/courses'

const cardGradients = [
    'from-blue-900 to-blue-700',
    'from-indigo-800 to-violet-600',
    'from-amber-700 to-orange-500',
    'from-slate-800 to-slate-600',
    'from-emerald-800 to-teal-600',
    'from-rose-800 to-pink-600',
]

export default function AdminCourses() {
    const [courses, setCourses] = useState<Course[]>([])
    const [loading, setLoading] = useState(true)
    const navigate = useNavigate()

    useEffect(() => {
        const fetchCourses = async () => {
            try {
                const response = await apiClient.get<Course[]>('/admin/courses')
                setCourses(response.data)
            } catch (error) {
                console.error('Failed to fetch courses:', error)
            } finally {
                setLoading(false)
            }
        }
        fetchCourses()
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
            {/* Header */}
            <header className="mb-12 flex flex-col md:flex-row md:items-end justify-between gap-6">
                <div className="max-w-2xl">
                    <h1 className="text-4xl md:text-5xl font-extrabold font-headline tracking-tight text-primary leading-tight mb-4">
                        コース一覧
                    </h1>
                    <p className="text-on-surface-variant text-lg leading-relaxed font-body">
                        提供中のすべてのカリキュラムを管理します。新しい知識を体系化し、次世代の学習者に届けましょう。
                    </p>
                </div>
            </header>

            {/* Bento Grid for Course Cards */}
            <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
                {/* Create New Course Card */}
                <button
                    onClick={() => navigate({ to: '/admin/courses/add' })}
                    className="group relative flex flex-col justify-center items-center p-8 rounded-3xl border-2 border-dashed border-outline-variant hover:border-primary/40 bg-surface-container-lowest/50 hover:bg-surface-container-low transition-all duration-300 min-h-[400px] text-left cursor-pointer"
                >
                    <div className="w-16 h-16 rounded-full bg-primary/5 flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300">
                        <span className="material-symbols-outlined text-primary text-4xl">add_circle</span>
                    </div>
                    <h3 className="text-xl font-bold font-headline text-on-surface mb-2">新しいコースを追加</h3>
                    <p className="text-center text-sm text-on-surface-variant max-w-[200px]">
                        新しいシラバスを作成して、コースライブラリを拡張します。
                    </p>
                </button>

                {/* Course Cards */}
                {courses.map((course, i) => (
                    <article
                        key={course.courseKey}
                        className="bg-surface-container-lowest rounded-3xl overflow-hidden shadow-[0_8px_24px_rgba(25,27,34,0.06)] flex flex-col group border border-outline-variant/10"
                    >
                        {/* Thumbnail placeholder */}
                        <div className="relative h-48 overflow-hidden">
                            <div className={`w-full h-full bg-gradient-to-br ${cardGradients[i % cardGradients.length]} group-hover:scale-105 transition-transform duration-700 flex items-center justify-center`}>
                                <span className="material-symbols-outlined text-white/20 text-7xl">auto_stories</span>
                            </div>
                        </div>

                        <div className="p-6 flex-1 flex flex-col">
                            <h3 className="text-xl font-bold font-headline text-on-surface leading-tight mb-4 line-clamp-2">
                                {course.title}
                            </h3>
                            <div className="grid grid-cols-2 gap-4 mb-6">
                                <div className="flex items-center gap-2">
                                    <span className="material-symbols-outlined text-secondary text-lg">group</span>
                                    <span className="text-sm font-label font-medium text-on-surface-variant">
                                        {course.userCount}名 受講
                                    </span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <span className="material-symbols-outlined text-secondary text-lg">play_lesson</span>
                                    <span className="text-sm font-label font-medium text-on-surface-variant">
                                        {course.lectureCount}講義
                                    </span>
                                </div>
                            </div>
                            <div className="mt-auto space-y-3">
                                <div className="flex items-center gap-2">
                                    <button
                                        onClick={() => navigate({
                                            to: '/admin/course/edit',
                                            search: { courseKey: course.courseKey },
                                        })}
                                        className="flex-1 py-2.5 rounded-xl bg-surface-container-high text-on-surface font-semibold text-xs hover:bg-surface-dim transition-colors"
                                    >
                                        編集
                                    </button>
                                    <button
                                        disabled
                                        className="flex-1 py-2.5 rounded-xl bg-surface-container-high text-on-surface/40 font-semibold text-xs cursor-not-allowed"
                                    >
                                        統計
                                    </button>
                                </div>
                                <button
                                    onClick={() => navigate({
                                        to: '/admin/lectures',
                                        search: { courseKey: course.courseKey },
                                    })}
                                    className="w-full py-3 rounded-xl bg-secondary-container text-on-secondary-container font-bold text-sm hover:opacity-90 transition-opacity"
                                >
                                    講義管理
                                </button>
                            </div>
                        </div>
                    </article>
                ))}
            </section>

            {/* Footer info */}
            {courses.length > 0 && (
                <footer className="mt-16 flex flex-col items-center gap-6">
                    <div className="h-px w-full bg-outline-variant/10" />
                    <p className="text-xs text-on-surface-variant font-label">
                        全 {courses.length} コースを表示中
                    </p>
                </footer>
            )}
        </>
    )
}