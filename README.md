# UAB Sveikata — Weekly Exercise Plan (Streamlit)

This project provides a small Streamlit web app that recommends a week-long exercise plan based on user inputs (age, known health issues, available exercise time per week, and goal).

Features
- Streamlit-based UI
- Attempts to use Ollama (gemma3:4b) to generate a personalized plan. Falls back to a local generator if Ollama is not available.
- Uses the latest Bootstrap via CDN for styling in the rendered page

Files
- `app.py` — Streamlit application
- `requirements.txt` — Python dependencies (Streamlit)

Setup
1. (Optional) Install Ollama and the `gemma3:4b` model if you want live model responses. Follow instructions at https://ollama.com.
2. Install Python dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run the app

```bash
streamlit run app.py
```

Notes
- The app will try to call the `ollama` CLI (must be on PATH) with the `gemma3:4b` model. If that call fails, the app uses a built-in fallback plan generator.
- The displayed plan strictly starts with the text: `[Hi! This is "UAB Sveikata".]` and strictly ends with the required disclaimer.

Legal / Medical disclaimer
This tool provides general suggestions and is not a substitute for a healthcare professional. Always consult a doctor before starting a new exercise program.
