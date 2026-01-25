"use client";

import React, { useState } from 'react';
import { Sliders } from 'lucide-react';

interface FluencySliderProps {
    value: number;
    onChange: (val: number) => void;
}

export default function FluencySlider({ value, onChange }: FluencySliderProps) {
    const getLabel = (val: number) => {
        if (val < 30) return "Beginner (Full Translation)";
        if (val < 70) return "Intermediate (Lexical Swap)";
        return "Advanced (Immersion)";
    };

    return (
        <div className="flex flex-col gap-2 p-4 bg-white rounded-lg shadow-sm border border-gray-200">
            <div className="flex items-center justify-between text-sm font-medium text-gray-700">
                <div className="flex items-center gap-2">
                    <Sliders className="w-4 h-4" />
                    <span>Fluency Level</span>
                </div>
                <span className="text-blue-600 font-bold">{value}%</span>
            </div>

            <input
                type="range"
                min="0"
                max="100"
                value={value}
                onChange={(e) => onChange(Number(e.target.value))}
                className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
            />

            <div className="text-xs text-gray-500 text-center">
                {getLabel(value)}
            </div>
        </div>
    );
}
