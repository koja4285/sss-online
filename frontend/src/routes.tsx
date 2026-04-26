import { Route, RootRoute, createRouter } from '@tanstack/react-router'

// Layouts
import AdminLayout from './components/layout/AdminLayout'
import StudentLayout from './components/layout/StudentLayout'
import StudentCourseLayout from './components/layout/StudentCourseLayout'

// Pages
import Login from './pages/Login'
import AdminDashboard from './pages/admin/AdminDashboard'
import StudentDashboard from './pages/student/StudentDashboard'
import StudentCourse from './pages/student/StudentCourse'
import StudentLecture from './pages/student/StudentLecture'
import AdminUserAdd from './pages/admin/users/AdminUserAdd'
import { requireAuth } from './utils/protectedRoute'
import AdminUserEdit from './pages/admin/users/AdminUserEdit'
import AdminUsers from './pages/admin/users/AdminUsers'
import AdminCourses from './pages/admin/courses/AdminCourses'
import AdminCourseAdd from './pages/admin/courses/AdminCourseAdd'
import AdminCourseEdit from './pages/admin/courses/AdminCourseEdit'
import StudentCourses from './pages/student/StudentCourses'
import AdminLectures from './pages/admin/lectures/AdminLectures'
import AdminLectureAdd from './pages/admin/lectures/AdminLectureAdd'
import AdminLectureEdit from './pages/admin/lectures/AdminLectureEdit'
import AdminLecturePreview from './pages/admin/lectures/AdminLecturePreview'
import StudentProfile from './pages/student/StudentProfile'

// Placeholder pages (Phase 2+)
function PlaceholderPage({ title }: { title: string }) {
    return (
        <div className="flex items-center justify-center h-64">
            <div className="text-center">
                <span className="material-symbols-outlined text-5xl text-outline mb-4 block">construction</span>
                <h2 className="text-xl font-headline font-bold text-on-surface">{title}</h2>
                <p className="text-outline mt-2 font-body">このページは開発中です</p>
            </div>
        </div>
    )
}

// Root Route — no chrome, just renders child
const rootRoute = new RootRoute()

// Login — no layout
const loginRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/login',
    component: Login,
})

// ─── Admin Layout Route ───
const adminLayoutRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin',
    component: AdminLayout,
    beforeLoad: requireAuth,
})

const adminDashboardRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/dashboard',
    component: AdminDashboard,
})

const adminUsersRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/users',
    component: AdminUsers,
})

const adminUserAddRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/user/add',
    component: AdminUserAdd,
})

export const adminUserEditRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/user/edit',
    component: AdminUserEdit,
    validateSearch: (search: Record<string, unknown>) => ({
        userKey: search.userKey as string,
    }),
})

const adminCoursesRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/courses',
    component: AdminCourses,
})

const adminCourseAddRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/courses/add',
    component: AdminCourseAdd,
})

const adminCourseEditRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/course/edit',
    component: AdminCourseEdit,
    validateSearch: (search: Record<string, unknown>) => ({
        courseKey: search.courseKey as string,
    }),
})

const adminCourseLecturesRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/lectures',
    component: AdminLectures,
    validateSearch: (search: Record<string, unknown>) => ({
        courseKey: search.courseKey as string,
    }),
})

const adminLectureAddRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/lecture/add',
    component: AdminLectureAdd,
    validateSearch: (search: Record<string, unknown>) => ({
        courseKey: search.courseKey as string,
    }),
})

const adminLectureEditRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/lecture/edit',
    component: AdminLectureEdit,
    validateSearch: (search: Record<string, unknown>) => ({
        lectureKey: search.lectureKey as string,
    }),
})

const adminLecturePreviewRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/lecture/preview',
    component: AdminLecturePreview,
    validateSearch: (search: Record<string, unknown>) => ({
        lectureKey: search.lectureKey as string,
    }),
})

const adminAnalyticsRoute = new Route({
    getParentRoute: () => adminLayoutRoute,
    path: '/analytics',
    component: () => <PlaceholderPage title="分析" />,
})

// ─── Student Layout Route ───
const studentLayoutRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/student',
    component: StudentLayout,
    beforeLoad: requireAuth,
})

const studentDashboardRoute = new Route({
    getParentRoute: () => studentLayoutRoute,
    path: '/dashboard',
    component: StudentDashboard,
})

const studentCoursesRoute = new Route({
    getParentRoute: () => studentLayoutRoute,
    path: '/courses',
    component: StudentCourses,
})

const studentLibraryRoute = new Route({
    getParentRoute: () => studentLayoutRoute,
    path: '/library',
    component: () => <PlaceholderPage title="ライブラリ" />,
})

const studentProfileRoute = new Route({
    getParentRoute: () => studentLayoutRoute,
    path: '/profile',
    component: StudentProfile,
})

// ─── Student Course Layout Route ───
const studentCourseLayoutRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/student/course/$courseKey',
    component: StudentCourseLayout,
    beforeLoad: requireAuth,
})

const studentCourseIndexRoute = new Route({
    getParentRoute: () => studentCourseLayoutRoute,
    path: '/',
    component: StudentCourse,
})

const studentLectureViewRoute = new Route({
    getParentRoute: () => studentCourseLayoutRoute,
    path: '/$lectureKey',
    component: StudentLecture,
})

// ─── Route Tree ───
const routeTree = rootRoute.addChildren([
    loginRoute,
    adminLayoutRoute.addChildren([
        adminDashboardRoute,
        adminUsersRoute,
        adminUserAddRoute,
        adminUserEditRoute,
        adminCoursesRoute,
        adminCourseAddRoute,
        adminCourseEditRoute,
        adminCourseLecturesRoute,
        adminLectureAddRoute,
        adminLectureEditRoute,
        adminLecturePreviewRoute,
        adminAnalyticsRoute,
    ]),
    studentLayoutRoute.addChildren([
        studentDashboardRoute,
        studentCoursesRoute,
        studentLibraryRoute,
        studentProfileRoute,
    ]),
    studentCourseLayoutRoute.addChildren([
        studentCourseIndexRoute,
        studentLectureViewRoute,
    ]),
])

export const router = createRouter({ routeTree })

declare module '@tanstack/react-router' {
    interface Register {
        router: typeof router
    }
}
