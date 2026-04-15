import { useEffect, useRef } from "react";
import Hls from "hls.js";
import Plyr from "plyr";
import "plyr/dist/plyr.css";
import { toast } from "react-toastify";

type HlsVideoPlayerProps = {
    streamUrl: string;
    signingQueryString?: string;
    thumbnailUrl?: string;
    title: string;
};

const HlsVideoPlayer: React.FC<HlsVideoPlayerProps> = ({
    streamUrl,
    signingQueryString,
    thumbnailUrl,
    title,
}) => {
    const videoRef = useRef<HTMLVideoElement>(null);
    const hlsRef = useRef<Hls | null>(null);
    const plyrRef = useRef<Plyr | null>(null);

    useEffect(() => {
        const video = videoRef.current;
        if (!video || !streamUrl) return;

        if (Hls.isSupported()) {
            const hls = new Hls({
                xhrSetup: signingQueryString
                    ? (xhr, url) => {
                        const sep = url.includes("?") ? "&" : "?";
                        xhr.open("GET", url + sep + signingQueryString, true);
                    }
                    : undefined,
            });
            hlsRef.current = hls;

            hls.on(Hls.Events.MANIFEST_PARSED, () => {
                const availableQualities = hls.levels.map((l) => l.height);

                const player = new Plyr(video, {
                    quality: {
                        default: availableQualities[0],
                        options: availableQualities,
                        forced: true,
                        onChange: (newQuality: number) => {
                            hls.levels.forEach((level, index) => {
                                if (level.height === newQuality) {
                                    hls.currentLevel = index;
                                }
                            });
                        },
                    },
                    i18n: {
                        qualityLabel: { 0: "自動" },
                    },
                });
                plyrRef.current = player;
            });

            hls.on(Hls.Events.ERROR, (_event, data) => {
                if (data.fatal) {
                    switch (data.type) {
                        case Hls.ErrorTypes.NETWORK_ERROR:
                            toast.error("動画の読み込みに失敗しました");
                            hls.startLoad();
                            break;
                        case Hls.ErrorTypes.MEDIA_ERROR:
                            toast.error("動画の再生でエラーが発生しました");
                            hls.recoverMediaError();
                            break;
                        default:
                            toast.error("動画を再生できません");
                            hls.destroy();
                            break;
                    }
                }
            });

            hls.loadSource(streamUrl);
            hls.attachMedia(video);
        } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
            // Safari native HLS — Plyr without quality control
            const player = new Plyr(video);
            plyrRef.current = player;
            video.src = streamUrl;
        } else {
            toast.error("お使いのブラウザはHLS再生に対応していません");
        }

        return () => {
            if (plyrRef.current) {
                plyrRef.current.destroy();
                plyrRef.current = null;
            }
            if (hlsRef.current) {
                hlsRef.current.destroy();
                hlsRef.current = null;
            }
        };
    }, [streamUrl, signingQueryString]);

    return (
        <video
            ref={videoRef}
            className="aspect-video w-full"
            poster={thumbnailUrl}
            title={title}
            playsInline
        />
    );
};

export default HlsVideoPlayer;
