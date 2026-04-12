import React from "react";
import MaterialIcon from "../../ui/MaterialIcon";

type LectureBottomNavProps = {
    activeTab?: "lecture" | "notes" | "resources" | "community";
};

const LectureBottomNav: React.FC<LectureBottomNavProps> = ({ activeTab = "lecture" }) => {
    const navItems: { key: typeof activeTab; icon: string; label: string }[] = [
        { key: "lecture", icon: "menu_book", label: "Curriculum" },
        { key: "notes", icon: "edit_note", label: "Notes" },
        { key: "resources", icon: "folder_open", label: "Resources" },
        { key: "community", icon: "forum", label: "Community" },
    ];

    return (
        <nav className="fixed bottom-0 left-0 w-full flex justify-around items-center px-4 py-3 pb-safe glass-nav z-50 rounded-t-2xl ambient-shadow md:hidden">
            {navItems.map((item) => {
                const isActive = activeTab === item.key;
                return (
                    <button
                        key={item.key}
                        className={
                            isActive
                                ? "flex flex-col items-center justify-center btn-gradient text-white rounded-xl px-3 py-1.5 active:scale-90 duration-200"
                                : "flex flex-col items-center justify-center text-primary/60 px-3 py-1.5 hover:bg-surface-container-high rounded-xl transition-colors"
                        }
                    >
                        <MaterialIcon name={item.icon} fill={isActive} />
                        <span className="font-label font-medium text-[10px] uppercase tracking-wider mt-1">
                            {item.label}
                        </span>
                    </button>
                );
            })}
        </nav>
    );
};

export default LectureBottomNav;
