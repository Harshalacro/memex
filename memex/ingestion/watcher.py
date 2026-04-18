import time
import os
import logging
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from memex.ingestion.extractor import extract_text_from_pdf
from memex.ingestion.chunker import chunk_extracted_docs
from memex.storage.vector_db import VectorDB

class PDFIngestionHandler(FileSystemEventHandler):
    def __init__(self, db: VectorDB):
        self.db = db

    def process_file(self, file_path):
        import os
        if not file_path.lower().endswith('.pdf'):
            return
            
        path_lower = file_path.lower()
        if any(ignored in path_lower for ignored in ['\\appdata\\', '/appdata/', '\\node_modules\\', '/node_modules/']):
            return

        try:
            stat = os.stat(file_path)
        except OSError:
            return

        if not self.db.needs_processing(file_path, stat.st_mtime, stat.st_size):
            return

        logging.info(f"Ingesting {file_path}...")
        docs = extract_text_from_pdf(file_path)
        chunks = chunk_extracted_docs(docs)
        
        if not chunks:
            logging.info(f"No text extracted from {file_path}")
            return
            
        chunk_texts = [c["text"] for c in chunks]
        
        # Add timestamp metadata: full unix timestamp, hour of day, and date string
        dt = datetime.fromtimestamp(stat.st_mtime)
        for c in chunks:
            c["metadata"]["timestamp"] = stat.st_mtime
            c["metadata"]["hour"] = dt.hour
            c["metadata"]["date"] = dt.strftime('%Y-%m-%d')  # e.g. "2026-04-18"
        
        metadatas = [c["metadata"] for c in chunks]
        ids = [f"{c['metadata']['source']}_{c['metadata']['page']}_{c['metadata']['chunk_idx']}" for c in chunks]
        
        try:
            self.db.add_chunks(chunk_texts, metadatas, ids)
            self.db.update_file_tracking(file_path, stat.st_mtime, stat.st_size)
            logging.info(f"Ingested {len(chunks)} chunks from {file_path}")
        except Exception as e:
            logging.error(f"Error saving chunks to Vector DB for {file_path}: {e}")

    def on_created(self, event):
        if not event.is_directory:
            time.sleep(1) # Ensure file write is complete
            self.process_file(event.src_path)
            
    def on_modified(self, event):
        if not event.is_directory:
            time.sleep(1)
            self.process_file(event.src_path)

def start_watcher(watch_dir: str, db: VectorDB):
    event_handler = PDFIngestionHandler(db)
    observer = Observer()
    observer.schedule(event_handler, path=watch_dir, recursive=True)
    observer.start()
    logging.info(f"Started recursively watching {watch_dir} for new PDFs.")
    return observer
