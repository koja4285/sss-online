import React, { useState } from "react";
import { LectureKind, UserLectureStatus } from "../../../types/lectures";

type LectureTabsProps = {
    kind?: LectureKind;
};

type TabKey = "lecture" | "notes";

type TabConfig = {
    key: TabKey;
    label: string;
    disabled?: boolean;
};

const LectureTabs: React.FC<LectureTabsProps> = () => {
    const [activeTab, setActiveTab] = useState<TabKey>("lecture");

    const tabs: TabConfig[] = [
        { key: "lecture", label: "講義" },
        { key: "notes", label: "ノート（準備中）", disabled: true },
    ];

    return (
        <nav className="flex p-1 bg-surface-container-low rounded-xl">
            {tabs.map((tab) => (
                <button
                    key={tab.key}
                    type="button"
                    onClick={() => {
                        if (tab.disabled) return;
                        setActiveTab(tab.key);
                    }}
                    disabled={tab.disabled}
                    className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all ${activeTab === tab.key
                        ? "bg-white text-primary shadow-sm"
                        : tab.disabled
                            ? "text-outline/60 cursor-not-allowed"
                            : "text-outline"
                        }`}
                >
                    {tab.label}
                </button>
            ))}
        </nav>
    );
};

type LectureContentProps = {
    title: string;
    description?: string;
    kind?: LectureKind;
    currentStatus?: UserLectureStatus | null;
};

const LectureContent: React.FC<LectureContentProps> = ({
    title,
    description,
    kind,
    currentStatus,
}) => {
    return (
        <div className="px-6 py-8 space-y-8">
            {/* Navigation Tabs */}
            <LectureTabs kind={kind} />

            {/* Lecture Info */}
            <section className="space-y-4">
                <div className="space-y-2">
                    <div className="flex items-center justify-between">
                        <h2 className="font-headline font-bold text-xl text-primary tracking-tight">
                            {title}
                        </h2>
                    </div>
                    {description && (
                        <p className="text-on-surface-variant text-sm leading-relaxed max-w-prose">
                            {description}
                        </p>
                    )}
                </div>
            </section>
        </div>
    );
};

export default LectureContent;
