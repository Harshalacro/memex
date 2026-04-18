# Memex: Personal Context Search Engine

Memex is a 100% offline, privacy-first desktop application that allows you to semantically search and "chat" with your personal PDFs and notes. It runs entirely on your local machine, ensuring your sensitive data never touches the cloud.

---

## 🛠️ Infrastructure & Tech Stack

The architecture is designed to be completely self-contained. 

| Component | Technology | Description |
| :--- | :--- | :--- |
| **Frontend UI** | `PyWebView` (HTML/CSS/JS) | Renders a frameless, modern desktop GUI using native Chromium/Edge web rendering engines.
| **Vector Database** | `ChromaDB` (Embedded) | Stores mathematical embeddings of your text. Runs entirely inside Python as local files.
| **Local LLM** | `Ollama` | An external host that runs Llama-based AI models completely offline on your CPU/GPU.
| **Embeddings** | `sentence-transformers` | Converts text chunks into vector arrays to identify semantic similarities.
| **Watcher** | `watchdog` | Listens to your background file system for new or modified PDFs and auto-updates the DB.

---

## 📦 What Do You Actuall Need To Download?

A common question is: *"Do I need to download and install a ChromaDB server application?"*

**No. You do not need to download or install ChromaDB manually.** 
ChromaDB in this project runs in **Embedded Mode**. When you run `pip install chromadb`, Python downloads the database engine as a regular code library. It acts just like SQLite—it creates a hidden folder (`chroma_db`) right next to your application script to securely store its data locally. There is no separate server program you have to run.

**However, you DO need to download Ollama.**
Because large language models (LLMs) are massive, they require a dedicated model runner.

### 1. External Prerequisites
You must install **Ollama** on your computer before running Memex.
1. Download and install from [ollama.com](https://ollama.com/)
2. Open your command prompt/terminal and download the fast, lightweight AI model the app expects by running:
   ```bash
   ollama pull tinyllama
   ```
*(Keep the Ollama app running in the background. It listens on `localhost:11434`)*

### 2. Python Packages
You need Python 3.9+ installed. Open your terminal in the project folder and install the dependencies:
```bash
pip install chromadb sentence-transformers pypdf watchdog pywebview requests
```

---

## 🚀 Running The Application

Once your dependencies are installed and Ollama is running in the background, you can launch the app.

**Development Run:**
```bash
python memex/app.py
```

**To Build the Windows Executable (.exe):**
If you want to package the app into a double-clickable Windows `.exe` so you don't need to run Python ever again, use the custom build script:
```bash
pip install pyinstaller
python build.py
```
*Your final packaged app will appear inside the `dist/memex_app/` folder.*

---

## 🧠 How The Architecture Works (The Pipeline)

1. **Auto-Ingestion (`watcher.py` & `extractor.py`):** When you drop a PDF into your watched folder (or your User folder), the app detects it instantly without freezing. It uses `pypdf` to strip out the raw text.
2. **Chunking (`chunker.py`):** The raw text is chopped into blocks of 250 words, overlapping by 50 words so context isn't lost across cuts.
3. **Embedding (`vector_db.py`):** The chunks are handed to a local AI model (`all-MiniLM-L6-v2`) inside Python. It converts the words into numerical coordinates (vectors) and saves them natively into the `chroma_db` folder.
4. **Voice RAG (`rag.py` & `index.html`):** 
   - You ask a question (either by typing or using the built-in **Microphone UI**).
   - ChromaDB pulls the top 3 chunks closest to your question.
   - It packages those 3 chunks into a strict prompt and sends them directly to `Ollama`. 
   - Ollama reads the specific facts and generates a clean answer.
   - The UI displays the text, and clicking the **Speaker icon** native uses Web Speech APIs to read it aloud to you.
