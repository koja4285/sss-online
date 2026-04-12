import React from "react";
import { useNavigate } from "@tanstack/react-router";
import MaterialIcon from "../../ui/MaterialIcon";

type LectureHeaderProps = {
    title?: string;
};

const LectureHeader: React.FC<LectureHeaderProps> = ({ title = "Lecture Details" }) => {
    const navigate = useNavigate();

    return (
        <header className="fixed top-0 w-full z-50 glass-nav flex items-center px-4 h-16 md:hidden">
            <div className="flex items-center gap-4 w-full">
                <button
                    onClick={() => navigate({ to: ".." })}
                    className="flex items-center justify-center w-10 h-10 rounded-full hover:bg-surface-container-high transition-colors active:scale-95 duration-200"
                >
                    <MaterialIcon name="arrow_back" className="text-primary" />
                </button>
                <h1 className="font-headline font-bold tracking-tight text-lg text-primary truncate">
                    {title}
                </h1>
                <div className="ml-auto">
                    <button className="flex items-center justify-center w-10 h-10 rounded-full hover:bg-surface-container-high transition-colors">
                        <MaterialIcon name="more_vert" className="text-primary" />
                    </button>
                </div>
            </div>
        </header>
    );
};

export default LectureHeader;
