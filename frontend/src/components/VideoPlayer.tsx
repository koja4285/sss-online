import React from "react";
import { Video } from "../api/videoApi";

type VideoPlayerProps = {
    video: Video;
};

const VideoPlayer: React.FC<VideoPlayerProps> = ({ video }) => {
    const videoUrl = `http://localhost:8000/videos/${video.filename}`;

    return (
        <div>
            <h2>{video.title}</h2>
            <video width="640" height="360" controls>
                <source src={videoUrl} type="video/mp4" />
                お使いのブラウザは video タグをサポートしていません。
            </video>
            {video.description && <p>{video.description}</p>}
        </div>
    );
};

export default VideoPlayer;
