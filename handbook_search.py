"""The handbook search (Module 2), shared by the desk and the MCP server.

It is not traced here: the MCP server runs in its own process, and tracing there
would split one message into several LangSmith traces. handler.py traces it.
"""

import ctypes
import logging
import os
import platform
from pathlib import Path
from typing import List

import chromadb
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

PROJECT_FOLDER = Path(__file__).parent.absolute()
CHROMA_DATA_DIR = PROJECT_FOLDER / "chroma_data"
COLLECTION_NAME = "finance_handbook"


def _fix_windows_stream_limit():
    """Raise Windows C runtime open file limit if needed."""
    if platform.system() != "Windows":
        return
    
    try:
        current = ctypes.cdll.msvcrt._getmaxstdio()
        if current < 2048:
            ctypes.cdll.msvcrt._setmaxstdio(2048)
    except Exception:
        pass  # Silently ignore on failure


def search(question: str) -> List[dict]:
    """
    Search the Finance handbook for relevant passages.
    
    Self-contained function for future use as agent tool.
    
    Args:
        question: User's question text
        
    Returns:
        List of passages, each with:
            - rule_id: Rule identifier (e.g., FIN-001, AUTO-001)
            - title: Rule title
            - text: Rule text content
            - source: Source document name
            - score: Relevance score (0-1, higher is better)
            
    Raises:
        Exception: If index not found or search fails
    """
    # Fix Windows stream limit before creating client
    _fix_windows_stream_limit()
    
    # Check index exists
    if not Path(CHROMA_DATA_DIR).exists():
        raise FileNotFoundError(
            f"ChromaDB index not found at {CHROMA_DATA_DIR}/. "
            "Please run: uv run build_index.py"
        )
    
    # Create ChromaDB client
    client = chromadb.PersistentClient(
        path=str(CHROMA_DATA_DIR),
        settings=chromadb.Settings(anonymized_telemetry=False)
    )
    
    try:
        collection = client.get_collection(name=COLLECTION_NAME)
    except Exception as e:
        raise Exception(f"Failed to load collection '{COLLECTION_NAME}': {e}")
    
    # Embed question
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment")
    
    gemini_client = genai.Client(api_key=api_key)
    
    content = types.Content(
        parts=[types.Part(text=question)]
    )
    
    result = gemini_client.models.embed_content(
        model="gemini-embedding-2",
        contents=content,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY"
        )
    )
    
    question_embedding = result.embeddings[0].values
    
    # Query ChromaDB
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=5
    )
    
    # Convert to passage list
    passages = []
    
    for i in range(len(results['ids'][0])):
        # Get distance and convert to similarity score
        distance = results['distances'][0][i]
        score = 1.0 - distance  # Cosine distance to similarity
        score = max(0.0, min(1.0, score))  # Clip to [0, 1]
        
        metadata = results['metadatas'][0][i]
        
        passages.append({
            "rule_id": metadata["rule_id"],
            "title": metadata["title"],
            "text": metadata["text"],
            "source": metadata["source"],
            "score": score
        })
    
    # Sort by score descending
    passages.sort(key=lambda p: p["score"], reverse=True)
    
    logger.info(f"Found {len(passages)} passages, best score: {passages[0]['score']:.2f}")
    
    return passages
