import os

from dotenv import load_dotenv
from google import genai

def main():
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        raise SystemExit("Set GEMINI_API_KEY in backend/.env first.")
    with genai.Client(api_key=os.environ["GEMINI_API_KEY"]) as client:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            contents="Antworte ausschließlich mit: SitePilot AI funktioniert."
        )
        print(response.text)


if __name__ == "__main__":
    main()
