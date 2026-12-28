import React from "react";
import { ProcessingStatus, VideoSourceType } from "../../../types/videoProcessing";
import MaterialIcon from "../../ui/MaterialIcon";
import VideoPlayer from "./VideoPlayer";

type VideoSectionProps = {
    streamUrl?: string;
    sourceType?: VideoSourceType;
    signingQueryString?: string;
    thumbnailUrl?: string;
    title: string;
    loading?: boolean;
    processingStatus?: ProcessingStatus;
    lectureKey?: string;
    initialPosition?: number;
    onAutoComplete?: () => void;
};

const VideoSection: React.FC<VideoSectionProps> = ({
    streamUrl,
    sourceType,
    signingQueryString,
    thumbnailUrl,
    title,
    loading,
    processingStatus,
    lectureKey,
    initialPosition,
    onAutoComplete,
}) => {
    // Loading state
    if (loading) {
        return (
            <section className="relative aspect-video w-full overflow-hidden bg-on-surface flex items-center justify-center">
                <div className="text-center text-white">
                    <MaterialIcon name="hourglass_empty" size="xl" className="animate-pulse" />
                    <p className="text-sm font-label mt-2">読み込み中...</p>
                </div>
            </section>
        );
    }

    // Stream URL available — play video
    if (streamUrl) {
        return (
            <section className="relative w-full overflow-hidden bg-black">
                <VideoPlayer
                    streamUrl={streamUrl}
                    sourceType={sourceType}
                    signingQueryString={signingQueryString}
                    thumbnailUrl={thumbnailUrl}
                    title={title}
                    lectureKey={lectureKey}
                    initialPosition={initialPosition}
                    onAutoComplete={onAutoComplete}
                />
            </section>
        );
    }

    // Processing not complete or no video available
    return (
        <section className="relative aspect-video w-full overflow-hidden bg-on-surface flex items-center justify-center">
            <div className="text-center text-white">
                {processingStatus === ProcessingStatus.PROCESSING || processingStatus === ProcessingStatus.PENDING ? (
                    <>
                        <MaterialIcon name="sync" size="xl" className="animate-spin" />
                        <p className="text-sm font-label mt-2">動画処理中...</p>
                    </>
                ) : processingStatus === ProcessingStatus.FAILED ? (
                    <>
                        <MaterialIcon name="error_outline" size="xl" />
                        <p className="text-sm font-label mt-2">動画処理に失敗しました</p>
                    </>
                ) : (
                    <>
                        <MaterialIcon name="smart_display" size="xl" className="text-outline" />
                        <p className="text-sm font-label mt-2">動画が利用できません</p>
                    </>
                )}
            </div>
        </section>
    );
};

export default VideoSection;
