import React from "react";
import { Link, useLocation } from "@tanstack/react-router";
import { jwtDecode } from "jwt-decode";

type NavLink = {
    label: string;
    to: string;
};

type TopNavBarProps = {
    navLinks?: NavLink[];
    showSearch?: boolean;
    variant: "admin" | "student";
};

function getUserName(): string {
    const token = localStorage.getItem("accessToken");
    if (!token) return "";
    try {
        const decoded = jwtDecode<{ real_name?: string; sub?: string }>(token);
        return decoded.real_name ?? decoded.sub ?? "";
    } catch {
        return "";
    }
}

const TopNavBar: React.FC<TopNavBarProps> = ({
    navLinks = [],
    showSearch = true,
    variant,
}) => {
    const location = useLocation();

    return (
        <nav className="fixed top-0 w-full z-50 flex justify-between items-center px-6 h-16 bg-white/80 backdrop-blur-xl shadow-sm shadow-blue-900/5">
            <div className="flex items-center gap-8">
                <span className="text-xl font-bold tracking-tighter text-blue-900 font-headline">
                    SSS-ONLINE
                </span>

                {/* Student inline nav tabs */}
                {variant === "student" && navLinks.length > 0 && (
                    <div className="hidden md:flex items-center gap-6">
                        {navLinks.map((link) => {
                            const isActive = location.pathname.startsWith(link.to);
                            return (
                                <Link
                                    key={link.to}
                                    to={link.to}
                                    className={
                                        isActive
                                            ? "text-blue-700 font-bold border-b-2 border-blue-700 py-1 font-headline text-sm"
                                            : "text-slate-500 font-medium hover:bg-slate-50 transition-colors px-3 py-1 rounded-lg text-sm font-headline"
                                    }
                                >
                                    {link.label}
                                </Link>
                            );
                        })}
                    </div>
                )}

                {/* Admin search bar */}
                {variant === "admin" && showSearch && (
                    <div className="hidden md:flex items-center bg-surface-container-low px-4 py-1.5 rounded-full">
                        <span className="material-symbols-outlined text-outline mr-2">search</span>
                        <input
                            className="bg-transparent border-none focus:ring-0 text-sm font-label w-64 outline-none"
                            placeholder="リソースを検索..."
                            type="text"
                            readOnly
                        />
                    </div>
                )}

                {/* Student search bar */}
                {variant === "student" && showSearch && (
                    <div className="hidden sm:block relative ml-4">
                        <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline text-sm">
                            search
                        </span>
                        <input
                            className="bg-surface-container-highest border-none rounded-full py-2 pl-10 pr-4 text-sm w-64 focus:ring-2 focus:ring-secondary/20 font-label outline-none"
                            placeholder="ナレッジを検索..."
                            type="text"
                            readOnly
                        />
                    </div>
                )}
            </div>

            <div className="flex items-center gap-4">
                <button className="p-2 rounded-full hover:bg-slate-50 transition-colors text-blue-900">
                    <span className="material-symbols-outlined">notifications</span>
                </button>
                <button className="p-2 rounded-full hover:bg-slate-50 transition-colors text-blue-900">
                    <span className="material-symbols-outlined">help_outline</span>
                </button>
                <div className="h-8 w-8 rounded-full bg-primary-container flex items-center justify-center text-white text-xs font-bold">
                    {getUserName().charAt(0).toUpperCase() || "U"}
                </div>
            </div>
        </nav>
    );
};

export default TopNavBar;
