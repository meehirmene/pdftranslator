# Project Polyglot Secure (Gemini Edition) - Architecture

## Master Mission
A production-ready PDF translation app prioritizing **Security, Layout, and Pedagogical Learning** using the **Google Gemini Stack**.

## 1. The Security-First Pipeline
**Constraint**: All text must be redacted (or trusted) before deep processing.
**Financial Guardrail**: Hard cap of $20.00 USD enforced by `BudgetManager`.

### Data Flow
1.  **User Upload** -> **Budget Check** (Stop if > $20).
2.  **Service A (Security Core)**: 
    - Input: Raw PDF Text/Image.
    - Action: **Redact** using `gemini-1.5-flash` ("Replace PII with tokens").
    - Storage: Local Token Map `{ "<<PERSON_1>>": "John Doe" }`.
3.  **Service D (Context Engine)**:
    - Input: *Redacted* Full Text.
    - Action: **Glossary Gen** using `gemini-1.5-pro` (2M Context).
4.  **Translation**:
    - Action: Translate Redacted Text using Glossary.
5.  **Service A (Re-Identification)**:
    - Action: Swap tokens back to PII locally.
6.  **Service B (Visual Twin)**:
    - Action: `gemini-1.5-flash` (Vision) extracts Layout.
    - Action: In-paint (erase) original text.
    - Action: Draw Translated (Re-identified) text on clean image.
7.  **Service C (Frontend)**:
    - Display Split-View.
    - Active Learning: Fluency Slider (0-100%).

## 2. Directory Structure & Services
- **/security-core**: Service A. Handlers for Redaction/Re-ID.
- **/vision-engine**: Service B. Layout extraction & PDF/Image manip.
- **/web-client**: Service C. Next.js Frontend.
- **/context-api**: Service D. FastAPI Backend for Context/RAG.
- **/middleware**: Shared utilities like `budget_manager.py`.

## 3. Technology Stack (Google Native)
- **AI Models**: 
    - `gemini-1.5-flash`: High speed Vision, Redaction.
    - `gemini-1.5-pro`: Deep Context, Glossary, Pedagogical nuances.
- **SDK**: `google-generativeai` (Python).
- **Backend**: FastAPI.
- **Frontend**: Next.js, Tailwind CSS.
