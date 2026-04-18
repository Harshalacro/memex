import sys
import os
from memex.storage.vector_db import VectorDB
from memex.ingestion.watcher import PDFIngestionHandler
from memex.retrieval.rag import RAGSystem

def test():
    db = VectorDB()
    handler = PDFIngestionHandler(db)
    
    print("Ingesting PDFs...")
    # Force ingest the three PDFs we just created
    handler.process_file(r"C:\Users\SAHIL\react_hooks.pdf")
    handler.process_file(r"C:\Users\SAHIL\local_llms.pdf")
    handler.process_file(r"C:\Users\SAHIL\vector_dbs.pdf")
    
    print("\n--- Testing RAG ---")
    rag = RAGSystem(db)
    
    # Query 1: Normal query
    q1 = "What is mentioned in the pdf from 2pm?"
    print(f"\nQuery: {q1}")
    res1 = rag.query(q1)
    if isinstance(res1, dict):
        print(f"Answer: {res1.get('answer')}")
        print(f"Citations: {res1.get('citations')}")
    else:
        print(res1)
        
    # Query 2: Normal query
    q2 = "What did I download at 3pm?"
    print(f"\nQuery: {q2}")
    res2 = rag.query(q2)
    if isinstance(res2, dict):
        print(f"Answer: {res2.get('answer')}")
        print(f"Citations: {res2.get('citations')}")
    else:
        print(res2)

if __name__ == "__main__":
    test()
