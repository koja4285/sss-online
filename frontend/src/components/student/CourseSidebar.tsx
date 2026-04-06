import React from "react"

type CourseSidebarProps = {
    courseKey: string
    lectureKey?: string
}

const CourseSidebar: React.FC<CourseSidebarProps> = ({ courseKey: _courseKey, lectureKey: _lectureKey }) => {
    return (
        <aside className="w-full md:w-80 lg:w-96 bg-surface-container-low border-r border-outline-variant/15 h-[calc(100vh-64px)] overflow-y-auto order-2 md:order-1">
            <div className="p-6">
                {/* Course title — needs GET /student/courses/{courseKey} */}
                <h2 className="text-lg font-bold font-headline text-primary tracking-tight mb-2">
                    コース情報を読み込み中...
                </h2>

                {/* Progress bar — needs UserLectureProgress */}
                <div className="flex items-center gap-3 mb-6">
                    <div className="flex-1 bg-secondary-fixed h-2 rounded-full overflow-hidden">
                        <div className="bg-secondary h-full w-0" />
                    </div>
                    <span className="text-xs font-semibold font-label text-on-surface-variant">—</span>
                </div>

                {/* Module list — needs GET /student/courses/{courseKey}/lectures */}
                <div className="space-y-4">
                    <div className="flex items-center justify-center py-12">
                        <div className="text-center text-outline">
                            <span className="material-symbols-outlined text-3xl mb-2 block">playlist_play</span>
                            <p className="text-sm font-body">講義データは準備中です</p>
                            <p className="text-xs font-label text-outline/60 mt-1">
                                学生向け講義APIが実装されると表示されます
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </aside>
    )
}

export default CourseSidebar
