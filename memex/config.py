import os
import sys
import pathlib

if getattr(sys, 'frozen', False):
    BUNDLE_DIR = pathlib.Path(sys._MEIPASS)
    BASE_DIR = pathlib.Path(sys.executable).parent
else:
    BUNDLE_DIR = pathlib.Path(__file__).parent.parent
    BASE_DIR = pathlib.Path(__file__).parent.parent

DB_DIR = BASE_DIR / "chroma_db"
WATCH_DIR = pathlib.Path.home() # Scanning starting from User Home as 'whole system' representation
UI_DIR = BUNDLE_DIR / "ui"

# For LLM inference via Ollama
OLLAMA_URL = "http://localhost:11434/api/generate"
# Fast model choice for live demos
LLM_MODEL = "tinyllama"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

CHUNK_SIZE = 250
CHUNK_OVERLAP = 50
