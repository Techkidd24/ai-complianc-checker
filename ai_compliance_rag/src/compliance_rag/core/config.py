import os
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

class Settings(BaseModel):
    openai_api_key: str = os.environ.get("OPENAI_API_KEY", "")
    embed_model: str = os.environ.get("EMBED_MODEL", "all-MiniLM-L6-v2")
    chat_model: str = os.environ.get("CHAT_MODEL", "gpt-4o-mini")

settings = Settings()
