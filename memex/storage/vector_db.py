import os
import sqlite3
import logging
import chromadb
from chromadb.utils import embedding_functions
from memex.config import DB_DIR, EMBEDDING_MODEL

class VectorDB:
    def __init__(self):
        os.makedirs(DB_DIR, exist_ok=True)
        # Suppress telemetry locally if needed
        self.client = chromadb.PersistentClient(path=str(DB_DIR))
        self.emb_fn = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
        self.collection = self.client.get_or_create_collection(
            name="memex_docs",
            embedding_function=self.emb_fn
        )

        self.tracking_db_path = os.path.join(DB_DIR, "file_tracking.db")
        self._init_tracking_db()

    def _init_tracking_db(self):
        with sqlite3.connect(self.tracking_db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS file_tracking (
                    file_path TEXT PRIMARY KEY,
                    mtime REAL,
                    size INTEGER
                )
            ''')
            conn.commit()

    def update_file_tracking(self, file_path: str, mtime: float, size: int):
        with sqlite3.connect(self.tracking_db_path) as conn:
            conn.execute('''
                INSERT OR REPLACE INTO file_tracking (file_path, mtime, size)
                VALUES (?, ?, ?)
            ''', (file_path, mtime, size))
            conn.commit()

    def needs_processing(self, file_path: str, current_mtime: float, current_size: int) -> bool:
        with sqlite3.connect(self.tracking_db_path) as conn:
            cursor = conn.execute('SELECT mtime, size FROM file_tracking WHERE file_path = ?', (file_path,))
            row = cursor.fetchone()
            if not row:
                return True
            saved_mtime, saved_size = row
            # If modified time is newer or size is different
            return current_mtime > saved_mtime or current_size != saved_size

    def add_chunks(self, chunks: list[str], metadatas: list[dict], ids: list[str]):
        if not chunks:
            return
        self.collection.upsert(
            documents=chunks,
            metadatas=metadatas,
            ids=ids
        )

    def search(self, query: str, top_k: int = 3, where_filter: dict = None):
        # Fetch a wider net to allow for hybrid keyword reranking
        fetch_k = max(top_k * 5, 20)
        
        query_params = {
            "query_texts": [query],
            "n_results": fetch_k
        }
        if where_filter:
            query_params["where"] = where_filter

        results = self.collection.query(**query_params)
        
        if not results or not results['documents'] or len(results['documents'][0]) == 0:
            return results

        docs = results['documents'][0]
        metas = results['metadatas'][0]
        distances = results['distances'][0]
        ids = results['ids'][0]

        # Scoring logic
        scored_items = []
        # Distance threshold: ChromaDB L2 distances above 1.3 are usually irrelevant noise
        relevance_threshold = 1.3 
        
        query_words = set(query.lower().split())
        
        for d, m, dist, idx in zip(docs, metas, distances, ids):
            # Skip documents that are statistically "too far" from the query
            if dist > relevance_threshold:
                continue
                
            score = dist
            content_lower = d.lower()
            source_basename = os.path.basename(m.get('source', '')).lower()

            # Hybrid Boost: Exact keyword match in content or filename
            # We check if any significant word from the query appears
            matches_count = sum(1 for word in query_words if len(word) > 2 and word in content_lower)
            if matches_count > 0:
                score -= (0.2 * matches_count) # Boost for keyword hits
            
            # Massive boost if the query (or core of it) is in the filename
            if any(word in source_basename for word in query_words if len(word) > 3):
                score -= 0.5

            scored_items.append({"doc": d, "meta": m, "dist": dist, "id": idx, "score": score})

        # Sort strictly by the hybrid relevance score
        # Note: Lower score is better
        scored_items.sort(key=lambda x: x["score"])
        
        # Take the top_k results
        top_items = scored_items[:top_k]
        
        # If we have results, return them. Otherwise, return empty lists.
        return {
            "documents": [[item["doc"] for item in top_items]] if top_items else [[]],
            "metadatas": [[item["meta"] for item in top_items]] if top_items else [[]],
            "distances": [[item["dist"] for item in top_items]] if top_items else [[]],
            "ids": [[item["id"] for item in top_items]] if top_items else [[]]
        }

    def get_indexed_documents(self):
        try:
            with sqlite3.connect(self.tracking_db_path) as conn:
                cursor = conn.execute('SELECT file_path FROM file_tracking')
                return [os.path.basename(row[0]) for row in cursor.fetchall()]
        except Exception as e:
            return []

    def is_file_indexed(self, file_path: str) -> bool:
        try:
            with sqlite3.connect(self.tracking_db_path) as conn:
                cursor = conn.execute('SELECT 1 FROM file_tracking WHERE file_path = ?', (file_path,))
                return cursor.fetchone() is not None
        except Exception:
            return False

    def cleanup_missing_files(self, valid_files_set: set):
        try:
            with sqlite3.connect(self.tracking_db_path) as conn:
                cursor = conn.execute('SELECT file_path FROM file_tracking')
                indexed_files = [row[0] for row in cursor.fetchall()]
            
            for f in indexed_files:
                if f not in valid_files_set and not os.path.exists(f):
                    logging.info(f"Removing deleted file from index: {f}")
                    try:
                        self.collection.delete(where={"source": f})
                    except Exception as e:
                        logging.error(f"Error removing chunks for {f}: {e}")
                    with sqlite3.connect(self.tracking_db_path) as conn:
                        conn.execute('DELETE FROM file_tracking WHERE file_path = ?', (f,))
                        conn.commit()
        except Exception as e:
            logging.error(f"Error during cleanup: {e}")
