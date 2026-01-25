import os
import sys
import json
from typing import Dict, Any, Optional

# Robust imports
try:
    from fastapi import FastAPI, HTTPException, UploadFile, File, Form
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
except ImportError:
    print("Warning: FastAPI missing. Using mocks.")
    import unittest.mock as mock
    FastAPI = mock.Mock()
    FastAPI.return_value = mock.Mock()
    BaseModel = object
    HTTPException = Exception
    UploadFile = mock.Mock()
    File = mock.Mock()
    Form = mock.Mock()

try:
    import google.generativeai as genai
except ImportError:
    import unittest.mock as mock
    genai = mock.Mock()
    genai.configure = mock.Mock()

# Import Middleware & Services
# Appending root to path to import sibling modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from middleware.budget_manager import BudgetManager, BudgetExceededException
    # Handle hyphenated directory import
    import importlib.util
    spec = importlib.util.spec_from_file_location("redactor_gemini", 
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "security-core", "redactor_gemini.py"))
    redactor_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(redactor_module)
    SecurityCoreGemini = redactor_module.SecurityCoreGemini
except ImportError as e:
    print(f"Import Error: {e}")
    # Fallback/Mock for standalone testing
    BudgetManager = mock.Mock()
    SecurityCoreGemini = mock.Mock()

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = FastAPI()

# Enable CORS for Frontend
if getattr(app, "add_middleware", None):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"], # Allow all for dev
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

budget_manager = BudgetManager()
redactor = SecurityCoreGemini()

# Configure GenAI
api_key = os.getenv("GOOGLE_API_KEY")
if api_key:
    genai.configure(api_key=api_key)

class TranslationRequest(BaseModel):
    text: str
    target_lang: str
    fluency_level: int

@app.post("/translate")
async def translate_text(
    file: UploadFile = File(...),
    target_lang: str = Form(...),
    fluency: int = Form(...)
) -> Dict[str, str]:
    """
    Orchestrates the translation pipeline:
    1. Parse PDF
    2. Budget Check
    3. Redaction (Service A)
    4. Translation (Gemini)
    5. Re-identification (Service A)
    """
    try:
        # 0. Parse PDF
        text = ""
        if file.content_type == "application/pdf":
            try:
                from pypdf import PdfReader
                reader = PdfReader(file.file)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
            except ImportError:
                # Fallback if pypdf missing in runtime (though installed)
                text = "Error: pypdf not installed. Cannot parse PDF."
            except Exception as e:
                text = f"Error parsing PDF: {str(e)}"
        else:
            # Fallback for text files
            content = await file.read()
            text = content.decode("utf-8")

        if not text.strip():
            return {"translated_text": "[Error] Could not extract text from file."}

        budget_manager.check_budget()
        
        # 1. Redaction (The Gatekeeper)
        redacted_text, token_map = redactor.redact(text)
        
        # 2. Translation Context
        instruction = f"Translate the following text to {target_lang}."
        if fluency < 30:
            instruction += " Use simple, beginner-friendly language. Provide full translation."
        elif fluency < 70:
            instruction += " Use a 'Lexical Substitution' mixed-language approach. Replace only nouns and verbs with the target language. Keep grammar in original language. Wrap translated words in <span class='text-blue-600 font-bold'> tags."
        else:
            instruction += " Use advanced, native-level fluency."

        prompt = f"""
        {instruction}
        
        Input Text (Redacted):
        "{redacted_text}"
        
        Note: Do NOT translate the tokens like <<PERSON_1>>. Keep them exactly as is.
        """
        
        # 3. Call Gemini for Translation
        print(f"Starting Translation to {target_lang}...")
        # Using 2.0 Flash to bypass 2.5 Daily Quota limit
        model = genai.GenerativeModel('models/gemini-2.0-flash')
        
        import time
        max_retries = 3
        response = None
        
        for attempt in range(max_retries):
            try:
                response = model.generate_content(prompt)
                print("Translation successful (Gemini response received).")
                break
            except Exception as e:
                # Handle Rate Limit (429) via SDK ("429" or "ResourceExhausted")
                print(f"Translation Attempt {attempt+1} failed: {e}")
                if "429" in str(e) or "quota" in str(e).lower() or "resource exhausted" in str(e).lower():
                    if attempt < max_retries - 1:
                        wait = (attempt + 1) * 2  # 2s, 4s, 6s
                        print(f"Quota exceeded. Retrying in {wait}s...")
                        time.sleep(wait)
                        continue
                raise e
        
        # Track Usage
        usage = response.usage_metadata
        if usage:
            budget_manager.track_usage("gemini-flash-latest", usage.prompt_token_count, usage.candidates_token_count)
            
        translated_redacted_text = response.text
        
        # 4. Re-identification
        print("Re-identifying PII...")
        final_text = redactor.reidentify(translated_redacted_text, token_map)
        print("Pipeline Complete. Returning result.")
        
        return {"translated_text": final_text}

    except BudgetExceededException as e:
        raise HTTPException(status_code=402, detail=str(e))
    except Exception as e:
        print(f"Error during translation: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "Context Engine (Orchestrator)"}
