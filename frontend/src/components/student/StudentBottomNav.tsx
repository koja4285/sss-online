import { useLocation, useNavigate } from "@tanstack/react-router";
import MaterialIcon from "../ui/MaterialIcon";

const navItems = [
    {
        key: "dashboard",
        label: "Dashboard",
        icon: "home",
        path: "/student/dashboard",
        matchPrefix: "/student/dashboard",
    },
    {
        key: "courses",
        label: "MyCourse",
        icon: "school",
        path: "/student/courses",
        matchPrefix: "/student/course",
    },
    {
        key: "profile",
        label: "Profile",
        icon: "person",
        path: "/student/profile",
        matchPrefix: "/student/profile",
    },
] as const;

export default function StudentBottomNav() {
    const location = useLocation();
    const navigate = useNavigate();

    return (
        <nav className="fixed bottom-0 left-0 w-full z-50 bg-background/80 backdrop-blur-md flex justify-around items-center px-4 py-2 rounded-t-2xl shadow-[0_-8px_24px_rgba(25,27,34,0.06)] md:hidden">
            {navItems.map((item) => {
                const isActive = location.pathname.startsWith(item.matchPrefix);
                return (
                    <button
                        key={item.key}
                        className="flex flex-col items-center justify-center flex-1 px-4 py-1 active:scale-90 transition-transform"
                        onClick={() => navigate({ to: item.path })}
                    >
                        <div
                            className={
                                isActive
                                    ? "flex flex-col items-center justify-center bg-primary-container/10 text-primary rounded-xl px-3 py-2"
                                    : "flex flex-col items-center justify-center text-outline hover:text-primary"
                            }
                        >
                            <MaterialIcon name={item.icon} fill={isActive} />
                            <span className="font-label text-[10px] font-medium uppercase tracking-wider mt-1">
                                {item.label}
                            </span>
                        </div>
                    </button>
                );
            })}
        </nav>
    );
}
