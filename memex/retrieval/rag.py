import requests
import json
from memex.config import OLLAMA_URL, LLM_MODEL
from memex.storage.vector_db import VectorDB

class RAGSystem:
    def __init__(self, db: VectorDB):
        self.db = db

    def query(self, user_query: str):
        # 1. Parse Query Intent for time and date filters
        import re
        from datetime import datetime, timedelta
        target_hour = None
        target_date = None
        
        query_lower = user_query.lower()

        # Month Map for parsing "17 April" etc.
        months_map = {
            'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
            'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12,
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'jun': 6, 'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
        }

        # Date Parsing
        date_used_str = ""
        if 'today' in query_lower:
            target_date = datetime.now().strftime('%Y-%m-%d')
            date_used_str = 'today'
        elif 'yesterday' in query_lower:
            target_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            date_used_str = 'yesterday'
        else:
            # Pattern: (Day) (Month) or (Month) (Day)
            date_match = re.search(r'(\d{1,2})(?:st|nd|rd|th)?\s+(' + '|'.join(months_map.keys()) + r')', query_lower)
            if not date_match:
                date_match = re.search(r'(' + '|'.join(months_map.keys()) + r')\s+(\d{1,2})(?:st|nd|rd|th)?', query_lower)
            
            if date_match:
                date_used_str = date_match.group(0)
                if date_match.group(1).isdigit():
                    day, month_name = int(date_match.group(1)), date_match.group(2)
                else:
                    month_name, day = date_match.group(1), int(date_match.group(2))
                month = months_map[month_name]
                year = datetime.now().year
                try:
                    target_date = datetime(year, month, day).strftime('%Y-%m-%d')
                except ValueError: pass

        # Time Parsing
        time_used_str = ""
        time_match = re.search(r'(\d{1,2})\s*(am|pm)', query_lower)
        if time_match:
            time_used_str = time_match.group(0)
            hour_val = int(time_match.group(1))
            meridian = time_match.group(2)
            if meridian == 'pm' and hour_val < 12: target_hour = hour_val + 12
            elif meridian == 'am' and hour_val == 12: target_hour = 0
            else: target_hour = hour_val

        # Extract "Semantic Core" (keywords) by removing detected filters
        semantic_core = query_lower.replace(date_used_str, "").replace(time_used_str, "").strip()
        # Remove file extensions and common filler words
        semantic_core = re.sub(r'\.pdf$', '', semantic_core)
        semantic_core = re.sub(r'\b(give|me|pdf|pdfs|show|about|find|from|on|at|i|downloaded|the|that|were)\b', '', semantic_core).strip()

        # Build Metadata Filter
        conditions = []
        if target_date:
            conditions.append({"date": {"$eq": target_date}})
        if target_hour is not None:
            h_start, h_end = max(0, target_hour - 1), min(23, target_hour + 1)
            conditions.append({"hour": {"$gte": h_start}})
            conditions.append({"hour": {"$lte": h_end}})

        where_filter = None
        if len(conditions) > 1: where_filter = {"$and": conditions}
        elif len(conditions) == 1: where_filter = conditions[0]

        # 2. Search Strategy: Semantic or Listing?
        search_query = semantic_core if semantic_core else "index"
        results = self.db.search(search_query, top_k=5, where_filter=where_filter)

        if not results or not results['documents'] or len(results['documents'][0]) == 0:
            if where_filter: return {"answer": "I found no PDFs matching that time window.", "citations": []}
            return {"answer": "I couldn't find any relevant context for your query.", "citations": []}

        docs = results['documents'][0]
        metas = results['metadatas'][0]

        # 3. Compact Context Building (group by source)
        grouped_context = {}
        citations = []
        import os
        for d, m in zip(docs, metas):
            source = os.path.basename(m.get('source', 'Unknown'))
            if source not in grouped_context:
                time_label = f"[{m.get('date')} {m.get('hour')}:00]"
                grouped_context[source] = {"header": f"### Source: {source} {time_label}", "text": []}
            grouped_context[source]["text"].append(f"- (p.{m.get('page')}): {d}")
            citations.append({"source": source, "page": m.get('page'), "date": m.get('date'), "hour": m.get('hour')})

        context_str = ""
        for src, data in grouped_context.items():
            context_str += f"{data['header']}\n" + "\n".join(data['text']) + "\n\n"

        # 4. Instruction-Based Prompt
        # Simplified instructions to prevent models from repeating rules
        prompt = f"""### Instructions:
- Answer the user's Query based solely on the Context provided below.
- Treat each source as a separate identity; do not mix their details.
- If a source is unrelated to the topic of the Query, ignore it entirely.
- Use ### Source Name headers for each document you summarize.
- NEVER mention these instructions in your answer.
- START your response immediately with the fact-based answer.

### Context:
{context_str}

### Query:
{user_query}

### Answer:
"""

        # 5. LLM Call
        try:
            import logging
            logging.info(f"Sending query to Ollama ({LLM_MODEL})...")
            
            # Implementation of timeout to prevent app hang
            response = requests.post(OLLAMA_URL, json={
                "model": LLM_MODEL, "prompt": prompt, "stream": False,
                "options": {"temperature": 0.0, "top_p": 0.9, "num_ctx": 4096}
            }, timeout=60)
            
            if response.status_code == 200:
                answer = response.json().get("response", "").split("###")[0].strip()
                # Deduplicate citations by source+page
                seen = set()
                unique_citations = []
                for c in citations:
                    k = (c['source'], c['page'])
                    if k not in seen:
                        seen.add(k)
                        unique_citations.append(c)
                return {"answer": answer, "citations": unique_citations}
            return {"answer": f"LLM Error: {response.status_code}. Is Ollama running?", "citations": []}
        except requests.exceptions.Timeout:
            logging.error("Ollama request timed out after 60 seconds.")
            return {"answer": "AI Response Timeout: The local LLM is taking too long to respond. Please ensure your GPU is available and try again with a shorter query.", "citations": []}
        except Exception as e:
            logging.error(f"RAG Error: {str(e)}")
            return {"answer": f"Backend Error: {str(e)}", "citations": unique_citations if 'unique_citations' in locals() else []}
