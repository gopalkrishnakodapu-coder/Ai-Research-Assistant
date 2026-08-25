"""
Chunking + embedding generation + ChromaDB vector store access.

Each paper gets its own Chroma collection ("paper_<id>") so per-paper chat
and cross-paper semantic search are both simple: cross-paper search just
queries multiple collections (or a shared "global" collection we also
write every chunk into).
"""
import chromadb
from chromadb.utils import embedding_functions
from config import get_settings

settings = get_settings()

_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)

_embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
    api_key=settings.OPENAI_API_KEY or "not-set",
    model_name=settings.EMBEDDING_MODEL,
)

GLOBAL_COLLECTION = "global_search_index"


def chunk_text(pages: list[str], chunk_size: int = 800, overlap: int = 150) -> list[dict]:
    """Splits page-aware text into overlapping chunks, tagging each chunk
    with the page number it came from (best-effort for non-PDF sources)."""
    chunks = []
    for page_num, page_text in enumerate(pages, start=1):
        words = page_text.split()
        start = 0
        while start < len(words):
            end = start + chunk_size
            chunk_words = words[start:end]
            if chunk_words:
                chunks.append({"text": " ".join(chunk_words), "page": page_num})
            start = end - overlap if end - overlap > start else end
    return chunks


def get_or_create_collection(name: str):
    return _client.get_or_create_collection(name=name, embedding_function=_embedding_fn)


def index_paper(paper_id: str, paper_title: str, pages: list[str], owner_id: str) -> str:
    """Chunks + embeds a paper's pages, writes to a per-paper collection and
    the global collection, and returns the collection name."""
    collection_name = f"paper_{paper_id}"
    collection = get_or_create_collection(collection_name)
    global_collection = get_or_create_collection(GLOBAL_COLLECTION)

    chunks = chunk_text(pages)
    ids = [f"{paper_id}_{i}" for i in range(len(chunks))]
    documents = [c["text"] for c in chunks]
    metadatas = [
        {"paper_id": paper_id, "paper_title": paper_title, "owner_id": owner_id, "page": c["page"]}
        for c in chunks
    ]

    if documents:
        collection.add(ids=ids, documents=documents, metadatas=metadatas)
        global_collection.add(ids=ids, documents=documents, metadatas=metadatas)

    return collection_name


def query_paper(paper_id: str, query: str, top_k: int = 5) -> list[dict]:
    collection = get_or_create_collection(f"paper_{paper_id}")
    results = collection.query(query_texts=[query], n_results=top_k)
    return _format_results(results)


def query_global(query: str, top_k: int = 5, owner_id: str | None = None) -> list[dict]:
    collection = get_or_create_collection(GLOBAL_COLLECTION)
    where = {"owner_id": owner_id} if owner_id else None
    results = collection.query(query_texts=[query], n_results=top_k, where=where) if where else collection.query(query_texts=[query], n_results=top_k)
    return _format_results(results)


def _format_results(results) -> list[dict]:
    out = []
    if not results.get("documents"):
        return out
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0] if results.get("distances") else [0] * len(docs)
    for doc, meta, dist in zip(docs, metas, dists):
        out.append({
            "text": doc,
            "paper_id": meta.get("paper_id"),
            "paper_title": meta.get("paper_title"),
            "page": meta.get("page"),
            "score": max(0.0, 1 - dist),  # convert distance to a rough similarity score
        })
    return out
