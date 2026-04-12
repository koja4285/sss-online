import React from "react";
import MaterialIcon from "../../ui/MaterialIcon";

type VideoSectionProps = {
    thumbnailUrl?: string;
    title: string;
};

const VideoSection: React.FC<VideoSectionProps> = ({ thumbnailUrl, title }) => {
    return (
        <section className="relative aspect-video w-full overflow-hidden bg-on-surface">
            {thumbnailUrl ? (
                <img
                    alt={title}
                    className="w-full h-full object-cover opacity-60"
                    src={thumbnailUrl}
                />
            ) : (
                <div className="w-full h-full flex items-center justify-center bg-surface-container">
                    <MaterialIcon name="smart_display" size="xl" className="text-outline" />
                </div>
            )}

            {/* Video Overlay Controls */}
            <div className="absolute inset-0 flex flex-col justify-between p-4 bg-gradient-to-t from-black/60 via-transparent to-black/20">
                <div className="flex justify-end">
                    <span className="bg-black/40 backdrop-blur-md px-2 py-1 rounded text-[10px] font-label text-white uppercase tracking-widest">
                        HD
                    </span>
                </div>
                <div className="flex flex-col gap-2">
                    {/* Progress Bar */}
                    <div className="relative h-1.5 w-full bg-white/20 rounded-full overflow-hidden">
                        <div className="absolute top-0 left-0 h-full w-0 bg-secondary-container" />
                    </div>
                    <div className="flex items-center justify-between text-white">
                        <div className="flex items-center gap-4">
                            <MaterialIcon name="play_arrow" fill className="cursor-pointer" />
                            <MaterialIcon name="skip_next" fill className="cursor-pointer" />
                            <MaterialIcon name="volume_up" className="cursor-pointer text-lg" />
                            <span className="text-xs font-label">00:00 / 00:00</span>
                        </div>
                        <div className="flex items-center gap-3">
                            <MaterialIcon name="settings" className="cursor-pointer" />
                            <MaterialIcon name="fullscreen" className="cursor-pointer" />
                        </div>
                    </div>
                </div>
            </div>
        </section>
    );
};

export default VideoSection;
