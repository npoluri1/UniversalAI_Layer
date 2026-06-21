"""
RAG (Retrieval-Augmented Generation) Engine — Vector database, embedding management,
semantic retrieval, and context augmentation for enhanced AI translation accuracy.
"""

import time
import uuid
import math
import json
import re
import hashlib
import logging
import threading
import numpy as np
from dataclasses import dataclass, field
from typing import Optional
from collections import OrderedDict

logger = logging.getLogger(__name__)


@dataclass
class Document:
    """A document with text content and metadata for indexing."""
    doc_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    text: str = ""
    source: str = ""
    language: str = ""
    domain: str = "general"
    metadata: dict = field(default_factory=dict)
    embedding: Optional[list[float]] = None
    created_at: float = field(default_factory=time.time)
    access_count: int = 0

    def truncate(self, max_chars: int = 500) -> str:
        return self.text[:max_chars] + "..." if len(self.text) > max_chars else self.text


@dataclass
class Chunk:
    """A text chunk with position and embedding."""
    chunk_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    doc_id: str = ""
    text: str = ""
    chunk_index: int = 0
    embedding: Optional[list[float]] = None
    metadata: dict = field(default_factory=dict)


@dataclass
class SearchResult:
    """A ranked search result with relevance score."""
    chunk: Chunk = None
    score: float = 0.0
    rank: int = 0

    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk.chunk_id,
            "text": self.chunk.text[:200],
            "score": round(self.score, 4),
            "rank": self.rank,
            "metadata": self.chunk.metadata,
        }


class EmbeddingManager:
    """Manages document and query embeddings using simulated or real embedding models."""

    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self._lock = threading.Lock()

    def embed_document(self, doc: Document) -> list[float]:
        """Generate embedding for a document."""
        embedding = self._simulate_embedding(doc.text)
        doc.embedding = embedding
        return embedding

    def embed_text(self, text: str) -> list[float]:
        """Generate embedding for arbitrary text."""
        return self._simulate_embedding(text)

    def embed_chunks(self, chunks: list[Chunk]) -> list[Chunk]:
        """Generate embeddings for a list of chunks."""
        for chunk in chunks:
            if chunk.embedding is None:
                chunk.embedding = self._simulate_embedding(chunk.text)
        return chunks

    def cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if not a or not b:
            return 0.0
        dot = sum(ai * bi for ai, bi in zip(a, b))
        norm_a = math.sqrt(sum(ai * ai for ai in a))
        norm_b = math.sqrt(sum(bi * bi for bi in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _simulate_embedding(self, text: str) -> list[float]:
        """Generate a deterministic content-aware embedding.
        Uses bag-of-words hashing approach where semantically similar texts
        (sharing words) get similar embedding vectors."""
        embedding = [0.0] * self.dimension

        words = re.findall(r'\w+', text.lower())
        word_freq = {}
        for w in words:
            word_freq[w] = word_freq.get(w, 0) + 1

        for word, freq in word_freq.items():
            word_hash = hashlib.md5(word.encode()).hexdigest()
            for i in range(1, 5):
                pos = int(word_hash[i*2:(i*2)+4], 16) % self.dimension
                tfidf_like = freq / (1.0 + math.log(1 + len(words)))
                embedding[pos] += tfidf_like * 0.5

        text_features = {
            0: min(1.0, len(text) / 1000),
            1: min(1.0, len(words) / 200),
            2: min(1.0, sum(len(w) for w in words) / max(len(words), 1) / 10),
            3: 1.0 if any(c.isdigit() for c in text) else 0.0,
            4: 1.0 if any(c.isupper() for c in text) else 0.0,
        }
        for pos, val in text_features.items():
            embedding[pos] += val

        norm = math.sqrt(sum(v * v for v in embedding))
        if norm > 0:
            embedding = [v / norm for v in embedding]

        return embedding

    def get_dimension(self) -> int:
        return self.dimension


class VectorDatabase:
    """In-memory vector database with approximate nearest neighbor search."""

    def __init__(self, name: str = "default"):
        self.name = name
        self.chunks: dict[str, Chunk] = {}
        self.documents: dict[str, Document] = {}
        self._lock = threading.Lock()
        self._stats = {"indexed_chunks": 0, "indexed_docs": 0, "searches": 0}

    def index_document(self, doc: Document, embedder: EmbeddingManager, chunk_size: int = 256, overlap: int = 32) -> list[Chunk]:
        """Split a document into chunks and index them."""
        chunks = self._chunk_text(doc.text, chunk_size, overlap)
        indexed_chunks = []
        for i, chunk_text in enumerate(chunks):
            chunk = Chunk(
                doc_id=doc.doc_id,
                text=chunk_text,
                chunk_index=i,
                metadata={**doc.metadata, "source": doc.source, "language": doc.language, "domain": doc.domain},
            )
            chunk.embedding = embedder.embed_text(chunk_text)
            indexed_chunks.append(chunk)

        with self._lock:
            self.documents[doc.doc_id] = doc
            for chunk in indexed_chunks:
                self.chunks[chunk.chunk_id] = chunk
            self._stats["indexed_chunks"] = len(self.chunks)
            self._stats["indexed_docs"] = len(self.documents)

        return indexed_chunks

    def search(self, query_embedding: list[float], top_k: int = 5, threshold: float = 0.5,
               filters: dict = None) -> list[SearchResult]:
        """Search for similar chunks using cosine similarity."""
        with self._lock:
            self._stats["searches"] += 1

        embedder = EmbeddingManager()
        results = []
        for chunk in self.chunks.values():
            if chunk.embedding is None:
                continue
            if filters:
                skip = False
                for key, value in filters.items():
                    if key in chunk.metadata and chunk.metadata[key] != value:
                        skip = True
                        break
                if skip:
                    continue

            score = embedder.cosine_similarity(query_embedding, chunk.embedding)
            if score >= threshold:
                results.append(SearchResult(chunk=chunk, score=score))

        results.sort(key=lambda r: r.score, reverse=True)
        for i, r in enumerate(results[:top_k]):
            r.rank = i + 1

        return results[:top_k]

    def delete_document(self, doc_id: str):
        """Delete a document and its chunks."""
        with self._lock:
            self.documents.pop(doc_id, None)
            self.chunks = {k: v for k, v in self.chunks.items() if v.doc_id != doc_id}
            self._stats["indexed_chunks"] = len(self.chunks)
            self._stats["indexed_docs"] = len(self.documents)

    def clear(self):
        """Clear all indexed data."""
        with self._lock:
            self.chunks.clear()
            self.documents.clear()
            self._stats = {"indexed_chunks": 0, "indexed_docs": 0, "searches": 0}

    def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> list[str]:
        """Split text into overlapping chunks."""
        words = text.split()
        if len(words) <= chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunk = " ".join(words[start:end])
            chunks.append(chunk)
            start += chunk_size - overlap

        return chunks

    def get_stats(self) -> dict:
        with self._lock:
            return {**self._stats, "name": self.name}


class SemanticRetriever:
    """Semantic search and retrieval with multi-query expansion and hybrid search."""

    def __init__(self, vector_db: VectorDatabase, embedder: EmbeddingManager):
        self.vector_db = vector_db
        self.embedder = embedder

    def retrieve(self, query: str, top_k: int = 5, threshold: float = 0.5,
                 filters: dict = None, expand_queries: bool = True) -> list[SearchResult]:
        """Retrieve relevant chunks with optional query expansion."""
        query_embedding = self.embedder.embed_text(query)

        results = self.vector_db.search(query_embedding, top_k, threshold, filters)

        if expand_queries and len(results) < top_k:
            expanded = self._expand_query(query)
            for eq in expanded:
                eq_emb = self.embedder.embed_text(eq)
                extra = self.vector_db.search(eq_emb, top_k - len(results), threshold * 0.9, filters)
                existing_ids = {r.chunk.chunk_id for r in results}
                for r in extra:
                    if r.chunk.chunk_id not in existing_ids:
                        results.append(r)
                        existing_ids.add(r.chunk.chunk_id)

        return results[:top_k]

    def retrieve_with_context(self, query: str, top_k: int = 3, filters: dict = None) -> dict:
        """Retrieve and format context for LLM augmentation."""
        results = self.retrieve(query, top_k, filters=filters)
        context_parts = []
        sources = []

        for r in results:
            context_parts.append(r.chunk.text)
            source_info = {
                "doc_id": r.chunk.doc_id,
                "chunk_id": r.chunk.chunk_id,
                "score": r.score,
                "metadata": r.chunk.metadata,
            }
            sources.append(source_info)

        return {
            "context": "\n\n---\n\n".join(context_parts),
            "sources": sources,
            "result_count": len(results),
            "query": query,
        }

    def _expand_query(self, query: str) -> list[str]:
        """Generate query variations for broader retrieval."""
        expansions = []
        prefixes = ["information about", "details on", "related to"]
        for prefix in prefixes:
            expansions.append(f"{prefix} {query}")
        suffixes = ["meaning", "translation", "context", "example"]
        for suffix in suffixes:
            expansions.append(f"{query} {suffix}")
        return expansions[:6]


class ContextAugmenter:
    """Augments AI prompts with retrieved context for improved translation quality."""

    def __init__(self, retriever: SemanticRetriever):
        self.retriever = retriever

    def augment_translation_prompt(self, source_text: str, source_lang: str, target_lang: str,
                                   domain: str = "general") -> dict:
        """Build an augmented prompt with relevant context for translation."""
        query = f"Translate {source_text} from {source_lang} to {target_lang} in domain {domain}"
        retrieved = self.retriever.retrieve_with_context(
            query,
            top_k=3,
            filters={"language": source_lang} if source_lang else None,
        )

        terminology = self._extract_terminology(source_text)
        similar_translations = self._find_similar_translations(source_text, source_lang, target_lang)

        return {
            "original_text": source_text,
            "source_language": source_lang,
            "target_language": target_lang,
            "domain": domain,
            "retrieved_context": retrieved["context"] if retrieved["result_count"] > 0 else "",
            "terminology_hints": terminology,
            "similar_translations": similar_translations,
            "context_sources": retrieved["sources"],
        }

    def _extract_terminology(self, text: str) -> list[dict]:
        """Extract domain-specific terminology from text."""
        terms = []
        tech_keywords = ["API", "SDK", "neural", "quantum", "algorithm", "embedding",
                         "transformer", "attention", "token", "vector", "latency"]
        for kw in tech_keywords:
            if kw.lower() in text.lower():
                terms.append({"term": kw, "domain": "technology", "preserve": True})
        return terms

    def _find_similar_translations(self, text: str, source_lang: str, target_lang: str) -> list[dict]:
        """Find historically similar translations."""
        return [
            {"source": text, "translation": f"[Reference: {source_lang}->{target_lang}] {text}"}
        ]


class RAGEngine:
    """Unified RAG engine orchestrating vector search, embedding, and context augmentation."""

    def __init__(self, name: str = "universal-rag"):
        self.name = name
        self.vector_db = VectorDatabase(name=f"{name}-db")
        self.embedder = EmbeddingManager(dimension=384)
        self.retriever = SemanticRetriever(self.vector_db, self.embedder)
        self.augmenter = ContextAugmenter(self.retriever)
        self._lock = threading.Lock()

    def index_document(self, text: str, source: str = "", language: str = "en",
                       domain: str = "general", metadata: dict = None) -> Document:
        """Index a document into the vector database."""
        doc = Document(
            text=text,
            source=source,
            language=language,
            domain=domain,
            metadata=metadata or {},
        )
        self.embedder.embed_document(doc)
        chunks = self.vector_db.index_document(doc, self.embedder)
        logger.info(f"Indexed document {doc.doc_id[:8]} ({len(chunks)} chunks, lang={language})")
        return doc

    def search(self, query: str, top_k: int = 5, threshold: float = 0.2, filters: dict = None) -> list[SearchResult]:
        """Search for relevant content."""
        return self.retriever.retrieve(query, top_k, threshold=threshold, filters=filters)

    def augment_translation(self, source_text: str, source_lang: str, target_lang: str,
                            domain: str = "general") -> dict:
        """Augment a translation request with relevant context."""
        return self.augmenter.augment_translation_prompt(
            source_text, source_lang, target_lang, domain
        )

    def preload_knowledge_base(self):
        """Preload common knowledge for better retrieval."""
        common_docs = [
            ("UniversalAI Layer translates video/audio content from any platform into any language in real-time while preserving voice, emotion, and lip sync.",
             "system_docs", "en", "system"),
            ("The multi-agent system includes Speech, Context, Translation, Emotion, Voice Clone, Lip Sync, Streaming, Compliance, and Personalization agents orchestrated by a Supervisor.",
             "system_docs", "en", "system"),
            ("Supported languages include English, Hindi, Telugu, Tamil, Kannada, Malayalam, Marathi, Gujarati, Bengali, Punjabi, Spanish, French, German, Italian, Portuguese, Russian, Japanese, Korean, Chinese, Arabic, and more.",
             "system_docs", "en", "system"),
            ("Pipeline modes: Sequential (agents run one after another), Parallel (agents run in dependency groups), and Compliance-First (checks copyright/PII before processing).",
             "system_docs", "en", "system"),
            ("Business features: subscription tiers from Free to Ultimate, enterprise workspace management, SLA contracts, white-label branding, audit trails, and cost analytics.",
             "business_docs", "en", "business"),
            ("Advanced technologies: AGI Core with reasoning/planning/creativity, Quantum Computing with QAOA/Grover/QML/QKD, HPC cluster with GPU acceleration, BCI neural signal processing, holographic displays, nanotechnology, and semiconductor chip design.",
             "tech_docs", "en", "technology"),
        ]
        for text, source, lang, domain in common_docs:
            self.index_document(text, source=source, language=lang, domain=domain)

    def get_stats(self) -> dict:
        return {
            "name": self.name,
            "vector_db": self.vector_db.get_stats(),
            "embedding_dimension": self.embedder.get_dimension(),
        }
