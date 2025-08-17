import React from "react";
import { Outlet, useLocation } from "@tanstack/react-router";
import AdminHeader from "./AdminHeader";
import StudentHeader from "./StudentHeader";
import { getUserRole } from "../utils/auth";
import { Role } from "../types/user";

const Layout: React.FC = () => {
    const location = useLocation();
    const role = getUserRole();
    const isLoginPage = location.pathname === "/login";

    if (isLoginPage) {
        return <Outlet />; // ログイン画面はヘッダー・パンくずなし
    }

    return (
        <div className="min-h-screen flex flex-col w-screen">
            <header className="sticky top-0 z-50 shadow">
                {role === Role.admin && <AdminHeader />}
                {role === Role.student && <StudentHeader />}
            </header>

            <main className="flex-grow container max-w-screen-lg mx-auto px-4 py-6">
                <Outlet />
            </main>

            <footer className="text-center text-xs text-gray-400 py-4">
                &copy; {new Date().getFullYear()} YourCompany
            </footer>

        </div>
    );
};

export default Layout;
