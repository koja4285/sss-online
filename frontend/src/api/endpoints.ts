export const endpoints = {
    login: "/login",
    adminUserAdd: "/admin/users",
    adminUserEdit: "/admin/users",
    videos: "/videos",
    videoDetail: (id: number) => `/videos/${id}`,
    // 他APIもここに追加
};
