"""Standalone database, synthetic seed, and ChromaDB initialization script for deployment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from database.connection import SessionLocal, init_db
from rag.vector_store import index_chunks
from services.seed_service import seed_initial_data


def initialize_platform():
    init_db()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    chunks_file = Path(__file__).resolve().parent.parent / "data" / "processed" / "medical_chunks.jsonl"
    if chunks_file.exists():
        summary = index_chunks(rebuild=False)
        print("ChromaDB initialized:", summary)
    print("SQLite schema and synthetic seeds initialized successfully.")


if __name__ == "__main__":
    initialize_platform()
