import { useCallback, useEffect, useState } from "react";
import { useParams } from "@tanstack/react-router";
import { toast } from "react-toastify";
import { LectureKind, LectureProgressResponse, StudentLectureResponse, UserLectureStatus } from "../../types/lectures";
import { fetchStudentLecture, getLectureProgress, updateStudentLectureStatus } from "../../api/studentLectureApi";
import { fetchStreamUrl, fetchThumbnailUrl, fetchDocumentUrl } from "../../api/videoStreamingApi";
import { ProcessingStatus } from "../../types/videoProcessing";
import LectureHeader from "../../components/student/lecture/LectureHeader";
import StudentBottomNav from "../../components/student/StudentBottomNav";

import VideoSection from "../../components/student/lecture/VideoSection";
import PdfSection from "../../components/student/lecture/PdfSection";
import LectureContent from "../../components/student/lecture/LectureContent";

export default function StudentLecture() {
    const { courseKey, lectureKey } = useParams({ strict: false }) as {
        courseKey: string;
        lectureKey: string;
    };

    const [lecture, setLecture] = useState<StudentLectureResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [streamUrl, setStreamUrl] = useState<string | undefined>();
    const [signingQueryString, setSigningQueryString] = useState<string | undefined>();
    const [thumbnailUrl, setThumbnailUrl] = useState<string | undefined>();
    const [streamLoading, setStreamLoading] = useState(false);
    const [processingStatus, setProcessingStatus] = useState<ProcessingStatus | undefined>();
    const [documentUrl, setDocumentUrl] = useState<string | undefined>();
    const [documentLoading, setDocumentLoading] = useState(false);
    const [lectureProgress, setLectureProgress] = useState<LectureProgressResponse | null>(null);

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

    useEffect(() => {
        if (!lecture || lecture.kind !== LectureKind.Video) return;

        const loadStreamUrls = async () => {
            setStreamLoading(true);
            try {
                const [streamRes, thumbRes] = await Promise.allSettled([
                    fetchStreamUrl(courseKey, lectureKey),
                    fetchThumbnailUrl(courseKey, lectureKey),
                ]);

                if (streamRes.status === "fulfilled") {
                    setStreamUrl(streamRes.value.url);
                    setSigningQueryString(streamRes.value.signingQueryString);
                } else {
                    const err = streamRes.reason;
                    const status = err?.response?.status;
                    if (status === 400) {
                        setProcessingStatus(ProcessingStatus.PROCESSING);
                    } else if (status === 404) {
                        setProcessingStatus(ProcessingStatus.PENDING);
                    } else {
                        setProcessingStatus(ProcessingStatus.FAILED);
                    }
                }

                if (thumbRes.status === "fulfilled") {
                    setThumbnailUrl(thumbRes.value.url);
                }
            } finally {
                setStreamLoading(false);
            }
        };
        loadStreamUrls();
    }, [lecture, courseKey, lectureKey]);

    useEffect(() => {
        if (!lecture || lecture.kind !== LectureKind.Document) return;

        const loadDocumentUrl = async () => {
            setDocumentLoading(true);
            try {
                const res = await fetchDocumentUrl(courseKey, lectureKey);
                setDocumentUrl(res.url);
            } catch {
                toast.error("ドキュメントの読み込みに失敗しました");
            } finally {
                setDocumentLoading(false);
            }
        };
        loadDocumentUrl();
    }, [lecture, courseKey, lectureKey]);

    useEffect(() => {
        if (!lecture || lecture.status !== null) return;

        const markLectureInProgress = async () => {
            try {
                const updated = await updateStudentLectureStatus(lectureKey, "IN_PROGRESS");
                setLecture((prevLecture) => {
                    if (!prevLecture || prevLecture.lectureKey !== lectureKey) {
                        return prevLecture;
                    }
                    return { ...prevLecture, status: updated.status };
                });
            } catch {
                // Keep page usable even when status update fails.
            }
        };

        markLectureInProgress();
    }, [lecture, lectureKey]);

    useEffect(() => {
        if (!lecture) return;
        const loadProgress = async () => {
            try {
                const progress = await getLectureProgress(lectureKey);
                setLectureProgress(progress);
            } catch {
                // 進捗取得に失敗してもページは継続表示
            }
        };
        loadProgress();
    }, [lecture, lectureKey]);

    const handleLectureStatusUpdated = (status?: UserLectureStatus) => {
        if (!status) return;
        setLecture((prevLecture) => {
            if (!prevLecture) return prevLecture;
            return {
                ...prevLecture,
                status,
            };
        });
    };

    const handleAutoComplete = useCallback(() => {
        setLecture((prevLecture) => {
            if (!prevLecture) return prevLecture;
            return { ...prevLecture, status: "COMPLETED" };
        });
    }, []);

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
                            <VideoSection
                                streamUrl={streamUrl}
                                signingQueryString={signingQueryString}
                                thumbnailUrl={thumbnailUrl}
                                title={lecture.title}
                                loading={streamLoading}
                                processingStatus={processingStatus}
                                lectureKey={lectureKey}
                                initialPosition={lectureProgress?.watchTimeSeconds}
                                onAutoComplete={handleAutoComplete}
                            />
                        )}
                        {isDocument && (
                            <PdfSection
                                documentUrl={documentUrl}
                                title={lecture.title}
                                loading={documentLoading}
                                lectureKey={lectureKey}
                                onAutoComplete={handleAutoComplete}
                            />
                        )}
                        <LectureContent
                            title={lecture.title}
                            kind={lecture.kind}
                            lectureKey={lecture.lectureKey}
                            currentStatus={lecture.status}
                            onStatusUpdated={handleLectureStatusUpdated}
                        />
                    </div>
                </div>

                {/* --- Mobile layout --- */}
                <div className="md:hidden">
                    {isVideo && (
                        <VideoSection
                            streamUrl={streamUrl}
                            signingQueryString={signingQueryString}
                            thumbnailUrl={thumbnailUrl}
                            title={lecture.title}
                            loading={streamLoading}
                            processingStatus={processingStatus}
                            lectureKey={lectureKey}
                            initialPosition={lectureProgress?.watchTimeSeconds}
                            onAutoComplete={handleAutoComplete}
                        />
                    )}
                    {isDocument && (
                        <PdfSection
                            documentUrl={documentUrl}
                            title={lecture.title}
                            loading={documentLoading}
                            lectureKey={lectureKey}
                            onAutoComplete={handleAutoComplete}
                        />
                    )}

                    <LectureContent
                        title={lecture.title}
                        kind={lecture.kind}
                        lectureKey={lecture.lectureKey}
                        currentStatus={lecture.status}
                        onStatusUpdated={handleLectureStatusUpdated}
                    />
                </div>
            </main>



            {/* Bottom Navigation (mobile only) */}
            <StudentBottomNav />
        </div>
    );
}
