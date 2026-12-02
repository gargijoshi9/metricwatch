from dotenv import load_dotenv
from pathlib import Path
import os

from google import genai

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("API key not loaded")

client = genai.Client(api_key=api_key)

print("Fetching available Gemini models...\n")

for model in client.models.list():
    actions = model.supported_actions or []

    if "generateContent" in actions:
        print(model.name)