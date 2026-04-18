from memex.storage.vector_db import VectorDB
from memex.retrieval.rag import RAGSystem

db = VectorDB()
rag = RAGSystem(db)

q = "What did I download at 7pm?"
print(f"Query: {q}")
res = rag.query(q)
if isinstance(res, dict):
    print(f"Answer: {res.get('answer')}")
    print(f"Citations: {res.get('citations')}")
else:
    print(res)
