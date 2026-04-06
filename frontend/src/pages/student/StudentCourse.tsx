import { useParams } from "@tanstack/react-router"
import CourseSidebar from "../../components/student/CourseSidebar"

export default function StudentCourse() {
    const { courseKey, lectureKey } = useParams({ strict: false }) as {
        courseKey: string
        lectureKey: string
    }

    return (
        <>
            {/* Sidebar: Course Content */}
            <CourseSidebar courseKey={courseKey} lectureKey={lectureKey} />

            {/* Main Video & Content Area */}
            <section className="flex-1 bg-surface h-[calc(100vh-64px)] overflow-y-auto order-1 md:order-2">
                <div className="max-w-6xl mx-auto p-4 md:p-8 space-y-8">
                    {/* Video Player — needs signed URL from streaming endpoint */}
                    <div className="relative aspect-video rounded-2xl overflow-hidden shadow-2xl bg-black group">
                        <div className="absolute inset-0 flex items-center justify-center bg-surface-container">
                            <div className="text-center text-outline">
                                <span className="material-symbols-outlined text-6xl mb-3 block">
                                    smart_display
                                </span>
                                <p className="text-sm font-body">動画を読み込む準備ができていません</p>
                                <p className="text-xs font-label text-outline/60 mt-1">
                                    コース: {courseKey}
                                </p>
                                <p className="text-xs font-label text-outline/60">
                                    講義: {lectureKey}
                                </p>
                            </div>
                        </div>

                        {/* Player Controls Overlay (shown on hover when video exists) */}
                        <div className="absolute inset-0 flex flex-col justify-between p-6 opacity-0 group-hover:opacity-100 transition-opacity bg-gradient-to-t from-black/80 via-transparent to-black/40 pointer-events-none">
                            <div className="flex justify-between items-center">
                                <h3 className="text-white font-headline font-semibold text-lg">—</h3>
                                <button className="text-white/80 hover:text-white transition-colors pointer-events-auto">
                                    <span className="material-symbols-outlined">settings</span>
                                </button>
                            </div>
                            <div className="flex flex-col gap-4">
                                {/* Progress Bar */}
                                <div className="w-full bg-white/20 h-1.5 rounded-full overflow-hidden">
                                    <div className="bg-secondary-container h-full w-0" />
                                </div>
                                <div className="flex items-center justify-between">
                                    <div className="flex items-center gap-6 pointer-events-auto">
                                        <button className="text-white hover:scale-110 transition-transform">
                                            <span
                                                className="material-symbols-outlined text-4xl"
                                                style={{ fontVariationSettings: "'FILL' 1" }}
                                            >
                                                play_arrow
                                            </span>
                                        </button>
                                        <div className="flex items-center gap-4 text-white">
                                            <button className="hover:text-secondary-container transition-colors">
                                                <span className="material-symbols-outlined">replay_10</span>
                                            </button>
                                            <button className="hover:text-secondary-container transition-colors">
                                                <span className="material-symbols-outlined">forward_10</span>
                                            </button>
                                            <span className="text-xs font-label">00:00 / 00:00</span>
                                        </div>
                                        <div className="flex items-center gap-2">
                                            <span className="material-symbols-outlined text-white text-xl">volume_up</span>
                                            <div className="w-20 bg-white/20 h-1 rounded-full overflow-hidden">
                                                <div className="bg-white h-full w-3/4" />
                                            </div>
                                        </div>
                                    </div>
                                    <div className="flex items-center gap-4 pointer-events-auto">
                                        <button className="px-3 py-1 bg-white/10 hover:bg-white/20 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-2">
                                            1.0x
                                            <span className="material-symbols-outlined text-sm">speed</span>
                                        </button>
                                        <button className="text-white hover:text-secondary-container transition-colors">
                                            <span className="material-symbols-outlined">fullscreen</span>
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>

                    {/* Action Bar */}
                    <div className="flex flex-col sm:flex-row items-center justify-between gap-4 p-6 bg-white rounded-2xl shadow-sm border border-outline-variant/10">
                        <div className="flex items-center gap-4">
                            <button
                                className="flex items-center gap-2 text-primary font-bold font-headline hover:bg-primary/5 px-4 py-2 rounded-xl transition-all opacity-60 cursor-default"
                                disabled
                            >
                                <span className="material-symbols-outlined">arrow_back</span>
                                前へ
                            </button>
                        </div>
                        <div className="flex items-center gap-3">
                            <button
                                className="px-6 py-2.5 rounded-xl border border-primary text-primary font-bold font-headline hover:bg-primary/5 transition-all opacity-60 cursor-default"
                                disabled
                            >
                                完了としてマーク
                            </button>
                            <button
                                className="px-6 py-3 rounded-xl btn-gradient text-white font-bold font-headline shadow-lg shadow-primary/20 flex items-center gap-2 opacity-60 cursor-default"
                                disabled
                            >
                                次の講義
                                <span className="material-symbols-outlined">arrow_forward</span>
                            </button>
                        </div>
                    </div>

                    {/* Tabs & Insights */}
                    <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                        {/* Main Tabs Content */}
                        <div className="lg:col-span-2 space-y-6">
                            <div className="flex gap-8 border-b border-outline-variant/20">
                                <button className="pb-4 border-b-2 border-primary text-primary font-bold font-headline text-sm tracking-wide">
                                    コースノート
                                </button>
                                <button
                                    className="pb-4 border-b-2 border-transparent text-outline font-medium font-headline text-sm tracking-wide cursor-default"
                                    disabled
                                >
                                    資料
                                </button>
                            </div>
                            <div className="space-y-6">
                                {/* Notes empty state */}
                                <div className="flex items-center justify-center py-8 text-outline">
                                    <div className="text-center">
                                        <span className="material-symbols-outlined text-3xl mb-2 block">edit_note</span>
                                        <p className="text-sm font-body">ノート機能は準備中です</p>
                                    </div>
                                </div>
                                {/* Notes textarea */}
                                <div className="relative group">
                                    <textarea
                                        className="w-full bg-surface-container-highest border-none rounded-2xl p-4 focus:ring-2 focus:ring-secondary/20 min-h-[120px] placeholder:text-outline/60 text-on-surface font-body"
                                        placeholder="この講義に個人的なメモを追加..."
                                        disabled
                                    />
                                </div>
                            </div>
                        </div>

                        {/* Side Insights */}
                        <div className="space-y-6">
                            {/* Lecture Insights */}
                            <div className="bg-white p-6 rounded-2xl shadow-sm border border-outline-variant/10">
                                <h4 className="font-headline font-extrabold text-blue-900 mb-4">講義のインサイト</h4>
                                <p className="text-sm text-on-surface-variant leading-relaxed mb-6">
                                    講義のインサイトは、学習データが蓄積されると表示されます。
                                </p>
                                <div className="bg-tertiary-container/10 p-4 rounded-xl flex gap-3 items-start">
                                    <span className="material-symbols-outlined text-tertiary-container">lightbulb</span>
                                    <div>
                                        <p className="text-xs font-bold text-tertiary font-label uppercase">準備中</p>
                                        <p className="text-sm text-on-tertiary-fixed-variant">
                                            インサイト機能は今後追加予定です。
                                        </p>
                                    </div>
                                </div>
                            </div>

                            {/* Focus Mode */}
                            <div className="relative overflow-hidden rounded-2xl p-6 bg-secondary text-white shadow-xl shadow-secondary/10">
                                <div className="relative z-10">
                                    <h4 className="font-headline font-bold text-lg mb-2">集中モード</h4>
                                    <p className="text-sm text-white/80 mb-4">
                                        すべての気を散らすものを取り除き、集中力を高めます。
                                    </p>
                                    <button
                                        className="w-full py-2 bg-white/20 backdrop-blur-md rounded-xl font-bold text-xs flex items-center justify-center gap-2 opacity-60 cursor-default"
                                        disabled
                                    >
                                        <span className="material-symbols-outlined text-sm">visibility_off</span>
                                        集中モードを開始
                                    </button>
                                </div>
                                <div className="absolute -bottom-10 -right-10 w-32 h-32 bg-white/10 rounded-full blur-2xl" />
                            </div>
                        </div>
                    </div>
                </div>
            </section>
        </>
    )
}
