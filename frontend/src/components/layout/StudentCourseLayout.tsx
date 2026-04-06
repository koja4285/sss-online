import React from "react";
import { Outlet } from "@tanstack/react-router";
import TopNavBar from "./TopNavBar";

const courseNavLinks = [
    { label: "コース", to: "/student/courses" },
    { label: "ダッシュボード", to: "/student/dashboard" },
    { label: "リソース", to: "/student/library" },
];

const StudentCourseLayout: React.FC = () => {
    return (
        <div className="min-h-screen bg-background font-body text-on-surface">
            <TopNavBar variant="student" navLinks={courseNavLinks} showSearch={false} />
            <main className="pt-16 min-h-screen flex flex-col md:flex-row">
                <Outlet />
            </main>
        </div>
    );
};

export default StudentCourseLayout;
