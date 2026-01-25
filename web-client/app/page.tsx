"use client";

import React, { useState, useEffect } from "react";
import FluencySlider from "@/components/FluencySlider";
import SplitView from "@/components/SplitView";
import UploadZone from "@/components/UploadZone";
import LanguageSelector from "@/components/LanguageSelector";

export default function Home() {
  const [fluency, setFluency] = useState(50);
  const [translatedText, setTranslatedText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [fileUrl, setFileUrl] = useState<string | null>(null);
  const [targetLang, setTargetLang] = useState("es");

  // Mock Text Data (Dynamic based on Lang could be added here)
  const textEnglish = "The patient shows signs of severe hypertension.";
  const textSpanish = "El paciente muestra signos de hipertensión severa.";
  const textMixed = "The <span class='text-blue-600 font-bold'>paciente</span> shows <span class='text-blue-600 font-bold'>signos</span> of severe <span class='text-blue-600 font-bold'>hipertensión</span>.";

  // Cleanup object URL
  useEffect(() => {
    return () => {
      if (fileUrl) URL.revokeObjectURL(fileUrl);
    };
  }, [fileUrl]);

  const handleFileSelect = (selectedFile: File) => {
    setFile(selectedFile);
    const url = URL.createObjectURL(selectedFile);
    setFileUrl(url);
  };

  useEffect(() => {
    // Debounce or trigger logic
    const fetchTranslation = async () => {
      if (!file || !targetLang) return;

      const formData = new FormData();
      formData.append("file", file);
      formData.append("target_lang", targetLang);
      formData.append("fluency", fluency.toString());

      try {
        setTranslatedText("Translating... (Calling Backend)");
        const response = await fetch("http://localhost:8000/translate", {
          method: "POST",
          body: formData,
        });

        if (response.ok) {
          const data = await response.json();
          setTranslatedText(data.translated_text);
        } else {
          const err = await response.text();
          setTranslatedText(`Error: ${err}`);
        }
      } catch (error) {
        setTranslatedText(`Connection Error: Ensure Backend is running on Port 8000. ${error}`);
      }
    };

    if (file) {
      // Simple debounce could go here, for now direct call on change
      // To avoid spamming on slider drag, maybe add a "Translate" button or debounce?
      // Prompt implies active interactivity. Debounce is better.
      const timer = setTimeout(() => fetchTranslation(), 800);
      return () => clearTimeout(timer);
    }
  }, [fluency, targetLang, file]);

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col font-sans">
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between shadow-sm sticky top-0 z-10">
        <h1 className="text-xl font-bold text-gray-800 flex items-center gap-2">
          <span className="text-blue-600">Polyglot</span>Secure
        </h1>
        <div className="flex items-center gap-4">
          <LanguageSelector selected={targetLang} onSelect={setTargetLang} />
          <div className="text-xs text-gray-500 bg-gray-100 px-2 py-1 rounded">Gemini Edition</div>
        </div>
      </header>

      <main className="flex-1 p-6 flex flex-col gap-6">
        {/* State 1: Upload */}
        {!fileUrl && (
          <div className="flex-1 flex flex-col items-center justify-center animate-in fade-in zoom-in-95 duration-500">
            <div className="text-center mb-8">
              <h2 className="text-2xl font-semibold text-gray-800 mb-2">Upload a Document</h2>
              <p className="text-gray-500">Select a PDF to begin the translation process.</p>
            </div>
            <UploadZone onFileSelect={handleFileSelect} />
            {/* Fallback for demo */}
            <button
              onClick={() => setFileUrl("/sample.pdf")}
              className="mt-8 text-sm text-blue-600 hover:text-blue-800 underline"
            >
              Or use demo sample
            </button>
          </div>
        )}

        {/* State 2: Workspace */}
        {fileUrl && (
          <>
            <section className="w-full max-w-2xl mx-auto animate-in fade-in slide-in-from-bottom-4 duration-500">
              <FluencySlider value={fluency} onChange={setFluency} />
            </section>

            <section className="flex-1 animate-in fade-in zoom-in-95 duration-500">
              <SplitView
                originalPdfUrl={fileUrl}
                translatedText={translatedText}
              />
            </section>

            <div className="flex justify-center pb-4">
              <button
                onClick={() => { setFile(null); setFileUrl(null); }}
                className="text-sm text-gray-400 hover:text-red-500 transition-colors"
              >
                Upload different file
              </button>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
