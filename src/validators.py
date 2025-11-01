"""
Input validation and sanitization utilities for MCP Framework.
Protects against SQL injection, XSS, command injection, and prompt injection.
"""

import re
import html
from typing import Any, Dict
import logging

logger = logging.getLogger(__name__)

# Maximum lengths for various inputs
MAX_QUERY_LENGTH = 10000
MAX_USERNAME_LENGTH = 50
MAX_EMAIL_LENGTH = 100
MAX_PASSWORD_LENGTH = 128

# Dangerous patterns to detect
DANGEROUS_SQL_PATTERNS = [
    # SQL injection patterns - more specific to avoid false positives
    r"'\s*(union|select|insert|update|delete|drop|alter|exec|execute)\s",  # ' UNION, ' SELECT, etc.
    r";\s*(union|select|insert|update|delete|drop|create|alter|exec|execute)\s",  # ; DROP, ; SELECT, etc.
    r"(--|#|\/\*|\*\/)",  # SQL comments
    r"(\bor\b|\band\b)\s+['\"]?\d+['\"]?\s*=\s*['\"]?\d+['\"]?",  # OR 1=1, AND 1=1
    r"'\s*or\s*'",  # ' OR '
    r"'\s*=\s*'",  # ' = '
    r"admin'\s*--",  # admin'--
    r"'\s*union\s*select",  # ' UNION SELECT
    r";\s*drop\s+table",  # ; DROP TABLE
    r"\bunion\s+select\b",  # UNION SELECT (word boundary)
    r"\bdrop\s+table\b",  # DROP TABLE (word boundary)
]

DANGEROUS_SCRIPT_PATTERNS = [
    r"<script[^>]*>.*?</script>",
    r"<script[^>]*>",  # Script tag opening
    r"javascript:",
    r"on\w+\s*=",  # onclick, onerror, etc.
    r"<iframe[^>]*>",
    r"<object[^>]*>",
    r"<embed[^>]*>",
    r"<svg[\s>]",  # SVG tag (can have onload)
    r"<img[^>]*onerror",  # IMG with onerror
    r"<body[^>]*onload",  # Body with onload
]

DANGEROUS_COMMAND_PATTERNS = [
    r"[;&|`]",  # Shell command separators
    r"\$\([^)]*\)",  # Command substitution
    r"`[^`]*`",  # Backtick command execution
    r"\|\s*\w+",  # Pipe to any command
    r"&&\s*\w+",  # Chain any command
    r";\s*\w+",  # Semicolon with any command
    r">\s*/",  # Redirect to file path
]

PROMPT_INJECTION_PATTERNS = [
    r"ignore\s+(previous|all|above)\s+instructions",
    r"system\s*:",
    r"<\|im_start\|>",
    r"<\|im_end\|>",
    r"<\|endoftext\|>",
    r"</system>",
    r"<system>",
    r"you\s+are\s+now",
    r"disregard\s+(previous|all|above)",
]


def sanitize_html(text: str) -> str:
    """
    Remove HTML tags and escape special characters.

    Args:
        text: Input text that may contain HTML

    Returns:
        Sanitized text with HTML escaped
    """
    if not text:
        return text

    # Remove script tags and their content
    text = re.sub(
        r"<script[^>]*>.*?</script>", "", text, flags=re.IGNORECASE | re.DOTALL
    )

    # Remove other dangerous tags
    text = re.sub(
        r"<(iframe|object|embed|link|style)[^>]*>.*?</\1>",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )

    # Escape HTML entities
    text = html.escape(text)

    return text


def validate_query(query: str, max_length: int = MAX_QUERY_LENGTH) -> str:
    """
    Validate and sanitize user query.

    Args:
        query: User query string
        max_length: Maximum allowed length

    Returns:
        Sanitized query string

    Raises:
        ValueError: If query is invalid or contains dangerous patterns
    """
    if not query or not query.strip():
        raise ValueError("Query cannot be empty")

    # Check length
    if len(query) > max_length:
        raise ValueError(f"Query too long. Maximum length is {max_length} characters")

    # Check for SQL injection patterns
    for pattern in DANGEROUS_SQL_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            logger.warning(f"Potential SQL injection detected: {pattern}")
            raise ValueError("Invalid query content detected")

    # Check for script injection
    for pattern in DANGEROUS_SCRIPT_PATTERNS:
        if re.search(pattern, query, re.IGNORECASE):
            logger.warning(f"Potential XSS detected: {pattern}")
            raise ValueError("Invalid query content detected")

    # Check for command injection
    for pattern in DANGEROUS_COMMAND_PATTERNS:
        if re.search(pattern, query):
            logger.warning(f"Potential command injection detected: {pattern}")
            raise ValueError("Invalid query content detected")

    # Sanitize HTML
    sanitized = sanitize_html(query)

    return sanitized.strip()


def sanitize_prompt(user_input: str, max_length: int = MAX_QUERY_LENGTH) -> str:
    """
    Prevent prompt injection attacks by sanitizing user input.

    Args:
        user_input: User input that will be used in AI prompts
        max_length: Maximum allowed length

    Returns:
        Sanitized input safe for use in prompts
    """
    if not user_input:
        return user_input

    # Limit length
    if len(user_input) > max_length:
        user_input = user_input[:max_length]

    # Remove prompt injection patterns
    sanitized = user_input
    for pattern in PROMPT_INJECTION_PATTERNS:
        sanitized = re.sub(pattern, "", sanitized, flags=re.IGNORECASE)

    # Remove excessive whitespace
    sanitized = re.sub(r"\s+", " ", sanitized)

    return sanitized.strip()


def validate_username(username: str) -> str:
    """
    Validate username format.

    Args:
        username: Username to validate

    Returns:
        Validated username

    Raises:
        ValueError: If username is invalid
    """
    if not username or not username.strip():
        raise ValueError("Username cannot be empty")

    if len(username) > MAX_USERNAME_LENGTH:
        raise ValueError(f"Username too long. Maximum length is {MAX_USERNAME_LENGTH}")

    # Only allow alphanumeric, underscore, and hyphen
    if not re.match(r"^[a-zA-Z0-9_-]+$", username):
        raise ValueError(
            "Username can only contain letters, numbers, underscores, and hyphens"
        )

    return username.strip()


def validate_email(email: str) -> str:
    """
    Validate email format.

    Args:
        email: Email to validate

    Returns:
        Validated email

    Raises:
        ValueError: If email is invalid
    """
    if not email or not email.strip():
        raise ValueError("Email cannot be empty")

    if len(email) > MAX_EMAIL_LENGTH:
        raise ValueError(f"Email too long. Maximum length is {MAX_EMAIL_LENGTH}")

    # Basic email validation
    email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(email_pattern, email):
        raise ValueError("Invalid email format")

    return email.strip().lower()


def validate_password(password: str) -> str:
    """
    Validate password strength.

    Args:
        password: Password to validate

    Returns:
        Validated password

    Raises:
        ValueError: If password is too weak
    """
    if not password:
        raise ValueError("Password cannot be empty")

    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")

    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(f"Password too long. Maximum length is {MAX_PASSWORD_LENGTH}")

    # Check for at least one uppercase, one lowercase, and one digit
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter")

    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter")

    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one digit")

    return password


def validate_api_key(api_key: str) -> str:
    """
    Validate API key format.

    Args:
        api_key: API key to validate

    Returns:
        Validated API key

    Raises:
        ValueError: If API key is invalid
    """
    if not api_key or not api_key.strip():
        raise ValueError("API key cannot be empty")

    # API keys should be alphanumeric with underscores and hyphens
    if not re.match(r"^[a-zA-Z0-9_-]+$", api_key):
        raise ValueError("Invalid API key format")

    return api_key.strip()


def sanitize_dict(data: Dict[str, Any], max_depth: int = 5) -> Dict[str, Any]:
    """
    Recursively sanitize dictionary values.

    Args:
        data: Dictionary to sanitize
        max_depth: Maximum recursion depth

    Returns:
        Sanitized dictionary
    """
    if max_depth <= 0:
        return data

    sanitized = {}
    for key, value in data.items():
        if isinstance(value, str):
            sanitized[key] = sanitize_html(value)
        elif isinstance(value, dict):
            sanitized[key] = sanitize_dict(value, max_depth - 1)
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_html(item) if isinstance(item, str) else item for item in value
            ]
        else:
            sanitized[key] = value

    return sanitized
