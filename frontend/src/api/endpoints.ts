export const endpoints = {
    login: "/login",
    adminUserAdd: "/admin/users",
    adminUserEdit: "/admin/users",
    videos: "/videos",
    videoDetail: (key: string) => `/videos/${key}`,
    // 他APIもここに追加
};
