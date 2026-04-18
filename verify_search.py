import sys
import os
sys.path.append(os.getcwd())

from memex.storage.vector_db import VectorDB
from memex.retrieval.rag import RAGSystem

def verify_fix():
    db = VectorDB()
    rag = RAGSystem(db)
    
    # Test with the query that was causing issues
    query = "react hooks"
    print(f"\n--- VERIFYING QUERY: '{query}' ---")
    
    try:
        result = rag.query(query)
        answer = result.get('answer', '')
        citations = result.get('citations', [])
        
        print(f"\n[ANSWER]:\n{answer}")
        print("\n[CITATIONS]:")
        for i, c in enumerate(citations):
            print(f" {i+1}. {c['source']} (Page {c['page']})")
            
        # Check for AWS noise
        # We look for AWS specifically in the context of being a fact, not a mention in instructions
        # But since we simplified the prompt, even simple "AWS" check should be safer
        # Actually, let's just check if any CITATION is an AWS file.
        has_aws_in_citations = any("AWS" in c['source'] for c in citations)
        has_aws_content = "CloudWatch" in answer or "Amazon" in answer or "Stephane Maarek" in answer
        
        if has_aws_in_citations or has_aws_content:
            print("\nFAIL: Search still pulling AWS influence into React results!")
        else:
            print("\nSUCCESS: No AWS noise found in 'react hooks' results.")
            
    except Exception as e:
        print(f"Error during verification: {e}")

if __name__ == "__main__":
    verify_fix()
