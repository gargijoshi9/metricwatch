from pathlib import Path
from dotenv import load_dotenv
import os

from google import genai

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key)

interaction = client.interactions.create(
    model="gemini-3.5-flash-lite",
    input="Reply with exactly: Gemini connection successful."
)

print(interaction.output_text)