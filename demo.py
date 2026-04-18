import os
import time
import logging
from memex.config import WATCH_DIR
from memex.storage.vector_db import VectorDB
from memex.ingestion.watcher import start_watcher, PDFIngestionHandler
from memex.retrieval.rag import RAGSystem

logging.basicConfig(level=logging.INFO)

def main():
    os.makedirs(WATCH_DIR, exist_ok=True)
    db = VectorDB()
    
    # 1. Start Watcher
    observer = start_watcher(str(WATCH_DIR), db)
    
    # 2. Check existing files in WATCH_DIR (since watcher only catches *new* files)
    handler = PDFIngestionHandler(db)
    for f in os.listdir(WATCH_DIR):
        if f.endswith('.pdf'):
            path = os.path.join(WATCH_DIR, f)
            logging.info(f"Pre-ingesting existing file: {path}")
            handler.process_file(path)
            
    print("\n[+] Memex background pipeline is running.")
    print(f"[+] Watching {WATCH_DIR} for new PDFs.")
    time.sleep(2) 
    
    rag = RAGSystem(db)
    
    print("\n--- Memex Personal Context Search ---")
    print("Type your query (or 'exit' to quit):")
    try:
        while True:
            q = input("\nQuery> ")
            if q.strip().lower() in ['exit', 'quit']:
                break
            if not q.strip():
                continue
                
            print("Thinking...")
            result = rag.query(q)
            if isinstance(result, dict) and "answer" in result:
                print(f"\n[Answer]:\n{result['answer']}")
                print("\n[Citations]:")
                for c in result['citations']:
                    print(f" - {c}")
            else:
                print(result)
                
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()

if __name__ == "__main__":
    main()
