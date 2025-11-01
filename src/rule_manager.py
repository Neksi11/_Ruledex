"""
Easy Rule Management System for MCP Framework.

This module provides a simple interface for adding, updating, and managing rules
with automatic indexing to Pinecone vector database.
"""

import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class RuleMetadata:
    """Rule metadata structure."""

    id: str
    title: str
    framework: str
    language: str
    category: str
    priority: str
    version: str
    tags: List[str]
    created_at: str
    updated_at: str
    author: Optional[str] = None
    description: Optional[str] = None


class RuleManager:
    """
    Easy-to-use rule management system.

    Features:
    - Add new rules with automatic ID generation
    - Update existing rules
    - Delete rules
    - Automatic Pinecone indexing
    - Validation and error checking
    - Batch operations
    """

    def __init__(self, rules_dir: str = "rules", auto_index: bool = True):
        """
        Initialize rule manager.

        Args:
            rules_dir: Directory containing rule files
            auto_index: Automatically index to Pinecone after changes
        """
        self.rules_dir = Path(rules_dir)
        self.auto_index = auto_index

        # Ensure rules directory exists
        self.rules_dir.mkdir(parents=True, exist_ok=True)

        logger.info(
            f"RuleManager initialized: rules_dir={rules_dir}, auto_index={auto_index}"
        )

    def create_rule(
        self,
        title: str,
        framework: str,
        language: str,
        category: str,
        content: str,
        tags: List[str],
        priority: str = "medium",
        author: Optional[str] = None,
        description: Optional[str] = None,
        custom_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a new rule file with automatic indexing.

        Args:
            title: Rule title
            framework: Framework name (e.g., 'fastapi', 'react')
            language: Programming language (e.g., 'python', 'javascript')
            category: Category (e.g., 'security', 'performance')
            content: Rule content in markdown
            tags: List of tags
            priority: Priority level (low, medium, high)
            author: Author name
            description: Short description
            custom_id: Custom rule ID (auto-generated if not provided)

        Returns:
            Dictionary with rule metadata and file path
        """
        # Generate rule ID
        if custom_id:
            rule_id = custom_id
        else:
            rule_id = self._generate_rule_id(title, framework, category)

        # Create metadata
        metadata = RuleMetadata(
            id=rule_id,
            title=title,
            framework=framework,
            language=language,
            category=category,
            priority=priority,
            version="1.0.0",
            tags=tags,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            author=author,
            description=description,
        )

        # Create rule file content
        file_content = self._format_rule_file(metadata, content)

        # Determine file path
        file_path = self._get_rule_file_path(framework, category, rule_id)

        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Write file
        file_path.write_text(file_content, encoding="utf-8")

        logger.info(f"✓ Created rule: {rule_id} at {file_path}")

        # Auto-index to Pinecone
        if self.auto_index:
            self._index_rule(file_path)

        return {
            "rule_id": rule_id,
            "file_path": str(file_path),
            "metadata": asdict(metadata),
            "indexed": self.auto_index,
        }

    def update_rule(
        self,
        rule_id: str,
        content: Optional[str] = None,
        metadata_updates: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Update an existing rule.

        Args:
            rule_id: Rule ID to update
            content: New content (if None, keeps existing)
            metadata_updates: Dictionary of metadata fields to update

        Returns:
            Dictionary with updated rule info
        """
        # Find rule file
        rule_file = self._find_rule_file(rule_id)

        if not rule_file:
            raise FileNotFoundError(f"Rule not found: {rule_id}")

        # Parse existing rule
        existing_metadata, existing_content = self._parse_rule_file(rule_file)

        # Update metadata
        if metadata_updates:
            for key, value in metadata_updates.items():
                if hasattr(existing_metadata, key):
                    setattr(existing_metadata, key, value)

        # Update timestamp
        existing_metadata.updated_at = datetime.now().isoformat()

        # Use new content or keep existing
        new_content = content if content is not None else existing_content

        # Create updated file content
        file_content = self._format_rule_file(existing_metadata, new_content)

        # Write file
        rule_file.write_text(file_content, encoding="utf-8")

        logger.info(f"✓ Updated rule: {rule_id}")

        # Re-index to Pinecone
        if self.auto_index:
            self._index_rule(rule_file)

        return {
            "rule_id": rule_id,
            "file_path": str(rule_file),
            "metadata": asdict(existing_metadata),
            "indexed": self.auto_index,
        }

    def delete_rule(
        self, rule_id: str, remove_from_index: bool = True
    ) -> Dict[str, Any]:
        """
        Delete a rule file.

        Args:
            rule_id: Rule ID to delete
            remove_from_index: Remove from Pinecone index

        Returns:
            Dictionary with deletion info
        """
        # Find rule file
        rule_file = self._find_rule_file(rule_id)

        if not rule_file:
            raise FileNotFoundError(f"Rule not found: {rule_id}")

        # Remove from Pinecone
        if remove_from_index:
            self._remove_from_index(rule_id)

        # Delete file
        rule_file.unlink()

        logger.info(f"✓ Deleted rule: {rule_id}")

        return {
            "rule_id": rule_id,
            "deleted": True,
            "removed_from_index": remove_from_index,
        }

    def list_rules(
        self,
        framework: Optional[str] = None,
        category: Optional[str] = None,
        language: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        List all rules with optional filtering.

        Args:
            framework: Filter by framework
            category: Filter by category
            language: Filter by language

        Returns:
            List of rule metadata dictionaries
        """
        rules = []

        for rule_file in self.rules_dir.rglob("*.md"):
            try:
                metadata, _ = self._parse_rule_file(rule_file)

                # Apply filters
                if framework and metadata.framework != framework:
                    continue
                if category and metadata.category != category:
                    continue
                if language and metadata.language != language:
                    continue

                rules.append(
                    {
                        "rule_id": metadata.id,
                        "title": metadata.title,
                        "framework": metadata.framework,
                        "language": metadata.language,
                        "category": metadata.category,
                        "tags": metadata.tags,
                        "file_path": str(rule_file),
                    }
                )
            except Exception as e:
                logger.warning(f"Failed to parse rule file {rule_file}: {e}")

        return rules

    def reindex_all(self) -> Dict[str, Any]:
        """
        Reindex all rules to Pinecone.

        Returns:
            Dictionary with indexing statistics
        """
        logger.info("Starting full reindex...")

        indexed = 0
        failed = 0

        for rule_file in self.rules_dir.rglob("*.md"):
            try:
                self._index_rule(rule_file)
                indexed += 1
            except Exception as e:
                logger.error(f"Failed to index {rule_file}: {e}")
                failed += 1

        logger.info(f"✓ Reindex complete: {indexed} indexed, {failed} failed")

        return {"indexed": indexed, "failed": failed, "total": indexed + failed}

    # Private helper methods

    def _generate_rule_id(self, title: str, framework: str, category: str) -> str:
        """Generate a unique rule ID."""
        # Create slug from title
        slug = title.lower().replace(" ", "-").replace("_", "-")
        # Remove special characters
        slug = "".join(c for c in slug if c.isalnum() or c == "-")
        # Combine with framework and category
        rule_id = f"{framework}-{category}-{slug}"
        return rule_id

    def _get_rule_file_path(self, framework: str, category: str, rule_id: str) -> Path:
        """Get the file path for a rule."""
        # Organize by category/framework
        return self.rules_dir / category / f"{rule_id}.md"

    def _format_rule_file(self, metadata: RuleMetadata, content: str) -> str:
        """Format rule file with YAML frontmatter."""
        # Convert metadata to dict
        meta_dict = asdict(metadata)

        # Create YAML frontmatter
        yaml_content = yaml.dump(meta_dict, default_flow_style=False, sort_keys=False)

        # Combine with content
        return f"---\n{yaml_content}---\n\n{content}"

    def _parse_rule_file(self, file_path: Path) -> tuple[RuleMetadata, str]:
        """Parse rule file and extract metadata and content."""
        content = file_path.read_text(encoding="utf-8")

        # Split frontmatter and content
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                yaml_content = parts[1]
                markdown_content = parts[2].strip()

                # Parse YAML
                meta_dict = yaml.safe_load(yaml_content)
                metadata = RuleMetadata(**meta_dict)

                return metadata, markdown_content

        raise ValueError(f"Invalid rule file format: {file_path}")

    def _find_rule_file(self, rule_id: str) -> Optional[Path]:
        """Find rule file by ID."""
        for rule_file in self.rules_dir.rglob("*.md"):
            try:
                metadata, _ = self._parse_rule_file(rule_file)
                if metadata.id == rule_id:
                    return rule_file
            except Exception:
                continue
        return None

    def _index_rule(self, file_path: Path):
        """Index a single rule to Pinecone."""
        try:
            from src.vector_search import VectorSearch

            vector_search = VectorSearch()
            metadata, content = self._parse_rule_file(file_path)

            # Index to Pinecone
            vector_search.index_document(
                doc_id=metadata.id,
                text=f"{metadata.title}\n\n{content}",
                metadata={
                    "framework": metadata.framework,
                    "language": metadata.language,
                    "category": metadata.category,
                    "tags": metadata.tags,
                },
            )

            logger.info(f"✓ Indexed to Pinecone: {metadata.id}")
        except Exception as e:
            logger.error(f"Failed to index {file_path}: {e}")
            raise

    def _remove_from_index(self, rule_id: str):
        """Remove rule from Pinecone index."""
        try:
            from src.vector_search import VectorSearch

            vector_search = VectorSearch()
            vector_search.delete_document(rule_id)

            logger.info(f"✓ Removed from Pinecone: {rule_id}")
        except Exception as e:
            logger.error(f"Failed to remove from index {rule_id}: {e}")
            raise
