"""Vector search service using Pinecone for semantic rule matching."""

import os
import time
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

# Configure logging
logger = logging.getLogger(__name__)

# Try to import Pinecone (optional dependency)
try:
    from pinecone import Pinecone, ServerlessSpec

    PINECONE_AVAILABLE = True
except ImportError:
    PINECONE_AVAILABLE = False
    logger.warning(
        "Pinecone not available. Install pinecone-client for vector search support."
    )


@dataclass
class SearchResult:
    """Represents a single search result from vector database."""

    rule_id: str
    score: float
    metadata: Dict[str, Any]
    content: Optional[str] = None


@dataclass
class SearchQuery:
    """Represents a vector search query."""

    embedding: List[float]
    framework: Optional[str] = None
    language: Optional[str] = None
    tags: Optional[List[str]] = None
    top_k: int = 15
    min_score: float = 0.7


class VectorSearchService:
    """
    Vector search service using Pinecone for semantic rule matching.
    Implements Step 5 of the MCP server processing architecture.

    Architecture:
    - Uses Pinecone Serverless (FREE tier)
    - 768-dimensional embeddings (all-mpnet-base-v2)
    - Metadata filtering by framework, language, tags
    - Target: <50ms search latency
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        environment: str = "us-east-1",
        index_name: str = "mcp-rules",
        dimension: int = 768,
    ):
        """
        Initialize vector search service.

        Args:
            api_key: Pinecone API key (defaults to env PINECONE_API_KEY)
            environment: Pinecone environment/region
            index_name: Name of the Pinecone index
            dimension: Embedding dimension (768 for all-mpnet-base-v2)
        """
        self.index_name = index_name
        self.dimension = dimension
        self.environment = environment
        self.pc = None
        self.index = None
        self.available = False

        if not PINECONE_AVAILABLE:
            logger.warning("Pinecone not available - vector search disabled")
            return

        try:
            api_key = api_key or os.getenv("PINECONE_API_KEY")
            if not api_key:
                logger.warning("PINECONE_API_KEY not set - vector search disabled")
                return

            logger.info("Initializing Pinecone vector search...")
            start_time = time.time()

            # Initialize Pinecone client
            self.pc = Pinecone(api_key=api_key)

            # Check if index exists, create if not
            existing_indexes = [idx.name for idx in self.pc.list_indexes()]

            if index_name not in existing_indexes:
                logger.info(f"Creating Pinecone index: {index_name}")
                self.pc.create_index(
                    name=index_name,
                    dimension=dimension,
                    metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region=environment),
                )
                logger.info(f"✓ Created Pinecone index: {index_name}")

            # Connect to index
            self.index = self.pc.Index(index_name)
            self.available = True

            init_time = (time.time() - start_time) * 1000
            logger.info(f"✓ Pinecone vector search initialized in {init_time:.2f}ms")

        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {e}")
            self.available = False

    def search(self, query: SearchQuery) -> List[SearchResult]:
        """
        Search for relevant rules using semantic similarity.

        Args:
            query: Search query with embedding and filters

        Returns:
            List of search results sorted by relevance
        """
        if not self.available:
            logger.warning("Vector search not available")
            return []

        try:
            start_time = time.time()

            # Build metadata filter
            filter_dict = self._build_filter(query)

            # Perform vector search
            results = self.index.query(
                vector=query.embedding,
                top_k=query.top_k,
                include_metadata=True,
                filter=filter_dict if filter_dict else None,
            )

            # Convert to SearchResult objects
            search_results = []
            for match in results.matches:
                if match.score >= query.min_score:
                    search_results.append(
                        SearchResult(
                            rule_id=match.id,
                            score=match.score,
                            metadata=match.metadata or {},
                            content=match.metadata.get("content")
                            if match.metadata
                            else None,
                        )
                    )

            search_time = (time.time() - start_time) * 1000
            logger.info(
                f"✓ Vector search completed in {search_time:.2f}ms "
                f"({len(search_results)}/{len(results.matches)} results above threshold)"
            )

            return search_results

        except Exception as e:
            logger.error(f"Vector search error: {e}")
            return []

    def upsert_rules(self, rules: List[Dict[str, Any]]) -> bool:
        """
        Upsert rules into the vector database.

        Args:
            rules: List of rule dictionaries with id, embedding, and metadata

        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            logger.warning("Vector search not available")
            return False

        try:
            start_time = time.time()

            # Prepare vectors for upsert
            vectors = []
            for rule in rules:
                if "id" not in rule or "embedding" not in rule:
                    logger.warning(
                        f"Skipping rule without id or embedding: {rule.get('id', 'unknown')}"
                    )
                    continue

                vector_data = {
                    "id": rule["id"],
                    "values": rule["embedding"],
                    "metadata": rule.get("metadata", {}),
                }
                vectors.append(vector_data)

            if not vectors:
                logger.warning("No valid vectors to upsert")
                return False

            # Upsert in batches of 100
            batch_size = 100
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i : i + batch_size]
                self.index.upsert(vectors=batch)

            upsert_time = (time.time() - start_time) * 1000
            logger.info(f"✓ Upserted {len(vectors)} rules in {upsert_time:.2f}ms")

            return True

        except Exception as e:
            logger.error(f"Rule upsert error: {e}")
            return False

    def delete_rule(self, rule_id: str) -> bool:
        """
        Delete a rule from the vector database.

        Args:
            rule_id: ID of the rule to delete

        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            return False

        try:
            self.index.delete(ids=[rule_id])
            logger.info(f"✓ Deleted rule: {rule_id}")
            return True

        except Exception as e:
            logger.error(f"Rule deletion error: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """
        Get index statistics.

        Returns:
            Dictionary with index stats
        """
        if not self.available:
            return {"available": False}

        try:
            stats = self.index.describe_index_stats()
            return {
                "available": True,
                "total_vectors": stats.total_vector_count,
                "dimension": stats.dimension,
                "index_fullness": stats.index_fullness,
                "namespaces": stats.namespaces,
            }

        except Exception as e:
            logger.error(f"Stats retrieval error: {e}")
            return {"available": False, "error": str(e)}

    def _build_filter(self, query: SearchQuery) -> Optional[Dict[str, Any]]:
        """
        Build Pinecone metadata filter from query.

        Args:
            query: Search query with filter criteria

        Returns:
            Pinecone filter dictionary or None
        """
        filters = []

        # Framework filter
        if query.framework:
            filters.append({"framework": {"$eq": query.framework.lower()}})

        # Language filter
        if query.language:
            filters.append({"language": {"$eq": query.language.lower()}})

        # Tags filter (match any tag)
        if query.tags:
            tag_filters = [{"tags": {"$in": [tag.lower()]}} for tag in query.tags]
            if len(tag_filters) == 1:
                filters.append(tag_filters[0])
            else:
                filters.append({"$or": tag_filters})

        # Combine filters with AND
        if not filters:
            return None
        elif len(filters) == 1:
            return filters[0]
        else:
            return {"$and": filters}

    def clear_index(self) -> bool:
        """
        Clear all vectors from the index (use with caution).

        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            return False

        try:
            self.index.delete(delete_all=True)
            logger.warning("⚠️  Cleared all vectors from index")
            return True

        except Exception as e:
            logger.error(f"Index clear error: {e}")
            return False
