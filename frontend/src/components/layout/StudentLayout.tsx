import React from "react";
import { Outlet } from "@tanstack/react-router";
import TopNavBar from "./TopNavBar";

const studentNavLinks = [
    { label: "ダッシュボード", to: "/student/dashboard" },
    { label: "コース", to: "/student/courses" },
];

const StudentLayout: React.FC = () => {
    return (
        <div className="min-h-screen bg-background font-body text-on-background">
            <TopNavBar variant="student" navLinks={studentNavLinks} showSearch={false} />
            <main className="pt-24 pb-12 px-6 max-w-7xl mx-auto">
                <Outlet />
            </main>
        </div>
    );
};

export default StudentLayout;
