import os
import threading
import time
import webview
import logging

from memex.config import WATCH_DIR, UI_DIR
from memex.storage.vector_db import VectorDB
from memex.ingestion.watcher import start_watcher, PDFIngestionHandler
from memex.retrieval.rag import RAGSystem

# it will Capture logs to display in the UI
class UILogHandler(logging.Handler):
    def __init__(self):
        super().__init__()
        self.logs = []
        
    def emit(self, record):
        self.logs.append(self.format(record))

ui_logs = UILogHandler()
ui_logs.setFormatter(logging.Formatter('%(message)s'))
logging.getLogger().addHandler(ui_logs)
logging.getLogger().setLevel(logging.INFO)

class MemexApi:
    def __init__(self):
        os.makedirs(WATCH_DIR, exist_ok=True)
        # 1. Init DB
        self._db = VectorDB()
        self._rag = RAGSystem(self._db)
        self._handler = PDFIngestionHandler(self._db)
        
    def get_system_info(self):
        return {
            "watched_folder": str(WATCH_DIR),
            "indexed_files": self._db.get_indexed_documents()
        }
        
    def select_pdf(self):
        import webview
        try:
            window = webview.windows[0]
            file_types = ('PDF files (*.pdf)', 'All files (*.*)')
            result = window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=file_types)
            if result:
                file_path = result[0]
                logging.info(f"User specifically uploaded: {file_path}")
                self._handler.process_file(file_path)
                return {"status": "success", "file": os.path.basename(file_path)}
        except Exception as e:
            logging.error(f"Error selecting PDF: {str(e)}")
        return {"status": "cancelled"}

    def check_logs(self):
        # Fetch consumed logs
        logs_to_send = list(ui_logs.logs)
        ui_logs.logs.clear()
        return logs_to_send

    def query_rag(self, query: str):
        try:
            return self._rag.query(query)
        except Exception as e:
            return {"answer": f"Error linking with RAG logic: {str(e)}"}

def background_ingestion(api_instance):
    logging.info(f"Starting background system scan from {WATCH_DIR}...")
    valid_files = set()
    # it will help to Walk through the directory and scan for PDFs
    try:
        for root, dirs, files in os.walk(WATCH_DIR):
            # it will Skip hidden/system directories to optimize and avoid permission errors
            dirs[:] = [d for d in dirs if not d.startswith('.') and d.lower() not in ['appdata', 'windows', 'program files', 'program files (x86)', 'node_modules', 'venv']]
            
            for f in files:
                if f.lower().endswith('.pdf'):
                    path = os.path.join(root, f)
                    valid_files.add(path)
                    api_instance._handler.process_file(path)
    except Exception as e:
        logging.error(f"Error during system scan: {e}")

    # it will Remove files that no longer exist
    api_instance._db.cleanup_missing_files(valid_files)

    # it will Start live watcher
    logging.info(f"Starting live monitoring of {WATCH_DIR}")
    try:
        observer = start_watcher(str(WATCH_DIR), api_instance._db)
        # it will help to Keep thread alive to watch directory
        while True:
            time.sleep(1)
    except Exception as e:
        logging.error(f"Watchdog failed: {e}")
        if 'observer' in locals():
            observer.stop()
            observer.join()

def main():
    api = MemexApi()
    
    # 2nd vibe code The application MUST NOT freeze. Background pipeline must run entirely on a separate thread.
    bg_thread = threading.Thread(target=background_ingestion, args=(api,), daemon=True)
    bg_thread.start()
    
    # Create the beautiful UI Window(for jury)
    html_path = os.path.join(UI_DIR, "index.html")
    webview.create_window(
        'Memex Personal Context Search', 
        url=html_path, 
        js_api=api,
        width=1000, 
        height=700,
        resizable=True
    )
    
    # Launch purely natively!
    webview.start()

if __name__ == '__main__':
    main()
