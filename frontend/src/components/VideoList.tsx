import React, { useEffect, useState } from "react";
import { fetchVideos, Video } from "../api/videoApi";

type VideoListProps = {
    onSelect: (video: Video) => void;
};

const VideoList: React.FC<VideoListProps> = ({ onSelect }) => {
    const [videos, setVideos] = useState<Video[]>([]);

    useEffect(() => {
        fetchVideos().then(setVideos).catch(console.error);
    }, []);

    return (
        <div>
            <h2>講義一覧</h2>
            <ul>
                {videos.map((video) => (
                    <li
                        key={video.id}
                        onClick={() => onSelect(video)}
                        style={{ cursor: "pointer", marginBottom: "8px" }}
                    >
                        {video.title}
                    </li>
                ))}
            </ul>
        </div>
    );
};

export default VideoList;
