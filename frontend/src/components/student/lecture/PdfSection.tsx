import React, { useState, useRef, useCallback } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import "react-pdf/dist/Page/AnnotationLayer.css";
import "react-pdf/dist/Page/TextLayer.css";
import { toast } from "react-toastify";
import MaterialIcon from "../../ui/MaterialIcon";
import { postDocumentProgress } from "../../../api/studentLectureApi";

pdfjs.GlobalWorkerOptions.workerSrc = new URL(
    "pdfjs-dist/build/pdf.worker.min.mjs",
    import.meta.url,
).toString();

type PdfSectionProps = {
    documentUrl?: string;
    title: string;
    loading?: boolean;
    lectureKey?: string;
    onAutoComplete?: () => void;
};

const PdfSection: React.FC<PdfSectionProps> = ({
    documentUrl,
    title,
    loading,
    lectureKey,
    onAutoComplete,
}) => {
    const [numPages, setNumPages] = useState<number>(0);
    const [currentPage, setCurrentPage] = useState(1);
    const [scale, setScale] = useState(1.0);
    const [pageWidth, setPageWidth] = useState<number | undefined>(undefined);
    const containerRef = useRef<HTMLDivElement>(null);
    const autoCompletedRef = useRef<boolean>(false);

    const onDocumentLoadSuccess = useCallback(({ numPages }: { numPages: number }) => {
        setNumPages(numPages);
        setCurrentPage(1);
        autoCompletedRef.current = false;
        if (containerRef.current) {
            setPageWidth(containerRef.current.clientWidth);
        }
    }, []);

    const handlePageChange = useCallback(async (newPage: number) => {
        setCurrentPage(newPage);
        if (
            !autoCompletedRef.current &&
            lectureKey &&
            numPages > 0 &&
            newPage >= numPages
        ) {
            autoCompletedRef.current = true;
            try {
                const result = await postDocumentProgress(lectureKey, newPage, numPages);
                if (result.isAutoCompleted) {
                    toast.success("ドキュメントが自動完了しました");
                    onAutoComplete?.();
                }
            } catch (error) {
                console.error("Failed to post document progress:", error);
                autoCompletedRef.current = false;
                // 最終ページ到達は明示的なユーザー操作なので、失敗をユーザーへ通知する。
                toast.error("進捗の保存に失敗しました");
            }
        }
    }, [lectureKey, numPages, onAutoComplete]);

    // Loading state
    if (loading) {
        return (
            <section className="relative group px-4 mt-4">
                <div className="bg-surface-container-low rounded-xl overflow-hidden shadow-sm border border-outline-variant/10">
                    <div className="relative aspect-[3/4] w-full bg-white flex items-center justify-center">
                        <div className="text-center text-outline">
                            <MaterialIcon name="hourglass_empty" size="xl" className="animate-pulse" />
                            <p className="text-sm font-body mt-2">PDFを読み込み中...</p>
                        </div>
                    </div>
                </div>
            </section>
        );
    }

    // No URL state
    if (!documentUrl) {
        return (
            <section className="relative group px-4 mt-4">
                <div className="bg-surface-container-low rounded-xl overflow-hidden shadow-sm border border-outline-variant/10">
                    <div className="relative aspect-[3/4] w-full bg-white flex items-center justify-center">
                        <div className="text-center text-outline">
                            <MaterialIcon name="error_outline" size="xl" />
                            <p className="text-sm font-body mt-2">ドキュメントが利用できません</p>
                        </div>
                    </div>
                </div>
            </section>
        );
    }

    return (
        <section className="relative group px-4 mt-4">
            <div className="bg-surface-container-low rounded-xl overflow-hidden shadow-sm border border-outline-variant/10">
                <div
                    ref={containerRef}
                    className="relative w-full bg-white overflow-auto max-h-[70vh]"
                >
                    <Document
                        file={documentUrl}
                        onLoadSuccess={onDocumentLoadSuccess}
                        loading={
                            <div className="aspect-[3/4] w-full flex items-center justify-center">
                                <div className="text-center text-outline">
                                    <MaterialIcon name="hourglass_empty" size="xl" className="animate-pulse" />
                                    <p className="text-sm font-body mt-2">PDFを読み込み中...</p>
                                </div>
                            </div>
                        }
                        error={
                            <div className="aspect-[3/4] w-full flex items-center justify-center">
                                <div className="text-center text-outline">
                                    <MaterialIcon name="error_outline" size="xl" />
                                    <p className="text-sm font-body mt-2">PDFの読み込みに失敗しました</p>
                                </div>
                            </div>
                        }
                    >
                        <Page
                            pageNumber={currentPage}
                            width={pageWidth ? pageWidth * scale : undefined}
                            renderTextLayer={false}
                            renderAnnotationLayer={false}
                        />
                    </Document>

                    {/* PDF Overlay Controls */}
                    <div className="absolute top-4 right-4 flex flex-col gap-2 z-10">
                        <button
                            onClick={() => setScale((s) => Math.min(2.5, s + 0.25))}
                            className="p-2 bg-white/90 backdrop-blur rounded-lg shadow-sm text-primary hover:bg-white transition-colors"
                            title="ズームイン"
                        >
                            <MaterialIcon name="zoom_in" />
                        </button>
                        <button
                            onClick={() => setScale((s) => Math.max(0.5, s - 0.25))}
                            className="p-2 bg-white/90 backdrop-blur rounded-lg shadow-sm text-primary hover:bg-white transition-colors"
                            title="ズームアウト"
                        >
                            <MaterialIcon name="zoom_out" />
                        </button>
                        <a
                            href={documentUrl}
                            download={title}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="p-2 bg-white/90 backdrop-blur rounded-lg shadow-sm text-primary hover:bg-white transition-colors"
                            title="ダウンロード"
                        >
                            <MaterialIcon name="download" />
                        </a>
                    </div>

                    {/* Page Indicator */}
                    {numPages > 0 && (
                        <div className="absolute bottom-4 left-1/2 -translate-x-1/2 bg-on-surface/80 backdrop-blur text-white px-4 py-1 rounded-full text-xs font-label flex items-center gap-2 z-10">
                            <button
                                onClick={() => handlePageChange(Math.max(1, currentPage - 1))}
                                disabled={currentPage <= 1}
                                className="disabled:opacity-40"
                            >
                                <MaterialIcon name="chevron_left" size="sm" />
                            </button>
                            <span>{currentPage} / {numPages}</span>
                            <button
                                onClick={() => handlePageChange(Math.min(numPages, currentPage + 1))}
                                disabled={currentPage >= numPages}
                                className="disabled:opacity-40"
                            >
                                <MaterialIcon name="chevron_right" size="sm" />
                            </button>
                        </div>
                    )}
                </div>
            </div>
            {/* Decorative background element */}
            <div className="absolute -z-10 top-4 -right-2 w-full h-full bg-secondary-fixed/30 rounded-xl" />
        </section>
    );
};

export default PdfSection;
