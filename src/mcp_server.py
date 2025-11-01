"""MCP Server implementation for AI development guidelines."""

import asyncio
import time
import uuid
import hashlib
import yaml
from datetime import datetime
from typing import Any, Dict, Optional
from dataclasses import dataclass
from pathlib import Path
import logging
from mcp.server import Server
from mcp.types import Resource, Tool, TextContent
import mcp.server.stdio

from src.utils.config import Config
from src.utils.document_loader import DocumentLoader
from src.ai_orchestrator import AIOrchestrator
from src.token_optimizer import TokenOptimizer
from src.feedback_collector import FeedbackCollector
from src.cache_manager import CacheManager
from src.sentry_config import init_sentry

# Initialize Sentry for error tracking and monitoring
init_sentry()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Sentry for error tracking
init_sentry()


@dataclass
class ProcessedRequest:
    """Represents a processed and validated request."""

    request_id: str
    timestamp: str
    original_query: str
    query_hash: str
    user_context: Optional[Dict[str, Any]] = None
    processing_start_time: float = 0.0

    def __post_init__(self):
        self.processing_start_time = time.time()


class RequestProcessor:
    """
    Handles request validation, ID generation, and logging as described
    in the MCP server processing architecture.
    """

    def __init__(self, max_query_length: int = 10000):
        """
        Initialize request processor.

        Args:
            max_query_length: Maximum allowed query length in characters
        """
        self.max_query_length = max_query_length

    def generate_request_id(self) -> str:
        """
        Generate unique request ID with timestamp.

        Returns:
            Request ID in format: req_YYYYMMDD_HHMMSS_RANDOM
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_suffix = str(uuid.uuid4().hex[:6])
        return f"req_{timestamp}_{random_suffix}"

    def generate_query_hash(self, query: str) -> str:
        """
        Generate hash for query caching.

        Args:
            query: The user query

        Returns:
            SHA256 hash of the normalized query
        """
        # Normalize query for consistent hashing
        normalized = query.lower().strip()
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]

    def validate_request(
        self, query: str, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Validate incoming request according to architecture specs.

        Args:
            query: User query text
            context: Optional IDE context

        Returns:
            Validation result with success status and details
        """
        validation_result = {"valid": True, "errors": [], "warnings": []}

        # Check query length
        if not query or not query.strip():
            validation_result["valid"] = False
            validation_result["errors"].append("Query cannot be empty")

        if len(query) > self.max_query_length:
            validation_result["valid"] = False
            validation_result["errors"].append(
                f"Query length ({len(query)}) exceeds maximum ({self.max_query_length})"
            )

        # Check for potentially problematic content
        if len(query.strip()) < 3:
            validation_result["warnings"].append(
                "Very short query may not provide good results"
            )

        # Validate context if provided
        if context:
            if not isinstance(context, dict):
                validation_result["warnings"].append("Context should be a dictionary")

        return validation_result

    def process_request(
        self, query: str, context: Optional[Dict[str, Any]] = None
    ) -> ProcessedRequest:
        """
        Process and validate incoming request.

        Args:
            query: User query text
            context: Optional IDE context

        Returns:
            ProcessedRequest object with validation and metadata

        Raises:
            ValueError: If request validation fails
        """
        # Validate request
        validation = self.validate_request(query, context)

        if not validation["valid"]:
            error_msg = "; ".join(validation["errors"])
            raise ValueError(f"Request validation failed: {error_msg}")

        # Generate request metadata
        request_id = self.generate_request_id()
        timestamp = datetime.now().isoformat() + "Z"
        query_hash = self.generate_query_hash(query)

        # Log request
        logger.info(
            f"Processing request {request_id}: query_length={len(query)}, hash={query_hash}"
        )

        # Log warnings if any
        for warning in validation["warnings"]:
            logger.warning(f"Request {request_id}: {warning}")

        # Create processed request
        processed_request = ProcessedRequest(
            request_id=request_id,
            timestamp=timestamp,
            original_query=query.strip(),
            query_hash=query_hash,
            user_context=context,
        )

        return processed_request


class DevelopmentGuidelinesServer:
    """MCP Server that provides AI development guidelines."""

    def __init__(self, enable_feedback: bool = True, enable_cache: bool = True):
        """
        Initialize the MCP server.

        Args:
            enable_feedback: Whether to enable feedback collection
            enable_cache: Whether to enable compressed cache
        """
        self.config = Config()
        self.doc_loader = DocumentLoader()
        self.token_optimizer = TokenOptimizer(max_tokens=4000)
        self.feedback_collector = FeedbackCollector() if enable_feedback else None
        self.cache_manager = CacheManager() if enable_cache else None
        self.ai_orchestrator: AIOrchestrator | None = None
        self.request_processor = RequestProcessor()

        try:
            self.ai_orchestrator = AIOrchestrator(
                model=self.config.ai_model,
                max_tokens=self.config.ai_max_tokens,
                temperature=self.config.ai_temperature,
                provider=self.config.ai_provider,
                base_url=self.config.ai_base_url,
            )
        except ValueError as e:
            print(f"Warning: AI Orchestrator not initialized: {e}")
            print("The 'get_custom_guidance' tool will not be available.")

        if self.cache_manager:
            cache_info = self.cache_manager.get_cache_info()
            if cache_info.get("available"):
                print(
                    f"✓ Compressed cache loaded (version {cache_info.get('version')})"
                )

        self.server = Server(self.config.server_name)
        self._setup_handlers()

    def _setup_handlers(self) -> None:
        """Set up MCP server handlers."""

        @self.server.list_resources()
        async def list_resources() -> list[Resource]:
            """List available documentation resources."""
            return [
                Resource(
                    uri="guidelines://rules",
                    name="Professional Coding Rules",
                    mimeType="text/markdown",
                    description="Comprehensive professional coding rules and standards",
                ),
                Resource(
                    uri="guidelines://skills",
                    name="Development Skills & Practices",
                    mimeType="text/markdown",
                    description="Essential development skills and best practices",
                ),
                Resource(
                    uri="guidelines://steering",
                    name="AI Steering Instructions",
                    mimeType="text/markdown",
                    description="Instructions for AI agents to code effectively",
                ),
            ]

        @self.server.read_resource()
        async def read_resource(uri) -> str:
            """
            Read a documentation resource.

            Args:
                uri: Resource URI (e.g., 'guidelines://rules')

            Returns:
                Resource content as markdown
            """
            uri_str = str(uri)
            if uri_str == "guidelines://rules":
                return self.doc_loader.get_rules(self.config.rules_path)
            elif uri_str == "guidelines://skills":
                return self.doc_loader.get_skills(self.config.skills_path)
            elif uri_str == "guidelines://steering":
                return self.doc_loader.get_steering(self.config.steering_path)
            else:
                raise ValueError(f"Unknown resource URI: {uri_str}")

        @self.server.list_tools()
        async def list_tools() -> list[Tool]:
            """List available tools."""
            tools = [
                Tool(
                    name="get_coding_rules",
                    description="Get professional coding rules and standards for writing production-quality code. "
                    "Includes security, testing, code organization, documentation, and best practices.",
                    inputSchema={"type": "object", "properties": {}, "required": []},
                ),
                Tool(
                    name="get_development_skills",
                    description="Get development skills, best practices, and professional techniques. "
                    "Covers problem-solving, debugging, refactoring, testing, API design, and more.",
                    inputSchema={"type": "object", "properties": {}, "required": []},
                ),
                Tool(
                    name="get_steering_instructions",
                    description="Get AI agent steering instructions for context-aware development. "
                    "Includes thinking frameworks, code generation guidelines, and decision-making patterns.",
                    inputSchema={"type": "object", "properties": {}, "required": []},
                ),
            ]

            tools.append(
                Tool(
                    name="get_custom_guidance",
                    description="Get AI-curated guidance tailored to your specific development context or question. "
                    "The AI orchestrator analyzes your query and selects the most relevant guidelines. "
                    "Note: Requires ANTHROPIC_API_KEY to be set.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Your question or description of what you need help with",
                            },
                        },
                        "required": ["query"],
                    },
                )
            )

            return tools

        @self.server.call_tool()
        async def call_tool(name: str, arguments: Any) -> list[TextContent]:
            """
            Handle tool calls with feedback collection and caching.

            Args:
                name: Tool name
                arguments: Tool arguments

            Returns:
                List of text content responses
            """
            start_time = time.time()
            content = ""
            success = True
            error_msg = None
            metadata = {}

            try:
                if name == "get_coding_rules":
                    if self.cache_manager:
                        cached = self.cache_manager.get_document("rules")
                        content = (
                            cached
                            if cached
                            else self.doc_loader.get_rules(self.config.rules_path)
                        )
                    else:
                        content = self.doc_loader.get_rules(self.config.rules_path)

                elif name == "get_development_skills":
                    if self.cache_manager:
                        cached = self.cache_manager.get_document("skills")
                        content = (
                            cached
                            if cached
                            else self.doc_loader.get_skills(self.config.skills_path)
                        )
                    else:
                        content = self.doc_loader.get_skills(self.config.skills_path)

                elif name == "get_steering_instructions":
                    if self.cache_manager:
                        cached = self.cache_manager.get_document("steering")
                        content = (
                            cached
                            if cached
                            else self.doc_loader.get_steering(self.config.steering_path)
                        )
                    else:
                        content = self.doc_loader.get_steering(
                            self.config.steering_path
                        )

                elif name == "get_custom_guidance":
                    query = arguments.get("query", "")

                    if not query:
                        content = "Error: 'query' parameter is required"
                        success = False
                    elif self.ai_orchestrator is None:
                        content = (
                            "AI Orchestrator is not available. Please set the ANTHROPIC_API_KEY environment variable to enable AI-powered custom guidance. "
                            "In the meantime, you can use the other tools (get_coding_rules, get_development_skills, get_steering_instructions) "
                            "to access the documentation directly."
                        )
                        success = False
                    else:
                        # STEP 1: Process and validate request
                        try:
                            processed_request = self.request_processor.process_request(
                                query=query,
                                context=None,
                            )

                            logger.info(
                                f"✓ Request {processed_request.request_id} validated and processed"
                            )

                            # STEP 3: Enhanced AI query analysis
                            query_analysis = None
                            if self.ai_orchestrator:
                                try:
                                    query_analysis = self.ai_orchestrator.analyze_query(
                                        query=processed_request.original_query,
                                        context=None,
                                    )
                                    logger.info(
                                        f"✓ Query analysis completed for {processed_request.request_id}: "
                                        f"framework={query_analysis.framework}, "
                                        f"intent={query_analysis.intent}, "
                                        f"confidence={query_analysis.confidence:.2f}"
                                    )
                                except Exception as e:
                                    logger.warning(
                                        f"AI query analysis failed, using fallback: {e}"
                                    )
                                    # Fallback to simple detection
                                    framework = self._detect_framework(
                                        processed_request.original_query
                                    )
                                    focus_areas = self._extract_focus_areas(
                                        processed_request.original_query
                                    )

                            # Use analysis results or fallback
                            if query_analysis:
                                framework = query_analysis.framework or "general"
                                focus_areas = query_analysis.focus_areas
                                tags = query_analysis.tags
                            else:
                                framework = self._detect_framework(
                                    processed_request.original_query
                                )
                                focus_areas = self._extract_focus_areas(
                                    processed_request.original_query
                                )
                                tags = []

                            # STEP 2: Check Redis cache (moved after analysis for better cache keys)
                            cached_response = None
                            if self.cache_manager and hasattr(
                                self.cache_manager, "redis_cache"
                            ):
                                cached_response = self.cache_manager.get_query_cache(
                                    framework=framework,
                                    focus_areas=focus_areas,
                                    tags=tags,
                                )

                                if cached_response:
                                    logger.info(
                                        f"✓ Cache HIT for request {processed_request.request_id}"
                                    )
                                    content = cached_response.get("enhanced_prompt", "")
                                    processing_time = self.request_processor.calculate_processing_time(
                                        processed_request
                                    )
                                    logger.info(
                                        f"✓ Request {processed_request.request_id} completed from cache in {processing_time:.2f}ms"
                                    )
                                    return [TextContent(type="text", text=content)]
                                else:
                                    logger.info(
                                        f"✗ Cache MISS for request {processed_request.request_id}"
                                    )
                            # STEP 4: Generate embeddings
                            query_embedding = None
                            if query_analysis and self.ai_orchestrator:
                                try:
                                    query_embedding = (
                                        self.ai_orchestrator.generate_query_embedding(
                                            query_analysis
                                        )
                                    )
                                    if query_embedding:
                                        logger.info(
                                            f"✓ Generated {len(query_embedding)}-dimensional embedding for request {processed_request.request_id}"
                                        )
                                    else:
                                        logger.warning(
                                            f"Embedding generation failed for request {processed_request.request_id}"
                                        )
                                except Exception as e:
                                    logger.error(f"Embedding generation error: {e}")

                            # TODO: STEP 5: Vector search (not implemented yet)
                            # TODO: STEP 6: Load rules from Git (not implemented yet)
                            # TODO: STEP 7: Apply framework gates (not implemented yet)
                            # TODO: STEP 8: Build context (not implemented yet)
                            # TODO: STEP 9: Professional prompt builder (not implemented yet)
                            # TODO: STEP 10: Verification layer (not implemented yet)
                            # TODO: STEP 11: Response formatting (not implemented yet)
                            # TODO: STEP 12: Cache storage (not implemented yet)
                            # TODO: STEP 13: Database logging (not implemented yet)

                            # STEP 5: Load specific rules from the rules directory
                            rules_dir = Path("rules")

                            # Find all rule files
                            all_rule_files = list(rules_dir.rglob("*.md"))

                            # Load and filter rules
                            rules_content = []
                            rules_count = 0

                            for rule_file in all_rule_files:
                                try:
                                    with open(rule_file, "r", encoding="utf-8") as f:
                                        content = f.read()

                                    # Extract metadata from frontmatter
                                    if content.startswith("---"):
                                        parts = content.split("---", 2)
                                        if len(parts) >= 3:
                                            try:
                                                metadata = yaml.safe_load(parts[1])
                                                rule_content = parts[2].strip()

                                                # Get rule metadata for filtering
                                                rule_framework = metadata.get("framework", "").lower()
                                                rule_category = metadata.get("category", "").lower()
                                                rule_tags = [
                                                    t.lower() for t in metadata.get("tags", [])
                                                ]

                                                # Check if rule matches framework or is general
                                                framework_match = (
                                                    framework.lower() in rule_framework
                                                    or rule_framework == "general"
                                                )

                                                # Check if rule matches focus areas
                                                focus_match = False
                                                if focus_areas:
                                                    focus_match = any(
                                                        area.lower() in rule_category
                                                        or area.lower() in " ".join(rule_tags)
                                                        for area in focus_areas
                                                    )

                                                # Include rule if it matches framework OR focus areas
                                                if framework_match or focus_match:
                                                    rules_content.append({
                                                        "id": metadata.get("id", rule_file.stem),
                                                        "title": metadata.get("title", rule_file.stem),
                                                        "framework": metadata.get("framework", "general"),
                                                        "category": metadata.get("category", "general"),
                                                        "content": rule_content,
                                                    })
                                                    rules_count += 1

                                            except yaml.YAMLError:
                                                # If YAML parsing fails, use the whole content
                                                rules_content.append({
                                                    "id": rule_file.stem,
                                                    "title": rule_file.stem.replace("-", " ").title(),
                                                    "framework": "general",
                                                    "category": rule_file.parent.name,
                                                    "content": content,
                                                })
                                                rules_count += 1
                                except Exception as e:
                                    logger.warning(f"Failed to load rule {rule_file}: {e}")

                            # Format rules for response (limit to top 10 for readability)
                            if rules_content:
                                max_rules_to_display = 10
                                rules_to_display = rules_content[:max_rules_to_display]

                                formatted_rules = "\n\n".join(
                                    [
                                        f"## {r['title']}\n\n**Framework:** {r['framework']} | **Category:** {r['category']}\n\n{r['content']}"
                                        for r in rules_to_display
                                    ]
                                )

                                content = f"""# Coding Rules and Guidelines

Found {len(rules_content)} relevant rules for your query: "{processed_request.original_query}"

{formatted_rules}

---

**Total Rules Available:** {len(all_rule_files)}
**Matching Rules Found:** {len(rules_content)}
**Rules Displayed:** {len(rules_to_display)}
**Framework:** {framework}
**Focus Areas:** {', '.join(focus_areas) if focus_areas else 'General'}
"""
                                logger.info(
                                    f"✓ Returned {len(rules_to_display)} of {rules_count} matching rules for query: {processed_request.original_query}"
                                )
                            else:
                                # Fallback to AI orchestrator if no specific rules found
                                all_docs = self.doc_loader.get_all_docs(
                                    self.config.rules_path,
                                    self.config.skills_path,
                                    self.config.steering_path,
                                )

                                content = self.ai_orchestrator.get_custom_guidance(
                                    query=processed_request.original_query,
                                    rules=all_docs["rules"],
                                    skills=all_docs["skills"],
                                    steering=all_docs["steering"],
                                )
                                rules_count = 0

                            # Set metadata for feedback
                            metadata = {
                                "framework": framework,
                                "language": query_analysis.language
                                if query_analysis
                                else None,
                                "intent": query_analysis.intent if query_analysis else None,
                                "rules_count": rules_count,
                                "cache_hit": False,
                            }

                            # STEP 12: Cache the response (if not from cache)
                            if (
                                self.cache_manager
                                and hasattr(self.cache_manager, "redis_cache")
                                and not cached_response
                            ):
                                response_data = {
                                    "enhanced_prompt": content,
                                    "request_id": processed_request.request_id,
                                    "timestamp": processed_request.timestamp,
                                    "framework": framework,
                                    "focus_areas": focus_areas,
                                    "query_analysis": query_analysis.__dict__
                                    if query_analysis
                                    else None,
                                }

                                cache_success = self.cache_manager.set_query_cache(
                                    framework=framework,
                                    focus_areas=focus_areas,
                                    response_data=response_data,
                                    tags=tags,
                                    ttl=3600,  # 1 hour TTL
                                )

                                if cache_success:
                                    logger.info(
                                        f"✓ Response cached for request {processed_request.request_id}"
                                    )

                            # Calculate processing time
                            processing_time = (
                                self.request_processor.calculate_processing_time(
                                    processed_request
                                )
                            )
                            logger.info(
                                f"✓ Request {processed_request.request_id} completed in {processing_time:.2f}ms"
                            )

                        except ValueError as e:
                            content = f"Request validation error: {str(e)}"
                            success = False
                            logger.error(f"Request validation failed: {e}")

                else:
                    raise ValueError(f"Unknown tool: {name}")

            except Exception as e:
                content = f"Error processing request: {str(e)}"
                success = False
                error_msg = str(e)

            finally:
                response_time_ms = (time.time() - start_time) * 1000

                if self.feedback_collector and success:
                    tokens_used = self.token_optimizer.estimate_tokens(content)
                    self.feedback_collector.record_call(
                        tool_name=name,
                        arguments=arguments,
                        response_size=len(content),
                        tokens_used=tokens_used,
                        response_time_ms=response_time_ms,
                        success=success,
                        error=error_msg,
                        metadata=metadata,
                    )

            return [TextContent(type="text", text=content)]

    def _detect_framework(self, query: str) -> str:
        """
        Simple framework detection from query text.
        TODO: Replace with enhanced AI analysis in Step 3.
        """
        query_lower = query.lower()

        # Framework detection patterns
        frameworks = {
            "fastapi": ["fastapi", "fast api"],
            "django": ["django"],
            "flask": ["flask"],
            "react": ["react", "reactjs"],
            "vue": ["vue", "vuejs"],
            "angular": ["angular"],
            "express": ["express", "expressjs"],
            "nextjs": ["next.js", "nextjs"],
            "nodejs": ["node.js", "nodejs"],
            "python": ["python"],
            "javascript": ["javascript", "js"],
            "typescript": ["typescript", "ts"],
        }

        for framework, patterns in frameworks.items():
            if any(pattern in query_lower for pattern in patterns):
                return framework

        return "general"

    def _extract_focus_areas(self, query: str) -> list:
        """
        Simple focus area extraction from query text.
        TODO: Replace with enhanced AI analysis in Step 3.
        """
        query_lower = query.lower()
        focus_areas = []

        # Focus area detection patterns
        patterns = {
            "security": [
                "security",
                "secure",
                "auth",
                "oauth",
                "jwt",
                "login",
                "authentication",
            ],
            "testing": ["test", "testing", "pytest", "jest", "unit test"],
            "database": ["database", "db", "sql", "postgresql", "mysql", "mongodb"],
            "api": ["api", "rest", "endpoint", "route"],
            "performance": ["performance", "optimize", "fast", "speed"],
            "deployment": ["deploy", "deployment", "docker", "kubernetes"],
            "frontend": ["frontend", "ui", "interface", "component"],
            "backend": ["backend", "server", "service"],
        }

        for area, keywords in patterns.items():
            if any(keyword in query_lower for keyword in keywords):
                focus_areas.append(area)

        return focus_areas if focus_areas else ["general"]

    async def run(self) -> None:
        """Run the MCP server."""
        async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream, write_stream, self.server.create_initialization_options()
            )


async def main():
    """Main entry point."""
    server = DevelopmentGuidelinesServer()
    await server.run()


if __name__ == "__main__":
    asyncio.run(main())
