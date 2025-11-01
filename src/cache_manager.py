"""Cache manager for compressed documentation delivery and Redis caching."""

import gzip
import json
import pickle
import os
import hashlib
import logging
from pathlib import Path
from typing import Optional, Literal, Dict, Any
from dataclasses import dataclass

# Configure logging
logger = logging.getLogger(__name__)

CacheFormat = Literal["json", "json_gz", "pickle", "pickle_gz"]

# Try to import Redis (optional dependency)
try:
    import redis

    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available. Install redis-py for Redis caching support.")


@dataclass
class CacheEntry:
    """Represents a cache entry with metadata."""

    key: str
    data: Any
    timestamp: float
    ttl: int
    hit_count: int = 0


class RedisCache:
    """
    Redis-based cache implementation for MCP context caching.
    Implements the caching strategy described in the architecture.
    """

    def __init__(self, redis_url: Optional[str] = None, default_ttl: int = 3600):
        """
        Initialize Redis cache.

        Args:
            redis_url: Redis connection URL (defaults to env REDIS_URL)
            default_ttl: Default TTL in seconds (1 hour)
        """
        self.default_ttl = default_ttl
        self.redis_client = None
        self.available = False

        if not REDIS_AVAILABLE:
            logger.warning("Redis not available - caching disabled")
            return

        try:
            redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379")
            self.redis_client = redis.from_url(redis_url, decode_responses=True)

            # Test connection
            self.redis_client.ping()
            self.available = True
            logger.info(f"✓ Redis cache connected: {redis_url}")

        except Exception as e:
            logger.warning(f"Redis connection failed: {e}")
            self.available = False

    def generate_cache_key(
        self, framework: str, focus_areas: list, tags: list = None
    ) -> str:
        """
        Generate cache key as described in architecture.
        Format: mcp:v1:{framework}:{focus_areas_hash}

        Args:
            framework: Framework name (e.g., "fastapi")
            focus_areas: List of focus areas (e.g., ["security", "oauth2"])
            tags: Optional additional tags

        Returns:
            Cache key string
        """
        # Normalize inputs
        framework = framework.lower() if framework else "general"
        focus_areas = [area.lower() for area in (focus_areas or [])]
        tags = [tag.lower() for tag in (tags or [])]

        # Create hash of focus areas and tags
        combined = sorted(focus_areas + tags)
        areas_str = ",".join(combined)
        areas_hash = hashlib.md5(areas_str.encode()).hexdigest()[:8]

        return f"mcp:v1:{framework}:{areas_hash}"

    def get(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Get cached response.

        Args:
            cache_key: Cache key

        Returns:
            Cached data or None if not found/expired
        """
        if not self.available:
            return None

        try:
            cached_data = self.redis_client.get(cache_key)
            if cached_data:
                data = json.loads(cached_data)
                logger.info(f"✓ Cache HIT: {cache_key}")
                return data
            else:
                logger.info(f"✗ Cache MISS: {cache_key}")
                return None

        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None

    def set(
        self, cache_key: str, data: Dict[str, Any], ttl: Optional[int] = None
    ) -> bool:
        """
        Store data in cache.

        Args:
            cache_key: Cache key
            data: Data to cache
            ttl: TTL in seconds (defaults to default_ttl)

        Returns:
            True if successful, False otherwise
        """
        if not self.available:
            return False

        try:
            ttl = ttl or self.default_ttl
            cached_data = json.dumps(data)

            result = self.redis_client.setex(cache_key, ttl, cached_data)
            if result:
                logger.info(f"✓ Cache SET: {cache_key} (TTL: {ttl}s)")
                return True
            return False

        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False

    def delete(self, cache_key: str) -> bool:
        """Delete cache entry."""
        if not self.available:
            return False

        try:
            result = self.redis_client.delete(cache_key)
            logger.info(f"✓ Cache DELETE: {cache_key}")
            return bool(result)
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False

    def clear_pattern(self, pattern: str) -> int:
        """Clear cache entries matching pattern."""
        if not self.available:
            return 0

        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                deleted = self.redis_client.delete(*keys)
                logger.info(f"✓ Cache CLEAR: {deleted} keys matching {pattern}")
                return deleted
            return 0
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return 0


class CacheManager:
    """
    Enhanced cache manager with Redis support and compressed documentation delivery.
    Implements both Redis caching for query responses and file-based caching for documents.
    """

    def __init__(self, cache_dir: str = "cache", enable_redis: bool = True):
        """
        Initialize cache manager.

        Args:
            cache_dir: Directory containing cache files
            enable_redis: Whether to enable Redis caching
        """
        self.cache_dir = Path(cache_dir)
        self._manifest: Optional[dict] = None

        # Initialize Redis cache
        self.redis_cache = RedisCache() if enable_redis else None

        # Cache statistics
        self.stats = {
            "redis_hits": 0,
            "redis_misses": 0,
            "file_cache_hits": 0,
            "file_cache_misses": 0,
        }

    def load_manifest(self) -> dict:
        """Load cache manifest."""
        if self._manifest is not None:
            return self._manifest

        manifest_path = self.cache_dir / "manifest.json"

        if not manifest_path.exists():
            return {}

        with open(manifest_path, "r") as f:
            self._manifest = json.load(f)

        return self._manifest

    def get_cache(self, format: CacheFormat = "json_gz") -> Optional[dict]:
        """
        Load cache in specified format.

        Args:
            format: Cache format to load

        Returns:
            Cache data or None if not available
        """
        manifest = self.load_manifest()

        if not manifest or "files" not in manifest:
            return None

        filename = manifest["files"].get(format)
        if not filename:
            return None

        filepath = self.cache_dir / filename
        if not filepath.exists():
            return None

        if format == "json":
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)

        elif format == "json_gz":
            with gzip.open(filepath, "rb") as f:
                return json.loads(f.read().decode("utf-8"))

        elif format == "pickle":
            with open(filepath, "rb") as f:
                return pickle.load(f)

        elif format == "pickle_gz":
            with gzip.open(filepath, "rb") as f:
                return pickle.load(f)

        return None

    def get_document(
        self, doc_name: str, format: CacheFormat = "json_gz"
    ) -> Optional[str]:
        """
        Get a specific document from cache.

        Args:
            doc_name: Document name (rules, skills, or steering)
            format: Cache format to use

        Returns:
            Document content or None
        """
        cache_data = self.get_cache(format)

        if not cache_data or "documents" not in cache_data:
            return None

        return cache_data["documents"].get(doc_name)

    def get_cache_info(self) -> dict:
        """
        Get information about available caches.

        Returns:
            Cache information
        """
        manifest = self.load_manifest()

        if not manifest:
            return {"available": False, "message": "No cache available"}

        return {
            "available": True,
            "version": manifest.get("version"),
            "build_time": manifest.get("build_time"),
            "formats": list(manifest.get("files", {}).keys()),
            "sizes": manifest.get("sizes", {}),
            "recommended_format": "json_gz",
        }

    def get_optimal_format(self) -> CacheFormat:
        """
        Get the most efficient cache format available.

        Returns:
            Optimal cache format
        """
        manifest = self.load_manifest()

        if not manifest or "sizes" not in manifest:
            return "json"

        sizes = manifest["sizes"]

        if "pickle_gz" in sizes and "json_gz" in sizes:
            return "pickle_gz" if sizes["pickle_gz"] < sizes["json_gz"] else "json_gz"
        elif "json_gz" in sizes:
            return "json_gz"
        elif "pickle" in sizes:
            return "pickle"
        else:
            return "json"

    # Redis Cache Methods (for query response caching)

    def get_query_cache(
        self, framework: str, focus_areas: list, tags: list = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached query response from Redis.

        Args:
            framework: Framework name
            focus_areas: List of focus areas
            tags: Optional tags

        Returns:
            Cached response or None
        """
        if not self.redis_cache or not self.redis_cache.available:
            return None

        cache_key = self.redis_cache.generate_cache_key(framework, focus_areas, tags)
        result = self.redis_cache.get(cache_key)

        if result:
            self.stats["redis_hits"] += 1
        else:
            self.stats["redis_misses"] += 1

        return result

    def set_query_cache(
        self,
        framework: str,
        focus_areas: list,
        response_data: Dict[str, Any],
        tags: list = None,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Cache query response in Redis.

        Args:
            framework: Framework name
            focus_areas: List of focus areas
            response_data: Response data to cache
            tags: Optional tags
            ttl: TTL in seconds

        Returns:
            True if successful
        """
        if not self.redis_cache or not self.redis_cache.available:
            return False

        cache_key = self.redis_cache.generate_cache_key(framework, focus_areas, tags)
        return self.redis_cache.set(cache_key, response_data, ttl)

    def invalidate_cache_pattern(self, pattern: str) -> int:
        """
        Invalidate cache entries matching pattern.

        Args:
            pattern: Pattern to match (e.g., "mcp:v1:fastapi:*")

        Returns:
            Number of keys deleted
        """
        if not self.redis_cache or not self.redis_cache.available:
            return 0

        return self.redis_cache.clear_pattern(pattern)

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache statistics
        """
        total_redis = self.stats["redis_hits"] + self.stats["redis_misses"]
        redis_hit_rate = (
            (self.stats["redis_hits"] / total_redis * 100) if total_redis > 0 else 0
        )

        total_file = self.stats["file_cache_hits"] + self.stats["file_cache_misses"]
        file_hit_rate = (
            (self.stats["file_cache_hits"] / total_file * 100) if total_file > 0 else 0
        )

        return {
            "redis_available": self.redis_cache.available
            if self.redis_cache
            else False,
            "redis_hits": self.stats["redis_hits"],
            "redis_misses": self.stats["redis_misses"],
            "redis_hit_rate": f"{redis_hit_rate:.1f}%",
            "file_cache_hits": self.stats["file_cache_hits"],
            "file_cache_misses": self.stats["file_cache_misses"],
            "file_hit_rate": f"{file_hit_rate:.1f}%",
        }
