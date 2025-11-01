"""Context assembly for building comprehensive development context."""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from src.rule_storage import Rule
from src.vector_search import SearchResult
from src.ai_orchestrator import QueryAnalysis

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class ContextSection:
    """Represents a section of the assembled context."""

    title: str
    content: str
    priority: int = 0  # Higher priority = more important
    token_count: int = 0
    rules: List[str] = field(default_factory=list)  # Rule IDs


@dataclass
class AssembledContext:
    """Represents the complete assembled context."""

    query_analysis: QueryAnalysis
    sections: List[ContextSection]
    total_tokens: int
    rules_included: List[str]
    gates_applied: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)


class ContextBuilder:
    """
    Builds comprehensive development context from rules and query analysis.
    Implements Step 8 of the MCP server processing architecture.

    Context Structure:
    1. Framework-Specific Rules (highest priority)
    2. Security Requirements
    3. Testing Requirements
    4. Code Examples
    5. Best Practices
    6. Common Pitfalls

    Token Management:
    - Target: 15,000 tokens
    - Maximum: 200,000 tokens (Claude limit)
    - Priority-based inclusion
    """

    def __init__(
        self,
        target_tokens: int = 15000,
        max_tokens: int = 200000,
        min_rules: int = 5,
        max_rules: int = 15,
    ):
        """
        Initialize context builder.

        Args:
            target_tokens: Target token count for context
            max_tokens: Maximum allowed tokens
            min_rules: Minimum number of rules to include
            max_rules: Maximum number of rules to include
        """
        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.min_rules = min_rules
        self.max_rules = max_rules

    def build_context(
        self,
        query_analysis: QueryAnalysis,
        search_results: List[SearchResult],
        rules: Dict[str, Rule],
    ) -> AssembledContext:
        """
        Build comprehensive context from query analysis and search results.

        Args:
            query_analysis: Analyzed query with intent, framework, etc.
            search_results: Vector search results
            rules: Dictionary of all available rules

        Returns:
            Assembled context with sections and metadata
        """
        logger.info(
            f"Building context for query: {query_analysis.original_query[:50]}..."
        )

        # Initialize sections
        sections: List[ContextSection] = []
        total_tokens = 0
        rules_included: List[str] = []
        gates_applied: List[str] = []

        # 1. Framework-specific rules (highest priority)
        if query_analysis.framework:
            framework_section = self._build_framework_section(
                query_analysis, search_results, rules
            )
            if framework_section:
                sections.append(framework_section)
                total_tokens += framework_section.token_count
                rules_included.extend(framework_section.rules)
                gates_applied.append(f"Framework Gate: {query_analysis.framework}")

        # 2. Security requirements
        security_section = self._build_security_section(
            query_analysis, search_results, rules
        )
        if security_section:
            sections.append(security_section)
            total_tokens += security_section.token_count
            rules_included.extend(security_section.rules)
            gates_applied.append("Security Gate")

        # 3. Testing requirements
        testing_section = self._build_testing_section(
            query_analysis, search_results, rules
        )
        if testing_section:
            sections.append(testing_section)
            total_tokens += testing_section.token_count
            rules_included.extend(testing_section.rules)
            gates_applied.append("Testing Gate")

        # 4. Best practices and patterns
        patterns_section = self._build_patterns_section(
            query_analysis, search_results, rules
        )
        if patterns_section:
            sections.append(patterns_section)
            total_tokens += patterns_section.token_count
            rules_included.extend(patterns_section.rules)

        # 5. Optimize token usage
        sections = self._optimize_sections(sections, total_tokens)
        total_tokens = sum(s.token_count for s in sections)

        # Build metadata
        metadata = {
            "query": query_analysis.original_query,
            "intent": query_analysis.intent,
            "framework": query_analysis.framework,
            "language": query_analysis.language,
            "focus_areas": query_analysis.focus_areas,
            "complexity": query_analysis.complexity,
            "confidence": query_analysis.confidence,
            "sections_count": len(sections),
            "rules_count": len(set(rules_included)),
        }

        logger.info(
            f"✓ Context built: {len(sections)} sections, "
            f"{len(set(rules_included))} rules, {total_tokens} tokens"
        )

        return AssembledContext(
            query_analysis=query_analysis,
            sections=sections,
            total_tokens=total_tokens,
            rules_included=list(set(rules_included)),
            gates_applied=gates_applied,
            metadata=metadata,
        )

    def _build_framework_section(
        self,
        query_analysis: QueryAnalysis,
        search_results: List[SearchResult],
        rules: Dict[str, Rule],
    ) -> Optional[ContextSection]:
        """Build framework-specific section."""
        framework = (
            query_analysis.framework.lower() if query_analysis.framework else None
        )
        if not framework:
            return None

        # Filter rules by framework
        framework_rules = [
            r
            for r in search_results
            if r.metadata.get("framework", "").lower() == framework
        ][:5]  # Top 5 framework rules

        if not framework_rules:
            return None

        # Build content
        content_parts = [f"# {framework.upper()} Framework Guidelines\n"]
        rule_ids = []

        for result in framework_rules:
            rule = rules.get(result.rule_id)
            if rule:
                content_parts.append(f"\n## {rule.title}\n")
                content_parts.append(f"**Relevance Score:** {result.score:.2f}\n")
                content_parts.append(rule.content)
                rule_ids.append(rule.id)

        content = "\n".join(content_parts)
        token_count = self._estimate_tokens(content)

        return ContextSection(
            title=f"{framework.upper()} Framework",
            content=content,
            priority=100,  # Highest priority
            token_count=token_count,
            rules=rule_ids,
        )

    def _build_security_section(
        self,
        query_analysis: QueryAnalysis,
        search_results: List[SearchResult],
        rules: Dict[str, Rule],
    ) -> Optional[ContextSection]:
        """Build security requirements section."""
        # Filter security-related rules
        security_rules = [
            r
            for r in search_results
            if "security" in r.metadata.get("category", "").lower()
            or "security" in r.metadata.get("tags", [])
        ][:3]  # Top 3 security rules

        if not security_rules:
            return None

        content_parts = ["# Security Requirements\n"]
        rule_ids = []

        for result in security_rules:
            rule = rules.get(result.rule_id)
            if rule:
                content_parts.append(f"\n## {rule.title}\n")
                content_parts.append(rule.content)
                rule_ids.append(rule.id)

        content = "\n".join(content_parts)
        token_count = self._estimate_tokens(content)

        return ContextSection(
            title="Security",
            content=content,
            priority=90,  # High priority
            token_count=token_count,
            rules=rule_ids,
        )

    def _build_testing_section(
        self,
        query_analysis: QueryAnalysis,
        search_results: List[SearchResult],
        rules: Dict[str, Rule],
    ) -> Optional[ContextSection]:
        """Build testing requirements section."""
        # Filter testing-related rules
        testing_rules = [
            r
            for r in search_results
            if "testing" in r.metadata.get("category", "").lower()
            or "testing" in r.metadata.get("tags", [])
            or "test" in r.metadata.get("tags", [])
        ][:2]  # Top 2 testing rules

        if not testing_rules:
            return None

        content_parts = ["# Testing Requirements\n"]
        rule_ids = []

        for result in testing_rules:
            rule = rules.get(result.rule_id)
            if rule:
                content_parts.append(f"\n## {rule.title}\n")
                content_parts.append(rule.content)
                rule_ids.append(rule.id)

        content = "\n".join(content_parts)
        token_count = self._estimate_tokens(content)

        return ContextSection(
            title="Testing",
            content=content,
            priority=80,  # High priority
            token_count=token_count,
            rules=rule_ids,
        )

    def _build_patterns_section(
        self,
        query_analysis: QueryAnalysis,
        search_results: List[SearchResult],
        rules: Dict[str, Rule],
    ) -> Optional[ContextSection]:
        """Build best practices and patterns section."""
        # Get remaining high-scoring rules
        pattern_rules = [
            r
            for r in search_results
            if r.metadata.get("category", "").lower() not in ["security", "testing"]
        ][:5]  # Top 5 pattern rules

        if not pattern_rules:
            return None

        content_parts = ["# Best Practices & Patterns\n"]
        rule_ids = []

        for result in pattern_rules:
            rule = rules.get(result.rule_id)
            if rule:
                content_parts.append(f"\n## {rule.title}\n")
                content_parts.append(rule.content)
                rule_ids.append(rule.id)

        content = "\n".join(content_parts)
        token_count = self._estimate_tokens(content)

        return ContextSection(
            title="Best Practices",
            content=content,
            priority=70,
            token_count=token_count,
            rules=rule_ids,
        )

    def _optimize_sections(
        self, sections: List[ContextSection], total_tokens: int
    ) -> List[ContextSection]:
        """Optimize sections to fit within token budget."""
        if total_tokens <= self.target_tokens:
            return sections

        logger.info(
            f"Optimizing context: {total_tokens} -> {self.target_tokens} tokens"
        )

        # Sort by priority (descending)
        sections.sort(key=lambda s: s.priority, reverse=True)

        # Include sections until we hit target
        optimized = []
        current_tokens = 0

        for section in sections:
            if current_tokens + section.token_count <= self.max_tokens:
                optimized.append(section)
                current_tokens += section.token_count
            else:
                logger.warning(f"Skipping section '{section.title}' due to token limit")

        return optimized

    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        Rough approximation: 1 token ≈ 4 characters
        """
        return len(text) // 4
