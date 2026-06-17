"""
ChromaDB Client + Collection Setup
- PersistentClient use karo (disk pe data store hoga)
- get_or_create_collection use karo (create_collection NAHI - Rule 6)
- Embedding function: SentenceTransformer all-MiniLM-L6-v2 (free + fast)
- YEH FUNCTION IDEMPOTENT HONI CHAHIYE — baar baar call karne pe crash nahi hona
"""

import chromadb
from chromadb.utils import embedding_functions
from config import CHROMA_DB_PATH, AUDIO_COLLECTION_NAME

_COLLECTION_CACHE = None

def get_chroma_collection():
    """
    ChromaDB collection return karta hai.
    Pehli baar call pe collection create karega, baad mein reuse karega.
    """
    global _COLLECTION_CACHE
    if _COLLECTION_CACHE is not None:
        return _COLLECTION_CACHE

    print("[CHROMA_DB] Connecting to ChromaDB...")

    # PersistentClient = data disk pe save hoga
    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

    # Use Default Embedding Function (ONNX based) to avoid PyTorch meta tensor errors
    embedding_fn = embedding_functions.DefaultEmbeddingFunction()

    # Rule 6: get_or_create use karo, create_collection NAHI
    collection = client.get_or_create_collection(
        name=AUDIO_COLLECTION_NAME,
        embedding_function=embedding_fn,
    )

    print(f"[CHROMA_DB] Collection ready. Documents: {collection.count()}")
    _COLLECTION_CACHE = collection
    return collection
