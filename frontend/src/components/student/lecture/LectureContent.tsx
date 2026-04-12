import React, { useState } from "react";
import MaterialIcon from "../../ui/MaterialIcon";
import { LectureKind } from "../../../types/lectures";

type LectureTabsProps = {
    kind?: LectureKind;
};

type TabKey = "lecture" | "curriculum" | "notes" | "community";

const LectureTabs: React.FC<LectureTabsProps> = ({ kind }) => {
    const [activeTab, setActiveTab] = useState<TabKey>("lecture");

    const isVideo = kind === LectureKind.Video;

    // Video-style tabs (underline border)
    if (isVideo) {
        const tabs: { key: TabKey; label: string }[] = [
            { key: "lecture", label: "講義" },
            { key: "curriculum", label: "カリキュラム" },
            { key: "notes", label: "ノート" },
            { key: "community", label: "コミュニティ" },
        ];

        return (
            <div className="flex items-center gap-8 overflow-x-auto no-scrollbar border-b border-outline-variant/10">
                {tabs.map((tab) => (
                    <button
                        key={tab.key}
                        onClick={() => setActiveTab(tab.key)}
                        className={`pb-3 text-sm whitespace-nowrap transition-colors ${activeTab === tab.key
                                ? "border-b-2 border-primary text-primary font-semibold"
                                : "text-on-surface-variant font-medium"
                            }`}
                    >
                        {tab.label}
                    </button>
                ))}
            </div>
        );
    }

    // PDF-style tabs (pill/segment)
    const tabs: { key: TabKey; label: string }[] = [
        { key: "lecture", label: "Lecture" },
        { key: "curriculum", label: "Curriculum" },
        { key: "notes", label: "Notes" },
    ];

    return (
        <nav className="flex p-1 bg-surface-container-low rounded-xl">
            {tabs.map((tab) => (
                <button
                    key={tab.key}
                    onClick={() => setActiveTab(tab.key)}
                    className={`flex-1 py-2 text-sm font-medium rounded-lg transition-all ${activeTab === tab.key
                            ? "bg-white text-primary shadow-sm"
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
    moduleLabel?: string;
    partLabel?: string;
};

const LectureContent: React.FC<LectureContentProps> = ({
    title,
    description,
    kind,
    moduleLabel,
    partLabel,
}) => {
    const isVideo = kind === LectureKind.Video;

    return (
        <div className="px-6 py-8 space-y-8">
            {/* Navigation Tabs */}
            <LectureTabs kind={kind} />

            {/* Lecture Info */}
            <section className="space-y-4">
                <div className="space-y-2">
                    {isVideo && (
                        <div className="flex items-center gap-2">
                            {moduleLabel && (
                                <span className="px-2 py-0.5 bg-secondary-fixed text-on-secondary-fixed text-[10px] font-bold rounded uppercase">
                                    {moduleLabel}
                                </span>
                            )}
                            {partLabel && (
                                <span className="text-on-surface-variant text-xs font-label uppercase tracking-widest">
                                    {partLabel}
                                </span>
                            )}
                        </div>
                    )}
                    {isVideo ? (
                        <h2 className="text-2xl font-headline font-extrabold text-on-surface tracking-tight leading-tight">
                            {title}
                        </h2>
                    ) : (
                        <div className="flex items-center justify-between">
                            <h2 className="font-headline font-bold text-xl text-primary tracking-tight">
                                {title}
                            </h2>
                        </div>
                    )}
                    {description && (
                        <p className="text-on-surface-variant text-sm leading-relaxed max-w-prose">
                            {description}
                        </p>
                    )}
                </div>

                {/* Mark Complete button - video style */}
                {isVideo && (
                    <button className="w-full py-4 rounded-xl bg-gradient-to-br from-primary to-primary-container text-on-primary font-semibold shadow-lg shadow-primary/10 active:scale-[0.98] transition-all flex items-center justify-center gap-2">
                        <MaterialIcon name="check_circle" />
                        完了としてマーク
                    </button>
                )}
            </section>

            {/* PDF-specific: bento quick actions */}
            {!isVideo && (
                <div className="grid grid-cols-2 gap-3">
                    <div className="p-4 bg-surface-container-highest rounded-2xl flex flex-col justify-between aspect-square">
                        <MaterialIcon name="lightbulb" className="text-primary text-3xl" />
                        <div>
                            <p className="font-label font-bold text-xs text-primary uppercase">Insight</p>
                            <p className="text-xs text-on-surface mt-1">重要ポイントを確認できます。</p>
                        </div>
                    </div>
                    <div className="p-4 bg-secondary-fixed/40 rounded-2xl flex flex-col justify-between aspect-square">
                        <MaterialIcon name="auto_awesome" className="text-secondary text-3xl" />
                        <div>
                            <p className="font-label font-bold text-xs text-secondary uppercase">AI Assist</p>
                            <p className="text-xs text-on-surface mt-1">要約を箇条書きで表示します。</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Video-specific: Aha! Moment section */}
            {isVideo && (
                <section className="relative p-6 bg-tertiary-container/10 rounded-2xl overflow-hidden">
                    <div className="absolute top-0 right-0 p-4">
                        <span className="material-symbols-outlined text-tertiary/20 text-6xl rotate-12">
                            lightbulb
                        </span>
                    </div>
                    <div className="relative z-10 space-y-3">
                        <div className="flex items-center gap-2">
                            <span className="px-3 py-1 bg-tertiary-container text-on-tertiary-fixed font-label text-[10px] font-bold rounded-full uppercase tracking-wider">
                                Aha! Moment
                            </span>
                        </div>
                        <h3 className="text-lg font-headline font-bold text-tertiary">重要ポイント</h3>
                        <p className="text-on-tertiary-fixed-variant text-sm leading-relaxed">
                            この講義の「Aha! Moment」は学習データが蓄積されると表示されます。
                        </p>
                    </div>
                </section>
            )}
        </div>
    );
};

export default LectureContent;
