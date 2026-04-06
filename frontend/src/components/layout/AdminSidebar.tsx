import React from "react";
import { Link, useLocation, useNavigate } from "@tanstack/react-router";

type SidebarItem = {
    label: string;
    icon: string;
    to: string;
};

const navItems: SidebarItem[] = [
    { label: "ダッシュボード", icon: "dashboard", to: "/admin/dashboard" },
    { label: "コース管理", icon: "auto_stories", to: "/admin/courses" },
    { label: "受講生一覧", icon: "group", to: "/admin/users" },
    { label: "分析レポート", icon: "monitoring", to: "/admin/analytics" },
];

const AdminSidebar: React.FC = () => {
    const location = useLocation();
    const navigate = useNavigate();

    const handleLogout = () => {
        localStorage.removeItem("accessToken");
        navigate({ to: "/login" });
    };

    const isActive = (to: string) => {
        if (to === "/admin/dashboard") {
            return location.pathname === "/admin/dashboard";
        }
        if (to === "/admin/courses") {
            return location.pathname.startsWith("/admin/course");
        }
        if (to === "/admin/users") {
            return location.pathname.startsWith("/admin/user");
        }
        return location.pathname.startsWith(to) && to !== "/admin/dashboard";
    };

    return (
        <aside className="h-screen w-64 fixed left-0 top-0 z-40 flex flex-col py-8 px-4 bg-slate-50 border-r border-slate-200/15">
            {/* Portal Label */}
            <div className="mt-12 mb-8 px-2">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-primary flex items-center justify-center text-white shadow-lg shadow-primary/20">
                        <span className="material-symbols-outlined">school</span>
                    </div>
                    <div>
                        <h2 className="font-headline font-black text-blue-900 leading-tight">
                            講師ポータル
                        </h2>
                        <p className="text-[10px] uppercase tracking-widest text-slate-500 font-label">
                            学習管理
                        </p>
                    </div>
                </div>
            </div>

            {/* Navigation */}
            <nav className="flex-1 space-y-1">
                {navItems.map((item) => (
                    <Link
                        key={item.to}
                        to={item.to}
                        className={
                            isActive(item.to)
                                ? "flex items-center gap-3 px-3 py-2.5 rounded-lg bg-white text-blue-700 font-semibold shadow-sm translate-x-1 duration-200 font-body text-sm"
                                : "flex items-center gap-3 px-3 py-2.5 rounded-lg text-slate-500 hover:bg-slate-200/50 transition-colors font-body text-sm"
                        }
                    >
                        <span
                            className="material-symbols-outlined"
                            style={isActive(item.to) ? { fontVariationSettings: "'FILL' 1" } : undefined}
                        >
                            {item.icon}
                        </span>
                        {item.label}
                    </Link>
                ))}
            </nav>

            {/* Bottom Section */}
            <div className="pt-8 mt-8 border-t border-slate-200/30">
                <Link
                    to="/admin/courses/add"
                    className="w-full bg-gradient-to-br from-primary to-primary-container text-white py-3 rounded-xl font-bold shadow-lg shadow-primary/20 flex items-center justify-center gap-2 hover:opacity-90 transition-opacity mb-6"
                >
                    <span className="material-symbols-outlined text-sm">add</span>
                    新しいコースを作成
                </Link>
                <div className="space-y-1">
                    <Link
                        to="/admin/dashboard"
                        className="flex items-center gap-3 px-3 py-2 rounded-lg text-slate-500 hover:bg-slate-200/50 font-body text-sm"
                    >
                        <span className="material-symbols-outlined">settings</span>
                        設定
                    </Link>
                    <button
                        onClick={handleLogout}
                        className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-slate-500 hover:bg-slate-200/50 font-body text-sm"
                    >
                        <span className="material-symbols-outlined">logout</span>
                        ログアウト
                    </button>
                </div>
            </div>
        </aside>
    );
};

export default AdminSidebar;
