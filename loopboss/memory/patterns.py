"""ChromaDB — store + retrieve user productivity patterns. Always filtered by user_id."""
import os
import uuid
from datetime import date
from typing import Any, Optional

import chromadb

_client: Optional["chromadb.ClientAPI"] = None
COLLECTION_NAME = "user_patterns"


def _get_client() -> "chromadb.ClientAPI":
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=os.environ.get("CHROMA_PERSIST_DIR", "./chroma_db"))
    return _client


def _get_collection():
    return _get_client().get_or_create_collection(COLLECTION_NAME)


def store_pattern(
    user_id: str,
    summary: str,
    tasks_completed: int,
    avg_nudges_needed: float,
    peak_hour: int,
    stuck_task_types: list[str],
    run_date: Optional[date] = None,
) -> None:
    collection = _get_collection()
    run_date = run_date or date.today()
    collection.add(
        ids=[str(uuid.uuid4())],
        documents=[summary],
        metadatas=[
            {
                "user_id": user_id,
                "date": run_date.isoformat(),
                "tasks_completed": tasks_completed,
                "avg_nudges_needed": avg_nudges_needed,
                "peak_hour": peak_hour,
                "stuck_task_types": ",".join(stuck_task_types),
            }
        ],
    )


def retrieve_patterns(
    user_id: str,
    query: str = "productive morning tasks completion patterns",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    collection = _get_collection()
    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where={"user_id": user_id},
    )
    if not results["documents"] or not results["documents"][0]:
        return []
    return [
        {"document": doc, "metadata": meta}
        for doc, meta in zip(results["documents"][0], results["metadatas"][0])
    ]
