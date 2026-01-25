import os
import json
# import google.generativeai as genai # Moved to try-except block below
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(): pass

from typing import Tuple, Dict

# Adjust path to import middleware if running from root or sub-module
try:
    from middleware.budget_manager import BudgetManager, BudgetExceededException
except ImportError:
    import sys
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from middleware.budget_manager import BudgetManager, BudgetExceededException

# Load env
load_dotenv()

# Mock import if missing
try:
    import google.generativeai as genai
except ImportError:
    print("Warning: google-generativeai not found. Running in partial mock mode.")
    import unittest.mock as mock
    genai = mock.Mock()
    genai.configure = mock.Mock()


class SecurityCoreGemini:
    def __init__(self):
        self.api_key = os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
             print("WARNING: GOOGLE_API_KEY not found in environment.")
        
        genai.configure(api_key=self.api_key)
        self.budget_manager = BudgetManager()
        self.model_name = 'models/gemini-2.0-flash'
        self.model = genai.GenerativeModel(self.model_name)

    def _get_fallback_model(self, current_model: str) -> str:
        # Fallback chain: Flash Latest -> 2.0 Flash -> Pro Latest
        fallbacks = {
            'gemini-flash-latest': 'models/gemini-2.0-flash',
            'models/gemini-2.0-flash': 'gemini-pro-latest'
        }
        return fallbacks.get(current_model)
        
    def redact(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        Uses Gemini 1.5 Flash to redact PII and return a token map.
        """
        # 1. Budget Check
        self.budget_manager.check_budget()
        
        # 2. Construct Prompt
        system_instruction = """
        You are a Privacy Guard. Your goal is to redact ALL Personally Identifiable Information (PII) from the text.
        PII includes: Names, Email Addresses, Phone Numbers, SSNs, Credit Card Numbers, Physical Addresses.
        
        Instructions:
        1. Replace each PII entity with a unique token format: <<ENTITY_TYPE_ID>> (e.g., <<PERSON_1>>, <<EMAIL_2>>).
        2. Create a mapping of these tokens to the original values.
        3. Return the result strictly as a JSON object with keys: "redacted_text" and "token_map".
        """
        
        prompt = f"""{system_instruction}
        
        Input Text:
        "{text}"
        
        JSON Response:
        """
        
        # 3. Estimate Cost (Rough calculation)
        # 1 char ~= 0.25 tokens (very rough, safety margin)
        estimated_input_tokens = len(prompt) // 4 
        
        # 4. Call Model
        # 4. Call Model with Retry Logic
        max_retries = 3
        current_try = 0
        
        while current_try < max_retries:
            try:
                print(f"Redacting with {self.model_name}...")
                response = self.model.generate_content(prompt, generation_config={"response_mime_type": "application/json"})
                usage = response.usage_metadata
                
                # Track Usage
                in_tok = usage.prompt_token_count if usage else estimated_input_tokens
                out_tok = usage.candidates_token_count if usage else 100
                
                self.budget_manager.track_usage(self.model_name, in_tok, out_tok)
                
                # 5. Parse Output
                text_response = response.text
                if text_response.startswith("```"):
                    text_response = text_response.strip("`")
                    if text_response.startswith("json"):
                        text_response = text_response[4:]
                
                try:
                    result = json.loads(text_response)
                except json.JSONDecodeError:
                    print(f"JSON Decode Error. Raw Response: {text_response}")
                    # If JSON fails, maybe the model is bad? Retry with fallback?
                    # usually just a prompt issue, but let's re-raise to hit catch block if we want to change strategy
                    # For now just raise to trigger fallback if strictly needed, or just fail.
                    # Let's try only falling back on API errors.
                    raise

                return result.get("redacted_text", text), result.get("token_map", {})
            
            except Exception as e:
                print(f"Error during redaction with {self.model_name}: {e}")
                
                # Check for 404 or specific API errors to trigger fallback
                if "404" in str(e) or "not found" in str(e).lower() or "resource exhausted" in str(e).lower():
                     fallback = self._get_fallback_model(self.model_name)
                     if fallback:
                         print(f"Falling back to {fallback}...")
                         self.model_name = fallback
                         self.model = genai.GenerativeModel(self.model_name)
                         current_try += 1
                         continue
                
                # If no fallback or unknown error, raise
                raise RuntimeError(f"Redaction failed: {e}") from e

    def reidentify(self, redacted_text: str, token_map: Dict[str, str]) -> str:
        """
        Restores PII into the redacted text using the local token map.
        """
        restored_text = redacted_text
        # Sort tokens by length (descending) to prevent partial replacement if tokens overlap (rare but possible)
        for token, original_value in sorted(token_map.items(), key=lambda x: len(x[0]), reverse=True):
            restored_text = restored_text.replace(token, original_value)
        return restored_text

if __name__ == "__main__":
    # Mock Test
    print("Testing SecurityCoreGemini...")
    
    # Mocking genai for local test without API key
    import unittest.mock as mock
    
    # If no API key, patch the generate_content to simulate a response
    if not os.getenv("GOOGLE_API_KEY"):
        print("No API Key detected. Using Mock Mode.")
        
        # We can't use mock.patch on 'google.generativeai' if it doesn't exist.
        # But we already mocked 'genai' globally if import failed.
        # If import SUCCEEDED but key is missing, we might want to mock the model instance.
        
        core = SecurityCoreGemini()
        
        # Mock Response
        mock_response = mock.Mock()
        mock_response.text = json.dumps({
            "redacted_text": "Contact <<PERSON_1>> at <<EMAIL_1>>.",
            "token_map": {"<<PERSON_1>>": "John Doe", "<<EMAIL_1>>": "john@doe.com"}
        })
        mock_response.usage_metadata.prompt_token_count = 50
        mock_response.usage_metadata.candidates_token_count = 50
        
        # Determine where to attach the mock
        if isinstance(core.model, mock.Mock):
            core.model.generate_content.return_value = mock_response
        else:
            # If real model object, we need to swap it or patch it. 
            # Since we didn't provide a key, real model init probably failed or warned?
            # Actually genai.GenerativeModel(...) would default to global key.
            # Let's force swap for safety in this test script.
            core.model = mock.Mock()
            core.model.generate_content.return_value = mock_response
        
        text = "Contact John Doe at john@doe.com."
        redacted, map_data = core.redact(text)
        
        print(f"Original: {text}")
        print(f"Redacted: {redacted}")
        print(f"Map: {map_data}")
        
        restored = core.reidentify(redacted, map_data)
        print(f"Restored: {restored}")
