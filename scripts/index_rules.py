#!/usr/bin/env python3
"""Script to index all rules into Pinecone vector database."""

import sys
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rule_storage import RuleLoader
from src.vector_search import VectorSearchService
from src.ai_orchestrator import EmbeddingService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Index all rules into Pinecone."""
    logger.info("=" * 60)
    logger.info("MCP Framework - Rule Indexing Script")
    logger.info("=" * 60)

    # Initialize components
    logger.info("\n1. Initializing components...")
    
    rule_loader = RuleLoader(rules_dir="rules")
    embedding_service = EmbeddingService()
    vector_search = VectorSearchService(
        index_name="mcp-rules",
        dimension=768
    )

    if not embedding_service.available:
        logger.error("❌ Embedding service not available")
        return 1

    if not vector_search.available:
        logger.error("❌ Vector search service not available")
        logger.error("   Make sure PINECONE_API_KEY environment variable is set")
        return 1

    # Load rules
    logger.info("\n2. Loading rules from disk...")
    rules_count = rule_loader.load_all_rules()
    
    if rules_count == 0:
        logger.error("❌ No rules found")
        return 1

    logger.info(f"✓ Loaded {rules_count} rules")

    # Get rule statistics
    stats = rule_loader.get_stats()
    logger.info(f"\nRule Statistics:")
    logger.info(f"  Total Rules: {stats['total_rules']}")
    logger.info(f"  Frameworks: {stats['frameworks']}")
    logger.info(f"  Categories: {stats['categories']}")
    logger.info(f"  Tags: {stats['tags']}")
    
    logger.info(f"\nFramework Breakdown:")
    for framework, count in stats['framework_breakdown'].items():
        logger.info(f"  {framework}: {count} rules")

    # Generate embeddings and prepare vectors
    logger.info("\n3. Generating embeddings...")
    
    rules = rule_loader.get_all_rules()
    vectors_to_upsert = []
    failed_count = 0

    for i, rule in enumerate(rules, 1):
        logger.info(f"  [{i}/{len(rules)}] Processing: {rule.id}")
        
        # Generate embedding for rule content
        embedding_text = f"{rule.title}\n\n{rule.content}"
        embedding = embedding_service.generate_embedding(embedding_text)
        
        if not embedding:
            logger.warning(f"  ⚠️  Failed to generate embedding for: {rule.id}")
            failed_count += 1
            continue

        # Prepare vector data
        vector_data = {
            'id': rule.id,
            'embedding': embedding,
            'metadata': rule.to_vector_metadata()
        }
        vectors_to_upsert.append(vector_data)

    logger.info(f"\n✓ Generated {len(vectors_to_upsert)} embeddings")
    if failed_count > 0:
        logger.warning(f"⚠️  Failed to generate {failed_count} embeddings")

    # Upsert to Pinecone
    logger.info("\n4. Upserting vectors to Pinecone...")
    
    success = vector_search.upsert_rules(vectors_to_upsert)
    
    if not success:
        logger.error("❌ Failed to upsert vectors")
        return 1

    logger.info("✓ Successfully upserted all vectors")

    # Verify indexing
    logger.info("\n5. Verifying index...")
    
    index_stats = vector_search.get_stats()
    logger.info(f"\nIndex Statistics:")
    logger.info(f"  Available: {index_stats.get('available', False)}")
    logger.info(f"  Total Vectors: {index_stats.get('total_vectors', 0)}")
    logger.info(f"  Dimension: {index_stats.get('dimension', 0)}")
    logger.info(f"  Index Fullness: {index_stats.get('index_fullness', 0):.2%}")

    # Test search
    logger.info("\n6. Testing search...")
    
    test_query = "How do I implement OAuth2 authentication in FastAPI?"
    logger.info(f"  Test Query: {test_query}")
    
    test_embedding = embedding_service.generate_embedding(test_query)
    if test_embedding:
        from src.vector_search import SearchQuery
        
        search_query = SearchQuery(
            embedding=test_embedding,
            framework="fastapi",
            top_k=5,
            min_score=0.5
        )
        
        results = vector_search.search(search_query)
        
        logger.info(f"\n  Search Results ({len(results)} found):")
        for i, result in enumerate(results, 1):
            logger.info(f"    {i}. {result.rule_id} (score: {result.score:.3f})")
            logger.info(f"       {result.metadata.get('title', 'N/A')}")

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("✓ Indexing Complete!")
    logger.info("=" * 60)
    logger.info(f"\nSummary:")
    logger.info(f"  Rules Loaded: {rules_count}")
    logger.info(f"  Embeddings Generated: {len(vectors_to_upsert)}")
    logger.info(f"  Vectors Indexed: {index_stats.get('total_vectors', 0)}")
    logger.info(f"  Failed: {failed_count}")
    logger.info("\nThe MCP Framework is ready to use!")
    logger.info("=" * 60)

    return 0


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("\n\nIndexing cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ Unexpected error: {e}", exc_info=True)
        sys.exit(1)

