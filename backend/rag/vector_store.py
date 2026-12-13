"""Phase 3: Persistent ChromaDB embedding & indexing pipeline.

Supports lightweight CPU-friendly embeddings (ChromaDB default ONNX MiniLM-L6-v2
with deterministic TF-IDF/L2-normalized fallback if offline) and metadata-filtered
semantic retrieval without duplicate indexing.
"""

import hashlib
import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
CHUNKS_PATH = ROOT_DIR / "data" / "processed" / "medical_chunks.jsonl"
CHROMA_DIR = Path(os.environ.get("GENEBRIDGE_CHROMA_PATH", str(ROOT_DIR / "backend" / "chroma_db")))
COLLECTION_NAME = "genebridge_medical_kb"
EMBEDDING_REPORT_PATH = ROOT_DIR / "docs" / "EMBEDDING_RETRIEVAL_REPORT.md"


class DeterministicMedicalHashEmbedding(EmbeddingFunction[Documents]):
    """Lightweight CPU deterministic embedding fallback (384-dim signed n-gram hashing).

    Guarantees reproducible offline indexing & testing if ONNX model download is unavailable.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def __call__(self, input: Documents) -> Embeddings:
        embeddings: Embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            tokens = re.findall(r"[a-z0-9]+", text.lower())
            # Unigrams + bigrams for stronger genetic terminology matching
            grams = tokens + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
            for gram in grams:
                digest = hashlib.sha256(gram.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "little") % self.dim
                sign = 1.0 if (digest[4] & 1) == 0 else -1.0
                weight = 1.5 if "_" in gram else 1.0
                vec[idx] += sign * weight
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            embeddings.append([v / norm for v in vec])
        return embeddings


def _select_embedding_function() -> tuple[EmbeddingFunction[Documents], str]:
    """Prefer ChromaDB ONNX MiniLM-L6-v2 when cached/reachable; otherwise fallback cleanly."""
    try:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        ef = DefaultEmbeddingFunction()
        _ = ef(["beta thalassemia HBB autosomal recessive"])
        return ef, "chromadb_onnx_all-MiniLM-L6-v2 (384-dim)"
    except Exception:
        return (
            DeterministicMedicalHashEmbedding(dim=384),
            "deterministic_medical_ngram_384d (offline fallback)",
        )


def get_chroma_collection(rebuild: bool = False):
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    ef, model_label = _select_embedding_function()

    if rebuild:
        try:
            client.delete_collection(name=COLLECTION_NAME)
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine", "embedding_model": model_label},
    )
    return client, collection, model_label


def index_chunks(rebuild: bool = False) -> Dict[str, Any]:
    """Index all processed chunks into persistent ChromaDB without duplicates."""
    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(f"Processed chunks not found: {CHUNKS_PATH}")

    chunks = [
        json.loads(line)
        for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    _, collection, model_label = get_chroma_collection(rebuild=rebuild)

    ids = [c["chunk_id"] for c in chunks]
    documents = [c["text"] for c in chunks]
    metadatas = [
        {
            "document_id": c["document_id"],
            "condition_key": c["condition_key"],
            "disease": c["disease"],
            "gene": c["gene"],
            "inheritance_pattern": c["inheritance_pattern"],
            "section_heading": c["section_heading"],
            "source_title": c["source_title"],
            "source_url": c["source_url"],
            "page_or_section": c["page_or_section"],
            "license": c["license"],
        }
        for c in chunks
    ]

    # Upsert prevents duplicate indexing while keeping re-runs idempotent
    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    vector_count = collection.count()

    return {
        "embedding_model": model_label,
        "collection_name": COLLECTION_NAME,
        "document_count": len({c["document_id"] for c in chunks}),
        "chunk_count": len(chunks),
        "vector_count": vector_count,
        "chroma_path": str(CHROMA_DIR),
    }


def semantic_search(
    query: str,
    condition_key: Optional[str] = None,
    top_k: int = 4,
) -> List[Dict[str, Any]]:
    """Query persistent ChromaDB with optional disease-specific metadata filtering."""
    _, collection, _ = get_chroma_collection(rebuild=False)
    if collection.count() == 0:
        index_chunks(rebuild=False)
        _, collection, _ = get_chroma_collection(rebuild=False)

    where_filter = {"condition_key": condition_key} if condition_key else None
    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    hits: List[Dict[str, Any]] = []
    ids_list = results.get("ids", [[]])[0]
    docs_list = results.get("documents", [[]])[0]
    metas_list = results.get("metadatas", [[]])[0]
    dists_list = results.get("distances", [[]])[0]

    for cid, text, meta, dist in zip(ids_list, docs_list, metas_list, dists_list):
        similarity = round(max(0.0, 1.0 - float(dist)), 4)
        hits.append(
            {
                "chunk_id": cid,
                "similarity": similarity,
                "text": text,
                **meta,
            }
        )
    return hits


def run_benchmark_retrieval_report() -> Dict[str, Any]:
    """Run representative retrieval queries across all 6 conditions and save report."""
    index_summary = index_chunks(rebuild=True)
    benchmark_queries = [
        ("beta_thalassemia", "How is beta-thalassemia inherited and how is carrier screening done?"),
        ("sickle_cell", "What is the difference between sickle cell trait and sickle cell disease?"),
        ("cystic_fibrosis", "What CFTR screening and diagnostic options exist?"),
        ("huntington_disease", "How does Huntington disease autosomal dominant inheritance work?"),
        ("hemophilia_a", "Why does Hemophilia A affect males differently than female carriers?"),
        ("duchenne_md", "What are the limitations of Duchenne muscular dystrophy carrier testing?"),
    ]

    test_results = []
    for cond_key, q in benchmark_queries:
        hits = semantic_search(q, condition_key=cond_key, top_k=3)
        top_hit = hits[0] if hits else None
        test_results.append(
            {
                "condition_key": cond_key,
                "query": q,
                "hits_returned": len(hits),
                "top_chunk_id": top_hit["chunk_id"] if top_hit else None,
                "top_disease": top_hit["disease"] if top_hit else None,
                "top_section": top_hit["section_heading"] if top_hit else None,
                "top_similarity": top_hit["similarity"] if top_hit else None,
            }
        )

    rows_md = "\n".join(
        f"| `{r['condition_key']}` | {r['query']} | {r['hits_returned']} | `{r['top_chunk_id']}` ({r['top_section']}) | {r['top_similarity']} |"
        for r in test_results
    )

    report_md = f"""# Phase 3: Embedding & ChromaDB Retrieval Report

- **Selected Embedding Model:** `{index_summary['embedding_model']}`
- **Vector Store:** Persistent ChromaDB (`{index_summary['chroma_path']}`)
- **Collection Name:** `{index_summary['collection_name']}`
- **Source Documents Indexed:** {index_summary['document_count']}
- **Total Chunks Indexed:** {index_summary['chunk_count']}
- **ChromaDB Vector Count:** {index_summary['vector_count']} (verified deduplicated via `upsert`)

## Representative Retrieval Results Across All 6 Diseases

| Condition | Query | Hits | Top Retrieved Chunk | Similarity |
| :--- | :--- | :---: | :--- | :---: |
{rows_md}
"""
    EMBEDDING_REPORT_PATH.write_text(report_md, encoding="utf-8")
    return {"index": index_summary, "benchmark_results": test_results}


if __name__ == "__main__":
    print(json.dumps(run_benchmark_retrieval_report(), indent=2))
