export type Video = {
    id: number;
    title: string;
    description?: string;
    filename: string;
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export async function fetchVideos(): Promise<Video[]> {
    const response = await fetch(`${API_BASE_URL}/videos`);
    if (!response.ok) {
        throw new Error("動画リストの取得に失敗しました");
    }
    return response.json();
}
