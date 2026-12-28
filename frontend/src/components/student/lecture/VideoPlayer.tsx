import { useEffect, useRef } from "react";
import Hls from "hls.js";
import Plyr from "plyr";
import "plyr/dist/plyr.css";
import { toast } from "react-toastify";
import { postLectureProgress } from "../../../api/studentLectureApi";
import type { VideoSourceType } from "../../../types/videoProcessing";

type VideoPlayerProps = {
    streamUrl: string;
    sourceType?: VideoSourceType;
    signingQueryString?: string;
    thumbnailUrl?: string;
    title: string;
    lectureKey?: string;
    initialPosition?: number;
    onAutoComplete?: () => void;
};

const VideoPlayer: React.FC<VideoPlayerProps> = ({
    streamUrl,
    sourceType = "hls",
    signingQueryString,
    thumbnailUrl,
    title,
    lectureKey,
    initialPosition,
    onAutoComplete,
}) => {
    const containerRef = useRef<HTMLDivElement>(null);
    const videoRef = useRef<HTMLVideoElement | null>(null);
    const hlsRef = useRef<Hls | null>(null);
    const plyrRef = useRef<Plyr | null>(null);
    const lastReportedPercentageRef = useRef<number>(0);
    const reportTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
    const autoCompletedRef = useRef<boolean>(false);
    const onAutoCompleteRef = useRef<(() => void) | undefined>(onAutoComplete);
    const initialPositionRef = useRef<number | undefined>(initialPosition);
    const hasSeekedRef = useRef<boolean>(false);

    useEffect(() => {
        onAutoCompleteRef.current = onAutoComplete;
    }, [onAutoComplete]);

    useEffect(() => {
        initialPositionRef.current = initialPosition;
    }, [initialPosition]);

    useEffect(() => {
        const container = containerRef.current;
        if (!container || !streamUrl) return;

        // <video> は React ではなくこの effect が生成・破棄する。
        // Plyr は destroy() 時に <video> を「生成時の複製」へ差し替えるため、
        // React の ref で掴んだ要素を使い回すと、StrictMode の再実行で DOM から外れた
        // 古い要素に src を設定してしまい、再生が始まらなくなる。
        const video = document.createElement("video");
        video.className = "aspect-video w-full";
        video.playsInline = true;
        video.title = title;
        if (thumbnailUrl) video.poster = thumbnailUrl;
        container.appendChild(video);
        videoRef.current = video;

        // Reset session-local tracking when source/lecture changes
        lastReportedPercentageRef.current = 0;
        autoCompletedRef.current = false;
        hasSeekedRef.current = false;

        const seekToInitialPosition = () => {
            const pos = initialPositionRef.current;
            if (hasSeekedRef.current) return;
            if (!pos || pos <= 0) return;
            try {
                video.currentTime = pos;
                hasSeekedRef.current = true;
            } catch {
                // ignore seek failure
            }
        };

        const attachProgressTracking = (player: Plyr) => {
            if (!lectureKey) return;

            player.on("timeupdate", () => {
                if (autoCompletedRef.current) return;

                const duration = player.duration;
                const currentTime = player.currentTime;
                if (!duration || duration <= 0) return;

                const percentage = Math.min((currentTime / duration) * 100, 100);

                if (Math.abs(percentage - lastReportedPercentageRef.current) < 2) {
                    return;
                }
                lastReportedPercentageRef.current = percentage;

                if (reportTimeoutRef.current) {
                    clearTimeout(reportTimeoutRef.current);
                }

                reportTimeoutRef.current = setTimeout(async () => {
                    if (autoCompletedRef.current) return;
                    try {
                        const result = await postLectureProgress(
                            lectureKey,
                            Math.floor(currentTime),
                            Math.round(percentage * 10) / 10,
                        );
                        if (result.isAutoCompleted && !autoCompletedRef.current) {
                            autoCompletedRef.current = true;
                            toast.success("講義が自動完了しました");
                            onAutoCompleteRef.current?.();
                        }
                    } catch (error) {
                        console.error("Failed to post lecture progress:", error);
                    }
                }, 5000);
            });
        };

        if (sourceType === "hls" && Hls.isSupported()) {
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
                seekToInitialPosition();
                attachProgressTracking(player);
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
        } else if (sourceType === "progressive" || video.canPlayType("application/vnd.apple.mpegurl")) {
            // Native playback (progressive mp4 or Safari native HLS) — Plyr without quality control
            const player = new Plyr(video);
            plyrRef.current = player;
            video.src = streamUrl;
            const onLoadedMetadata = () => {
                seekToInitialPosition();
                attachProgressTracking(player);
            };
            video.addEventListener("loadedmetadata", onLoadedMetadata, { once: true });
        } else {
            toast.error("お使いのブラウザはHLS再生に対応していません");
        }

        return () => {
            if (reportTimeoutRef.current) {
                clearTimeout(reportTimeoutRef.current);
                reportTimeoutRef.current = null;
            }
            if (plyrRef.current) {
                plyrRef.current.destroy();
                plyrRef.current = null;
            }
            if (hlsRef.current) {
                hlsRef.current.destroy();
                hlsRef.current = null;
            }
            // Plyr が差し替えた複製も含め、effect が作ったものはすべて取り除く
            container.replaceChildren();
            videoRef.current = null;
        };
    }, [streamUrl, sourceType, signingQueryString, lectureKey, title, thumbnailUrl]);

    // 進捗ロード完了で initialPosition が遅れて到着するケースを別 effect で処理。
    // プレイヤー初期化済みかつ未シーク時のみ適用し、再生中の破棄/再生成を回避する。
    useEffect(() => {
        const video = videoRef.current;
        if (!video) return;
        if (hasSeekedRef.current) return;
        if (!initialPosition || initialPosition <= 0) return;

        const apply = () => {
            if (hasSeekedRef.current) return;
            try {
                video.currentTime = initialPosition;
                hasSeekedRef.current = true;
            } catch {
                // ignore
            }
        };

        if (video.readyState >= 1) {
            apply();
            return;
        }
        video.addEventListener("loadedmetadata", apply, { once: true });
        return () => {
            video.removeEventListener("loadedmetadata", apply);
        };
    }, [initialPosition]);

    // React が管理するのは container まで。中身の <video> と Plyr の DOM は effect が管理する
    // (Plyr が <video> を .plyr コンテナで包んだり差し替えたりするため、
    //  React に子要素を持たせると removeChild エラーの原因になる)。
    return <div ref={containerRef} className="aspect-video w-full" />;
};

export default VideoPlayer;
