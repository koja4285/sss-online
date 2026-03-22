import {
    Router,
    Route,
    RootRoute,
    createRouter,
    lazyRouteComponent,
    Outlet,
} from '@tanstack/react-router'

// Pages
import Login from './pages/Login'
import AdminUserAdd from './pages/admin/AdminUserAdd'
import { requireAuth } from './utils/protectedRoute'
import Layout from './components/Layout'
import AdminUserEdit from './pages/admin/AdminUserEdit'
import AdminUsers from './pages/admin/AdminUsers'
import AdminCourses from './pages/admin/courses/AdminCourses'
import AdminCourseAdd from './pages/admin/courses/AdminCourseAdd'
import AdminCourseEdit from './pages/admin/courses/AdminCourseEdit'
import AdminLectures from './pages/admin/lectures/AdminLectures'
import AdminLectureAdd from './pages/admin/lectures/AdminLectureAdd'
import AdminLecturePreview from './pages/admin/lectures/AdminLecturePreview'

// Root Route
const rootRoute = new RootRoute({
    component: Layout,
})

// Routes
const loginRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/login',
    component: Login,
})

// Admin Routes
const adminUsersRoute = new Route({
    getParentRoute: () => rootRoute,
    path: "/admin/users",
    component: AdminUsers,
    beforeLoad: requireAuth, // 👈 認証ガード追加
})

const adminUserAddRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/user/add',
    component: AdminUserAdd,
    beforeLoad: requireAuth,
})

export const adminUserEditRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/user/edit',
    component: AdminUserEdit,
    beforeLoad: requireAuth,
    validateSearch: (search: Record<string, unknown>) => ({
        userKey: search.userKey as string,
    }),
})

const adminCoursesRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/courses',
    component: AdminCourses,
    beforeLoad: requireAuth,
})

const adminCourseEditRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/course/edit',
    component: AdminCourseEdit,
    beforeLoad: requireAuth,
    validateSearch: (search: Record<string, unknown>) => ({
        courseKey: search.courseKey as string,
    }),
})

const adminCourseLecturesRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/lectures',
    component: AdminLectures,
    beforeLoad: requireAuth,
    validateSearch: (search: Record<string, unknown>) => ({
        courseKey: search.courseKey as string,
    }),
})

const adminLectureAddRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/lecture/add',
    component: AdminLectureAdd,
    beforeLoad: requireAuth,
    validateSearch: (search: Record<string, unknown>) => ({
        courseKey: search.courseKey as string,
    }),
})

const adminLecturePreviewRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/lecture/preview',
    component: AdminLecturePreview,
    beforeLoad: requireAuth,
    validateSearch: (search: Record<string, unknown>) => ({
        lectureKey: search.lectureKey as string,
    }),
})

const adminCourseAddRoute = new Route({
    getParentRoute: () => rootRoute,
    path: '/admin/courses/add',
    component: AdminCourseAdd,
    beforeLoad: requireAuth,
})

// Router Setup
const routeTree = rootRoute.addChildren([
    loginRoute,
    adminUsersRoute,
    adminUserAddRoute,
    adminUserEditRoute,
    adminCoursesRoute,
    adminCourseAddRoute,
    adminCourseEditRoute,
    adminCourseLecturesRoute,
    adminLectureAddRoute,
    adminLecturePreviewRoute,
])

export const router = createRouter({ routeTree })

declare module '@tanstack/react-router' {
    interface Register {
        router: typeof router
    }
}
