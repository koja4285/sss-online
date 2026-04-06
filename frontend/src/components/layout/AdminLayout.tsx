import React from "react";
import { Outlet } from "@tanstack/react-router";
import TopNavBar from "./TopNavBar";
import AdminSidebar from "./AdminSidebar";

const AdminLayout: React.FC = () => {
    return (
        <div className="min-h-screen bg-background font-body text-on-surface">
            <TopNavBar variant="admin" />
            <AdminSidebar />
            <main className="ml-64 pt-20 p-8 min-h-screen">
                <Outlet />
            </main>
        </div>
    );
};

export default AdminLayout;
