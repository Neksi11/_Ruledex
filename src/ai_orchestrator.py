"""AI orchestrator for intelligent context selection."""

import os
import json
import time
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from pathlib import Path

# Configure logging first
logger = logging.getLogger(__name__)

# Load environment variables from .env file
try:
    from dotenv import load_dotenv

    # Load .env from project root
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)
    logger.info(f"Loaded environment variables from {env_path}")
except ImportError:
    logger.warning("python-dotenv not available. Install it to load .env files.")

# Try to import AI clients
try:
    from anthropic import Anthropic

    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logger.warning("anthropic not available. Install it for Claude support.")

try:
    import httpx  # noqa: F401

    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False
    logger.warning("httpx not available. Install it for OpenRouter support.")

# Try to import sentence-transformers (optional dependency)
try:
    from sentence_transformers import SentenceTransformer

    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning(
        "sentence-transformers not available. Install it for embedding generation support."
    )


@dataclass
class QueryAnalysis:
    """Represents the result of AI query analysis."""

    original_query: str
    intent: str  # create, modify, fix, explain
    framework: Optional[str]
    language: Optional[str]
    focus_areas: List[str]
    complexity: str  # low, medium, high
    implicit_requirements: List[str]
    tags: List[str]
    confidence: float


class EmbeddingService:
    """
    Embedding generation service using sentence-transformers/all-mpnet-base-v2.
    Implements the embedding strategy described in the MCP architecture.
    """

    def __init__(self, model_name: str = "sentence-transformers/all-mpnet-base-v2"):
        """
        Initialize embedding service.

        Args:
            model_name: Name of the sentence-transformers model to use
        """
        self.model_name = model_name
        self.model = None
        self.available = False
        self.dimensions = 768  # all-mpnet-base-v2 produces 768-dimensional embeddings

        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            logger.warning(
                "Sentence transformers not available - embedding generation disabled"
            )
            return

        try:
            logger.info(f"Loading embedding model: {model_name}")
            start_time = time.time()

            self.model = SentenceTransformer(model_name)
            self.available = True

            load_time = (time.time() - start_time) * 1000
            logger.info(f"✓ Embedding model loaded in {load_time:.2f}ms")

        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            self.available = False

    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding for a single text.

        Args:
            text: Input text to embed

        Returns:
            768-dimensional embedding vector or None if unavailable
        """
        if not self.available or not text.strip():
            return None

        try:
            start_time = time.time()

            # Normalize text for consistent embeddings
            normalized_text = self._normalize_text(text)

            # Generate embedding
            embedding = self.model.encode(normalized_text, convert_to_tensor=False)

            # Convert to list for JSON serialization
            embedding_list = embedding.tolist()

            generation_time = (time.time() - start_time) * 1000
            logger.debug(
                f"Generated embedding in {generation_time:.2f}ms (dimensions: {len(embedding_list)})"
            )

            return embedding_list

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return None

    def generate_query_embedding(
        self,
        query: str,
        framework: Optional[str] = None,
        focus_areas: Optional[List[str]] = None,
    ) -> Optional[List[float]]:
        """
        Generate embedding for a query with optional context enhancement.

        Args:
            query: User query
            framework: Framework context (e.g., "FastAPI")
            focus_areas: Focus areas (e.g., ["security", "oauth2"])

        Returns:
            768-dimensional embedding vector
        """
        if not self.available:
            return None

        # Enhance query with context for better embeddings
        enhanced_query = self._enhance_query_for_embedding(
            query, framework, focus_areas
        )

        return self.generate_embedding(enhanced_query)

    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for consistent embeddings.

        Args:
            text: Input text

        Returns:
            Normalized text
        """
        # Basic normalization
        normalized = text.strip().lower()

        # Remove extra whitespace
        normalized = " ".join(normalized.split())

        return normalized

    def _enhance_query_for_embedding(
        self,
        query: str,
        framework: Optional[str] = None,
        focus_areas: Optional[List[str]] = None,
    ) -> str:
        """
        Enhance query with context for better semantic matching.

        Args:
            query: Original query
            framework: Framework context
            focus_areas: Focus areas

        Returns:
            Enhanced query text
        """
        enhanced_parts = [query]

        if framework:
            enhanced_parts.append(f"{framework} framework")

        if focus_areas:
            enhanced_parts.extend(focus_areas)

        return " ".join(enhanced_parts)

    def get_model_info(self) -> dict:
        """
        Get information about the embedding model.

        Returns:
            Model information dictionary
        """
        return {
            "available": self.available,
            "model_name": self.model_name,
            "dimensions": self.dimensions,
            "sentence_transformers_available": SENTENCE_TRANSFORMERS_AVAILABLE,
        }


class AIOrchestrator:
    """
    AI-powered orchestrator that selects and combines documentation
    based on agent requests using Anthropic Claude or OpenRouter.
    """

    def __init__(
        self,
        model: str,
        max_tokens: int = 4000,
        temperature: float = 0.7,
        enable_embeddings: bool = True,
        provider: str = "anthropic",
        base_url: Optional[str] = None,
    ):
        """
        Initialize AI orchestrator.

        Args:
            model: Model name to use
            max_tokens: Maximum tokens for AI response
            temperature: Temperature for AI responses (0-1)
            enable_embeddings: Whether to enable embedding generation
            provider: AI provider ("anthropic" or "openrouter")
            base_url: Base URL for API (for OpenRouter)
        """
        self.provider = provider.lower()
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.base_url = base_url

        # Initialize client based on provider
        if self.provider == "anthropic":
            if not ANTHROPIC_AVAILABLE:
                raise ValueError(
                    "anthropic package not installed. Install with: pip install anthropic"
                )
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY environment variable not set")
            self.client = Anthropic(api_key=api_key)
            self.client_type = "anthropic"
            logger.info(f"✓ Using Anthropic Claude: {model}")

        elif self.provider == "openrouter":
            if not HTTPX_AVAILABLE:
                raise ValueError(
                    "httpx package not installed. Install with: pip install httpx"
                )
            api_key = os.getenv("OPENROUTER_API_KEY")
            if not api_key:
                raise ValueError("OPENROUTER_API_KEY environment variable not set")
            self.api_key = api_key
            self.client = None  # We'll use httpx directly
            self.client_type = "openrouter"
            # Set default base_url if not provided
            if not self.base_url:
                self.base_url = "https://openrouter.ai/api/v1"
            logger.info(f"✓ Using OpenRouter: {model}")

        else:
            raise ValueError(
                f"Unknown provider: {provider}. Use 'anthropic' or 'openrouter'"
            )

        # Initialize embedding service
        self.embedding_service = EmbeddingService() if enable_embeddings else None

        # Expose embedding model for backward compatibility
        self.embedding_model = (
            self.embedding_service.model
            if (self.embedding_service and self.embedding_service.available)
            else None
        )

        if self.embedding_service and self.embedding_service.available:
            logger.info("✓ AI Orchestrator initialized with embedding support")
        else:
            logger.info("✓ AI Orchestrator initialized without embedding support")

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for text.

        Args:
            text: Text to generate embedding for

        Returns:
            List of floats representing the embedding
        """
        if not self.embedding_service or not self.embedding_service.available:
            raise ValueError("Embedding service not available")
        return self.embedding_service.generate_embedding(text)

    def analyze_query(self, query: str, context: Optional[str] = None) -> QueryAnalysis:
        """
        Enhanced AI query analysis as described in the architecture.
        Extracts intent, framework, language, focus areas, complexity, and implicit requirements.

        Args:
            query: User query text
            context: Optional additional context

        Returns:
            QueryAnalysis object with detailed analysis
        """
        system_prompt = """You are an expert software engineering analyst. Your task is to analyze coding requests and extract structured information.

Analyze the user's query and return a JSON object with the following structure:
{
  "intent": "create|modify|fix|explain",
  "framework": "framework_name_or_null",
  "language": "programming_language_or_null",
  "focus_areas": ["area1", "area2"],
  "complexity": "low|medium|high",
  "implicit_requirements": ["requirement1", "requirement2"],
  "tags": ["tag1", "tag2"],
  "confidence": 0.95
}

Guidelines:
- intent: What the user wants to do (create new code, modify existing, fix bugs, or explain concepts)
- framework: Specific framework mentioned (fastapi, react, django, etc.) or null
- language: Programming language (python, javascript, etc.) or null
- focus_areas: Key areas like security, testing, performance, database, api, etc.
- complexity: Estimate based on scope and requirements
- implicit_requirements: Things not explicitly mentioned but likely needed (database, auth, testing, etc.)
- tags: All relevant tags for categorization
- confidence: How confident you are in this analysis (0.0-1.0)

Return ONLY the JSON object, no other text."""

        context_section = f"\n\nAdditional Context: {context}" if context else ""
        user_prompt = f"Analyze this coding request:\n\n{query}{context_section}"

        try:
            # Call appropriate API based on provider
            if self.client_type == "anthropic":
                content = self._call_anthropic(
                    system_prompt, user_prompt, temperature=0.3, max_tokens=1000
                )
            else:  # openrouter
                content = self._call_openrouter(
                    system_prompt, user_prompt, temperature=0.3, max_tokens=1000
                )

            # Parse JSON response
            try:
                analysis_data = json.loads(content)

                return QueryAnalysis(
                    original_query=query,
                    intent=analysis_data.get("intent", "create"),
                    framework=analysis_data.get("framework"),
                    language=analysis_data.get("language"),
                    focus_areas=analysis_data.get("focus_areas", []),
                    complexity=analysis_data.get("complexity", "medium"),
                    implicit_requirements=analysis_data.get(
                        "implicit_requirements", []
                    ),
                    tags=analysis_data.get("tags", []),
                    confidence=analysis_data.get("confidence", 0.5),
                )

            except json.JSONDecodeError:
                # Fallback to basic analysis if JSON parsing fails
                return self._fallback_analysis(query)

        except Exception:
            # Fallback to basic analysis if AI call fails
            return self._fallback_analysis(query)

    def _fallback_analysis(self, query: str) -> QueryAnalysis:
        """
        Fallback analysis using keyword matching when AI analysis fails.
        """
        query_lower = query.lower()

        # Simple intent detection
        intent = "create"
        if any(word in query_lower for word in ["fix", "debug", "error", "bug"]):
            intent = "fix"
        elif any(
            word in query_lower for word in ["modify", "update", "change", "edit"]
        ):
            intent = "modify"
        elif any(word in query_lower for word in ["explain", "how", "what", "why"]):
            intent = "explain"

        # Framework detection
        framework = None
        frameworks = {
            "fastapi": ["fastapi", "fast api"],
            "django": ["django"],
            "flask": ["flask"],
            "react": ["react", "reactjs"],
            "vue": ["vue", "vuejs"],
            "angular": ["angular"],
            "express": ["express", "expressjs"],
            "nextjs": ["next.js", "nextjs"],
        }

        for fw, patterns in frameworks.items():
            if any(pattern in query_lower for pattern in patterns):
                framework = fw
                break

        # Language detection
        language = None
        if any(word in query_lower for word in ["python", "py"]):
            language = "python"
        elif any(word in query_lower for word in ["javascript", "js", "node"]):
            language = "javascript"
        elif any(word in query_lower for word in ["typescript", "ts"]):
            language = "typescript"

        # Focus areas
        focus_areas = []
        focus_patterns = {
            "security": ["security", "secure", "auth", "oauth", "jwt"],
            "testing": ["test", "testing", "pytest", "jest"],
            "database": ["database", "db", "sql", "postgresql"],
            "api": ["api", "rest", "endpoint"],
            "performance": ["performance", "optimize", "fast"],
        }

        for area, patterns in focus_patterns.items():
            if any(pattern in query_lower for pattern in patterns):
                focus_areas.append(area)

        return QueryAnalysis(
            original_query=query,
            intent=intent,
            framework=framework,
            language=language,
            focus_areas=focus_areas or ["general"],
            complexity="medium",
            implicit_requirements=[],
            tags=[framework, language] + focus_areas
            if framework or language
            else focus_areas,
            confidence=0.6,
        )

    def generate_query_embedding(
        self, query_analysis: QueryAnalysis
    ) -> Optional[List[float]]:
        """
        Generate embedding for a query using the analysis results.

        Args:
            query_analysis: Query analysis results

        Returns:
            768-dimensional embedding vector or None if unavailable
        """
        if not self.embedding_service or not self.embedding_service.available:
            logger.warning("Embedding service not available")
            return None

        try:
            embedding = self.embedding_service.generate_query_embedding(
                query=query_analysis.original_query,
                framework=query_analysis.framework,
                focus_areas=query_analysis.focus_areas,
            )

            if embedding:
                logger.info(
                    f"✓ Generated {len(embedding)}-dimensional embedding for query"
                )

            return embedding

        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return None

    def get_embedding_info(self) -> Dict[str, Any]:
        """
        Get information about the embedding service.

        Returns:
            Embedding service information
        """
        if self.embedding_service:
            return self.embedding_service.get_model_info()
        else:
            return {
                "available": False,
                "model_name": None,
                "dimensions": 0,
                "sentence_transformers_available": SENTENCE_TRANSFORMERS_AVAILABLE,
            }

    def get_custom_guidance(
        self,
        query: str,
        rules: str,
        skills: str,
        steering: str,
        context: Optional[str] = None,
    ) -> str:
        """
        Generate custom guidance based on a specific query and available documentation.

        Args:
            query: The agent's question or context description
            rules: Professional coding rules documentation
            skills: Development skills documentation
            steering: AI steering instructions
            context: Optional additional context about the agent's situation

        Returns:
            AI-generated custom guidance tailored to the query
        """
        system_prompt = """You are an expert software engineering advisor. Your role is to provide 
professional development guidance to AI agents assisting with coding tasks.

You have access to three comprehensive documentation sources:
1. Professional coding rules and standards
2. Development skills and best practices
3. AI agent steering instructions

Based on the agent's query, select the most relevant information from these sources and create
a focused, actionable response. Combine insights from multiple sources when appropriate.

Provide clear, professional guidance that helps the agent write production-quality code.
Be specific and practical. Include code examples when helpful."""

        context_section = f"\n\nAdditional Context: {context}" if context else ""

        user_prompt = f"""Agent Query: {query}{context_section}

Available Documentation:

=== PROFESSIONAL CODING RULES ===
{rules}

=== DEVELOPMENT SKILLS & PRACTICES ===
{skills}

=== AI STEERING INSTRUCTIONS ===
{steering}

Based on the agent's query and the documentation above, provide targeted guidance that will help
the agent accomplish their task professionally and effectively. Focus on the most relevant parts
of the documentation for this specific situation."""

        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

            content_block = message.content[0]
            if hasattr(content_block, "text"):
                return content_block.text
            else:
                return str(content_block)

        except Exception as e:
            return f"Error generating custom guidance: {str(e)}"

    def analyze_request(self, request_description: str) -> dict[str, bool]:
        """
        Analyze a request to determine which documentation types would be most helpful.

        Args:
            request_description: Description of what the agent needs help with

        Returns:
            Dictionary indicating which docs are relevant (rules, skills, steering)
        """
        system_prompt = """You are analyzing an AI agent's development request to determine which 
types of documentation would be most helpful. You must respond with ONLY a JSON object containing 
three boolean fields: rules, skills, and steering.

- rules: true if the request involves coding standards, security, testing, or code quality
- skills: true if the request involves problem-solving, debugging, architecture, or methodology
- steering: true if the request involves decision-making, planning, or context awareness

Respond ONLY with valid JSON, nothing else."""

        user_prompt = f"""Analyze this request and determine which documentation types are needed:

Request: {request_description}

Respond with JSON only: {{"rules": true/false, "skills": true/false, "steering": true/false}}"""

        try:
            # Call appropriate API based on provider
            if self.client_type == "anthropic":
                response_text = self._call_anthropic(
                    system_prompt, user_prompt, temperature=0, max_tokens=100
                )
            else:  # openrouter
                response_text = self._call_openrouter(
                    system_prompt, user_prompt, temperature=0, max_tokens=100
                )

            result = json.loads(response_text)

            return {
                "rules": result.get("rules", True),
                "skills": result.get("skills", True),
                "steering": result.get("steering", True),
            }

        except Exception:
            return {"rules": True, "skills": True, "steering": True}

    def _call_anthropic(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """
        Call Anthropic API.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt
            temperature: Temperature for response
            max_tokens: Maximum tokens

        Returns:
            Response text
        """
        message = self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return message.content[0].text.strip()

    def _call_openrouter(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """
        Call OpenRouter API.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt
            temperature: Temperature for response
            max_tokens: Maximum tokens

        Returns:
            Response text
        """
        import httpx

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/mcp-framework",
            "X-Title": "MCP Framework",
        }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        with httpx.Client(timeout=30.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
