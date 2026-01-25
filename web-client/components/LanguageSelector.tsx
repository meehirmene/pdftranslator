"use client";

import React from 'react';
import { Languages } from 'lucide-react';

interface LanguageSelectorProps {
    selected: string;
    onSelect: (lang: string) => void;
}

const LANGUAGES = [
    { code: "es", name: "Spanish" },
    { code: "fr", name: "French" },
    { code: "de", name: "German" },
    { code: "it", name: "Italian" },
    { code: "pt", name: "Portuguese" },
    { code: "zh", name: "Chinese (Simplified)" },
    { code: "ja", name: "Japanese" },
];

export default function LanguageSelector({ selected, onSelect }: LanguageSelectorProps) {
    return (
        <div className="flex items-center gap-2 bg-white p-2 rounded-lg border border-gray-200">
            <Languages className="w-4 h-4 text-gray-500" />
            <select
                value={selected}
                onChange={(e) => onSelect(e.target.value)}
                className="text-sm text-gray-700 bg-transparent border-none outline-none focus:ring-0 cursor-pointer min-w-[120px]"
            >
                {LANGUAGES.map((lang) => (
                    <option key={lang.code} value={lang.code}>
                        {lang.name}
                    </option>
                ))}
            </select>
        </div>
    );
}
