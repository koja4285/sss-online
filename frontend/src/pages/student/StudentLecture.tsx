import { useEffect, useState } from "react";
import { useParams } from "@tanstack/react-router";
import { toast } from "react-toastify";
import { Lecture, LectureKind } from "../../types/lectures";
import { fetchStudentLecture } from "../../api/studentLectureApi";
import LectureHeader from "../../components/student/lecture/LectureHeader";
import LectureBottomNav from "../../components/student/lecture/LectureBottomNav";
import VideoSection from "../../components/student/lecture/VideoSection";
import PdfSection from "../../components/student/lecture/PdfSection";
import LectureContent from "../../components/student/lecture/LectureContent";

export default function StudentLecture() {
    const { lectureKey } = useParams({ strict: false }) as {
        courseKey: string;
        lectureKey: string;
    };

    const [lecture, setLecture] = useState<Lecture | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const load = async () => {
            try {
                const data = await fetchStudentLecture(lectureKey);
                setLecture(data);
            } catch {
                toast.error("講義の読み込みに失敗しました");
            } finally {
                setLoading(false);
            }
        };
        load();
    }, [lectureKey]);

    if (loading) {
        return (
            <div className="min-h-screen bg-background flex items-center justify-center">
                <div className="text-center text-outline">
                    <span className="material-symbols-outlined text-5xl mb-4 block animate-pulse">
                        hourglass_empty
                    </span>
                    <p className="text-sm font-body">読み込み中...</p>
                </div>
            </div>
        );
    }

    if (!lecture) {
        return (
            <div className="min-h-screen bg-background flex items-center justify-center">
                <div className="text-center text-outline">
                    <span className="material-symbols-outlined text-5xl mb-4 block">error_outline</span>
                    <p className="text-sm font-body">講義が見つかりません</p>
                </div>
            </div>
        );
    }

    const isVideo = lecture.kind === LectureKind.Video;
    const isDocument = lecture.kind === LectureKind.Document;

    return (
        <div className="min-h-screen bg-background font-body text-on-surface antialiased">
            {/* Mobile Header */}
            <LectureHeader title="Lecture Details" />

            <main className="pt-16 pb-32 md:pt-0 md:pb-0">
                {/* --- Desktop layout --- */}
                <div className="hidden md:flex md:flex-row md:min-h-[calc(100vh-64px)]">
                    {/* Left: media area */}
                    <div className="flex-1 bg-surface md:overflow-y-auto">
                        {isVideo && (
                            <VideoSection thumbnailUrl={lecture.url} title={lecture.title} />
                        )}
                        {isDocument && (
                            <PdfSection thumbnailUrl={lecture.url} title={lecture.title} />
                        )}
                        <LectureContent
                            title={lecture.title}
                            kind={lecture.kind}
                        />
                    </div>
                </div>

                {/* --- Mobile layout --- */}
                <div className="md:hidden">
                    {isVideo && (
                        <VideoSection thumbnailUrl={lecture.url} title={lecture.title} />
                    )}
                    {isDocument && (
                        <PdfSection thumbnailUrl={lecture.url} title={lecture.title} />
                    )}

                    <LectureContent
                        title={lecture.title}
                        kind={lecture.kind}
                    />
                </div>
            </main>

            {/* Mobile Bottom Nav */}
            <LectureBottomNav />

            {/* PDF-specific: Floating Note Button (mobile only) */}
            {isDocument && (
                <div className="fixed bottom-24 right-6 z-40 md:hidden">
                    <button className="flex items-center gap-3 btn-gradient text-white px-6 py-4 rounded-2xl shadow-[0_8px_24px_rgba(25,27,34,0.15)] active:translate-y-0.5 transition-all">
                        <span
                            className="material-symbols-outlined"
                            style={{ fontVariationSettings: "'FILL' 1" }}
                        >
                            edit_note
                        </span>
                        <span className="font-label font-semibold text-sm">ノートを書く</span>
                    </button>
                </div>
            )}
        </div>
    );
}
