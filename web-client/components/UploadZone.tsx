"use client";

import React, { useCallback } from 'react';
import { UploadCloud } from 'lucide-react';

interface UploadZoneProps {
    onFileSelect: (file: File) => void;
}

export default function UploadZone({ onFileSelect }: UploadZoneProps) {
    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            const file = e.target.files[0];
            if (file.type === "application/pdf") {
                onFileSelect(file);
            } else {
                alert("Please upload a valid PDF file.");
            }
        }
    };

    return (
        <div className="w-full max-w-2xl mx-auto">
            <label
                htmlFor="pdf-upload"
                className="flex flex-col items-center justify-center w-full h-32 border-2 border-gray-300 border-dashed rounded-lg cursor-pointer bg-gray-50 hover:bg-gray-100 transition-colors"
            >
                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                    <UploadCloud className="w-8 h-8 mb-2 text-gray-500" />
                    <p className="text-sm text-gray-500 font-medium">Click to upload PDF</p>
                    <p className="text-xs text-gray-400">PDF (Max 10MB)</p>
                </div>
                <input
                    id="pdf-upload"
                    type="file"
                    className="hidden"
                    accept="application/pdf"
                    onChange={handleFileChange}
                />
            </label>
        </div>
    );
}
