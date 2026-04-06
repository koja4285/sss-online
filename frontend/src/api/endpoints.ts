export const endpoints = {
    login: "/login",
    adminUsers: "/admin/users",
    adminUserDetail: (key: string) => `/admin/users/${key}`,
    adminCourses: "/admin/courses",
    adminCourseDetail: (key: string) => `/admin/courses/${key}`,
    adminLectures: "/admin/lectures",
    adminLectureDetail: (key: string) => `/admin/lectures/${key}`,
    videos: "/videos",
    videoDetail: (key: string) => `/videos/${key}`,
    // 他APIもここに追加
};
