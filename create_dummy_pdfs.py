import os
from fpdf import FPDF
from memex.config import WATCH_DIR

articles = [
    {
        "title": "React Hooks Overview",
        "filename": "react_hooks.pdf",
        "content": "React hooks allow you to use state and other React features without writing a class. The most common hooks are useState and useEffect. useState lets you add state variables to functional components. useEffect lets you perform side effects in functional components. This article about React hooks explains how they replaced class lifecycle methods."
    },
    {
        "title": "Local LLMs and Privacy",
        "filename": "local_llms.pdf",
        "content": "Local LLMs are important for maintaining privacy. Running models like Llama or Mistral locally ensures that sensitive user data doesn't leave the device. This provides a strong defense against data breaches and unauthorized cloud analytics."
    },
    {
        "title": "Vector Databases in 2026",
        "filename": "vector_dbs.pdf",
        "content": "Vector databases like ChromaDB and FAISS are optimized for storing embeddings. They allow for fast similarity search using algorithms like HNSW. By combining semantic search with traditional keyword search (BM25), systems can achieve highly accurate hybrid retrieval."
    }
]

def create_pdfs():
    os.makedirs(WATCH_DIR, exist_ok=True)
    for index, article in enumerate(articles):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=15)
        pdf.cell(200, 10, txt=article["title"], ln=True, align='C')
        pdf.ln(10)
        pdf.set_font("Arial", size=12)
        pdf.multi_cell(0, 10, txt=article["content"])
        
        import time
        from datetime import datetime
        filepath = os.path.join(WATCH_DIR, article["filename"])
        pdf.output(filepath)
        
        # Set artificial timestamp (2:XX PM today for first two, 3:XX PM for last)
        today = datetime.now()
        hour = 14 if index < 2 else 15
        dt = today.replace(hour=hour, minute=30, second=0, microsecond=0)
        timestamp = dt.timestamp()
        os.utime(filepath, (timestamp, timestamp))
        
        print(f"Created dummy PDF ({hour}:30 PM): {filepath}")

if __name__ == "__main__":
    create_pdfs()
