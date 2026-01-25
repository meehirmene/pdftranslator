"use client";

import React, { useState, useEffect } from 'react';
import { pdfjs } from 'react-pdf';
import dynamic from 'next/dynamic';
import 'react-pdf/dist/Page/AnnotationLayer.css';
import 'react-pdf/dist/Page/TextLayer.css';

// Configure worker globally
pdfjs.GlobalWorkerOptions.workerSrc = `/pdf.worker.min.js`;

// Dynamically import React-PDF components to avoid SSR issues
const Document = dynamic(() => import('react-pdf').then(mod => mod.Document), {
    ssr: false,
    loading: () => <p>Loading PDF Viewer...</p>,
});
const Page = dynamic(() => import('react-pdf').then(mod => mod.Page), {
    ssr: false,
});

interface SplitViewProps {
    originalPdfUrl: string;
    translatedText: string;
}

export default function SplitView({ originalPdfUrl, translatedText }: SplitViewProps) {
    const [numPages, setNumPages] = useState<number | null>(null);

    function onDocumentLoadSuccess({ numPages }: { numPages: number }) {
        setNumPages(numPages);
    }

    return (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 h-[calc(100vh-140px)]">
            {/* Left Panel: Original PDF */}
            <div className="bg-gray-100 rounded-xl overflow-hidden shadow-inner flex flex-col border border-gray-300">
                <div className="bg-gray-200 px-4 py-2 text-xs font-bold text-gray-600 uppercase tracking-wider border-b border-gray-300">
                    Original Document
                </div>
                <div className="flex-1 overflow-auto p-4 flex justify-center items-start bg-gray-50/50">
                    <div className="shadow-lg">
                        <Document
                            file={originalPdfUrl}
                            onLoadSuccess={onDocumentLoadSuccess}
                            className="flex flex-col gap-4"
                            onLoadError={(error) => console.error("PDF Load Error:", error)}
                            error={<div className="p-4 text-red-500">Failed to load PDF. Check console.</div>}
                        >
                            {/* Render first page only for demo, or map all */}
                            <Page pageNumber={1} renderTextLayer={false} renderAnnotationLayer={false} width={400} />
                        </Document>
                    </div>
                </div>
            </div>

            {/* Right Panel: Interactive Translation */}
            <div className="bg-white rounded-xl overflow-hidden shadow-sm border border-gray-200 flex flex-col">
                <div className="bg-blue-50 px-4 py-2 text-xs font-bold text-blue-800 uppercase tracking-wider border-b border-blue-100 flex justify-between items-center">
                    <span>Interactive Translation</span>
                    <span className="text-[10px] bg-blue-200 px-2 py-0.5 rounded-full text-blue-800">Gemini Pro 1.5</span>
                </div>
                <div className="flex-1 overflow-auto p-6 prose prose-blue max-w-none font-serif leading-relaxed"
                    dangerouslySetInnerHTML={{ __html: translatedText }}
                />
            </div>
        </div>
    );
}
