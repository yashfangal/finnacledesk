"""The handbook search (Module 2), shared by the desk and, from Module 3, the MCP server.

Given: open_collection() and embed_question(). Yours to fill: search() and found_rule_ids().
Nothing here is traced: handler.py traces the search as one step of the message's trace.
"""

import ctypes
import logging
import os
import platform
import re
from pathlib import Path
from typing import List

import chromadb
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

PROJECT_FOLDER = Path(__file__).parent.absolute()
CHROMA_DATA_DIR = PROJECT_FOLDER / "chroma_data"
COLLECTION_NAME = "finance_handbook"
TOP_K = 5  # how many passages a search returns, best first
RULE_ID = re.compile(r"\b[A-Z]+-\d{3}\b")  # a rule ID such as FIN-001 or AUTO-001


def _fix_windows_stream_limit():
    """Raise the Windows C runtime's open-file limit, which Chroma can exceed."""
    if platform.system() != "Windows":
        return
    try:
        if ctypes.cdll.msvcrt._getmaxstdio() < 2048:
            ctypes.cdll.msvcrt._setmaxstdio(2048)
    except Exception:
        pass


def open_collection():
    """Given: the Chroma collection that build_index.py filled (one passage per rule, cosine distance)."""
    _fix_windows_stream_limit()
    if not CHROMA_DATA_DIR.exists():
        raise FileNotFoundError("The handbook index is missing. Please run: uv run build_index.py")
    client = chromadb.PersistentClient(path=str(CHROMA_DATA_DIR),
                                       settings=chromadb.Settings(anonymized_telemetry=False))
    return client.get_collection(name=COLLECTION_NAME)


def embed_question(question: str) -> List[float]:
    """Given: the question as a vector, made by the same embedding model as the passages.

    One types.Content per text, and the task type RETRIEVAL_QUERY (the passages used RETRIEVAL_DOCUMENT).
    """
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    result = client.models.embed_content(
        model="gemini-embedding-2",
        contents=types.Content(parts=[types.Part(text=question)]),
        config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
    )
    return result.embeddings[0].values


def search(question: str) -> List[dict]:
    """Return the TOP_K handbook passages closest to the question, best first.

    Use embed_question() and open_collection(), then the collection's query(). Each passage is a dict
    with rule_id, title, text and source (from the passage's metadata), and score: how close it is,
    from 0 to 1, which is 1 minus the cosine distance Chroma returns.
    """
    # Embed the question using the given helper
    vector = embed_question(question)
    
    # Open the Chroma collection using the given helper
    collection = open_collection()
    
    # Query the collection for the TOP_K closest passages
    results = collection.query(
        query_embeddings=[vector],
        n_results=TOP_K
    )
    
    # Extract the results (Chroma returns lists within lists)
    ids = results['ids'][0]
    distances = results['distances'][0]
    metadatas = results['metadatas'][0]
    
    # Build the passages list
    passages = []
    for rule_id, distance, metadata in zip(ids, distances, metadatas):
        # Calculate score: 1 - distance, clamped to [0, 1]
        score = max(0, min(1, 1 - distance))
        
        # Build passage dict with metadata fields and score
        passage = {
            "rule_id": metadata["rule_id"],
            "title": metadata["title"],
            "text": metadata["text"],
            "source": metadata["source"],
            "score": score
        }
        passages.append(passage)
    
    return passages


def found_rule_ids(reply: str, passages: List[dict]) -> List[str]:
    """The rule IDs the reply mentions that the search actually found, in the order the reply first names them.

    A rule ID the search didn't find (for example a made-up FIN-099) is never in the list, so the desk
    never shows it as a source.
    """
    # Extract all rule IDs mentioned in the reply using the RULE_ID pattern
    reply_ids = RULE_ID.findall(reply)
    
    # Build a set of valid rule IDs from the passages (for fast lookup)
    valid_ids = {p["rule_id"] for p in passages}
    
    # Filter reply IDs to keep only those that appear in the search results
    # Use dict.fromkeys() to deduplicate while preserving order
    found_ids = list(dict.fromkeys(rule_id for rule_id in reply_ids if rule_id in valid_ids))
    
    return found_ids
