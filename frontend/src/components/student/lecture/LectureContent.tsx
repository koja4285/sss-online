import React, { useState } from "react";
import { toast } from "react-toastify";
import { updateStudentLectureStatus } from "../../../api/studentLectureApi";
import MaterialIcon from "../../ui/MaterialIcon";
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
    lectureKey?: string;
    currentStatus?: UserLectureStatus | null;
    onStatusUpdated?: (status?: UserLectureStatus) => void;
};

const LectureContent: React.FC<LectureContentProps> = ({
    title,
    description,
    kind,
    lectureKey,
    currentStatus,
    onStatusUpdated,
}) => {
    const [isCompleting, setIsCompleting] = useState(false);

    const handleMarkCompleted = async () => {
        if (!lectureKey || currentStatus === "COMPLETED" || isCompleting) return;

        setIsCompleting(true);
        try {
            const updated = await updateStudentLectureStatus(lectureKey, "COMPLETED");
            onStatusUpdated?.(updated.status);
            toast.success("講義を完了にしました");
        } catch {
            toast.error("講義の完了更新に失敗しました");
        } finally {
            setIsCompleting(false);
        }
    };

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

                <button
                    type="button"
                    disabled={!lectureKey || currentStatus === "COMPLETED" || isCompleting}
                    onClick={handleMarkCompleted}
                    className="w-full py-4 rounded-xl bg-gradient-to-br from-green-500 to-green-700 text-white font-semibold shadow-lg shadow-green-700/20 active:scale-[0.98] transition-all flex items-center justify-center gap-2 disabled:opacity-70 disabled:cursor-not-allowed"
                >
                    <MaterialIcon name="check_circle" />
                    {currentStatus === "COMPLETED"
                        ? "完了済み"
                        : isCompleting
                            ? "更新中..."
                            : "完了としてマーク"}
                </button>
            </section>
        </div>
    );
};

export default LectureContent;
