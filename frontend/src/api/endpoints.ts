export const endpoints = {
    login: "/login",
    adminUsers: "/admin/users",
    adminUserRecentActivities: "/admin/users/recent-activities",
    adminUserDetail: (key: string) => `/admin/users/${key}`,
    adminCourses: "/admin/courses",
    adminCourseDetail: (key: string) => `/admin/courses/${key}`,
    adminLectures: "/admin/lectures",
    adminLectureDetail: (key: string) => `/admin/lectures/${key}`,
    videos: "/videos",
    videoDetail: (key: string) => `/videos/${key}`,
    adminUploadVideo: "/admin/upload/video",
    adminUploadVideoUrl: (s3Key: string) => `/admin/upload/video/${s3Key}/url`,
    adminUploadVideoDelete: (s3Key: string) => `/admin/upload/video/${s3Key}`,
    adminUploadVideos: "/admin/upload/videos",
    adminMultipartInit: "/admin/upload/multipart/init",
    adminMultipartUrls: "/admin/upload/multipart/urls",
    adminMultipartComplete: "/admin/upload/multipart/complete",
    adminMultipartAbort: "/admin/upload/multipart/abort",
    adminMultipartList: "/admin/upload/multipart/list",
    adminUploadDocument: "/admin/upload/document",
    adminUploadLocal: "/admin/upload/",
    // User endpoints
    usersMe: "/users/me",
    // Student endpoints
    studentLectures: "/student/lectures",
    studentLecturesInProgress: "/student/lectures/in-progress",
    studentLectureDetail: (key: string) => `/student/lectures/${key}`,
    studentLectureProgress: (key: string) => `/student/lectures/${key}/progress`,
    studentLectureDocumentProgress: (key: string) => `/student/lectures/${key}/document-progress`,
    studentCourses: "/student/courses",
    // Video Streaming endpoints
    streamUrl: (courseKey: string, lectureKey: string) =>
        `/courses/${courseKey}/lectures/${lectureKey}/stream`,
    thumbnailUrl: (courseKey: string, lectureKey: string) =>
        `/courses/${courseKey}/lectures/${lectureKey}/thumbnail`,
    documentUrl: (courseKey: string, lectureKey: string) =>
        `/courses/${courseKey}/lectures/${lectureKey}/document`,
    localStreamSession: (courseKey: string, lectureKey: string) =>
        `/courses/${courseKey}/lectures/${lectureKey}/local-stream-session`,
    // 他APIもここに追加
};
