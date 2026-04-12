import React, { useState } from "react";
import MaterialIcon from "../../ui/MaterialIcon";

type PdfSectionProps = {
    thumbnailUrl?: string;
    title: string;
};

const PdfSection: React.FC<PdfSectionProps> = ({ thumbnailUrl, title }) => {
    const [currentPage, setCurrentPage] = useState(1);
    const totalPages = 1; // Will be dynamic when PDF viewer is integrated

    return (
        <section className="relative group px-4 mt-4">
            <div className="bg-surface-container-low rounded-xl overflow-hidden shadow-sm border border-outline-variant/10">
                <div className="relative aspect-[3/4] w-full bg-white">
                    {thumbnailUrl ? (
                        <img
                            alt={title}
                            className="w-full h-full object-cover opacity-90"
                            src={thumbnailUrl}
                        />
                    ) : (
                        <div className="w-full h-full flex items-center justify-center bg-surface-container">
                            <div className="text-center text-outline">
                                <MaterialIcon name="description" size="xl" />
                                <p className="text-sm font-body mt-2">PDFを読み込み中...</p>
                            </div>
                        </div>
                    )}

                    {/* PDF Overlay Controls */}
                    <div className="absolute top-4 right-4 flex flex-col gap-2">
                        <button className="p-2 bg-white/90 backdrop-blur rounded-lg shadow-sm text-primary hover:bg-white transition-colors">
                            <MaterialIcon name="zoom_in" />
                        </button>
                        <button className="p-2 bg-white/90 backdrop-blur rounded-lg shadow-sm text-primary hover:bg-white transition-colors">
                            <MaterialIcon name="download" />
                        </button>
                    </div>

                    {/* Page Indicator */}
                    <div className="absolute bottom-4 left-1/2 -translate-x-1/2 bg-on-surface/80 backdrop-blur text-white px-4 py-1 rounded-full text-xs font-label flex items-center gap-2">
                        <button
                            onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                            disabled={currentPage <= 1}
                            className="disabled:opacity-40"
                        >
                            <MaterialIcon name="chevron_left" size="sm" />
                        </button>
                        <span>{currentPage} / {totalPages}</span>
                        <button
                            onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                            disabled={currentPage >= totalPages}
                            className="disabled:opacity-40"
                        >
                            <MaterialIcon name="chevron_right" size="sm" />
                        </button>
                    </div>
                </div>
            </div>
            {/* Decorative background element */}
            <div className="absolute -z-10 top-4 -right-2 w-full h-full bg-secondary-fixed/30 rounded-xl" />
        </section>
    );
};

export default PdfSection;
