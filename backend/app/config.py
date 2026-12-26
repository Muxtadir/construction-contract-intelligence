import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("SITECLAUSE_DATA_DIR", ROOT / "backend" / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = Path(os.getenv("SITECLAUSE_DB", DATA_DIR / "siteclause.sqlite3"))
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LLM_MODEL = os.getenv("SITECLAUSE_LLM_MODEL", "llama2:latest")
EMBED_MODEL = os.getenv("SITECLAUSE_EMBED_MODEL", "nomic-embed-text:latest")
INFERENCE_PROVIDER = os.getenv("SITECLAUSE_PROVIDER", "auto")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
EMBEDDING_API_URL = os.getenv("EMBEDDING_API_URL", "")
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", "")
DEMO_MODE = os.getenv("SITECLAUSE_DEMO_MODE", "true").lower() == "true"
PUBLIC_ORIGIN = os.getenv("PUBLIC_ORIGIN", "")
MAX_QUERY_CHARS = int(os.getenv("SITECLAUSE_MAX_QUERY_CHARS", "1200"))
MAX_UPLOAD_BYTES = int(os.getenv("SITECLAUSE_MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
