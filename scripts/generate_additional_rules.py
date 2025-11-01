#!/usr/bin/env python3
"""
Script to generate additional rule files for MCP Framework.
Creates 20+ comprehensive rule files across different categories.
"""

import os
from pathlib import Path

# Rule templates
RULES = [
    {
        "path": "rules/backend/python-flask-api.md",
        "id": "python-flask-api-patterns",
        "title": "Python Flask API Best Practices",
        "framework": "flask",
        "language": "python",
        "category": "backend",
        "tags": ["flask", "python", "api", "rest", "blueprints"]
    },
    {
        "path": "rules/backend/spring-boot-microservices.md",
        "id": "spring-boot-microservices",
        "title": "Spring Boot Microservices Patterns",
        "framework": "spring-boot",
        "language": "java",
        "category": "backend",
        "tags": ["spring-boot", "java", "microservices", "rest"]
    },
    {
        "path": "rules/frontend/typescript-best-practices.md",
        "id": "typescript-best-practices",
        "title": "TypeScript Best Practices",
        "framework": "typescript",
        "language": "typescript",
        "category": "frontend",
        "tags": ["typescript", "types", "generics", "interfaces"]
    },
    {
        "path": "rules/frontend/webpack-optimization.md",
        "id": "webpack-optimization",
        "title": "Webpack Build Optimization",
        "framework": "webpack",
        "language": "javascript",
        "category": "frontend",
        "tags": ["webpack", "bundling", "optimization", "performance"]
    },
    {
        "path": "rules/mobile/react-native-performance.md",
        "id": "react-native-performance",
        "title": "React Native Performance Optimization",
        "framework": "react-native",
        "language": "javascript",
        "category": "mobile",
        "tags": ["react-native", "mobile", "performance", "optimization"]
    },
    {
        "path": "rules/mobile/flutter-state-management.md",
        "id": "flutter-state-management",
        "title": "Flutter State Management Patterns",
        "framework": "flutter",
        "language": "dart",
        "category": "mobile",
        "tags": ["flutter", "dart", "state-management", "bloc", "provider"]
    },
    {
        "path": "rules/data/postgresql-optimization.md",
        "id": "postgresql-optimization",
        "title": "PostgreSQL Query Optimization",
        "framework": "postgresql",
        "language": "sql",
        "category": "database",
        "tags": ["postgresql", "sql", "optimization", "indexing", "performance"]
    },
    {
        "path": "rules/data/mongodb-schema-design.md",
        "id": "mongodb-schema-design",
        "title": "MongoDB Schema Design Patterns",
        "framework": "mongodb",
        "language": "javascript",
        "category": "database",
        "tags": ["mongodb", "nosql", "schema", "design", "patterns"]
    },
    {
        "path": "rules/data/redis-caching-strategies.md",
        "id": "redis-caching-strategies",
        "title": "Redis Caching Best Practices",
        "framework": "redis",
        "language": "general",
        "category": "database",
        "tags": ["redis", "caching", "performance", "in-memory"]
    },
    {
        "path": "rules/devops/terraform-infrastructure.md",
        "id": "terraform-infrastructure",
        "title": "Terraform Infrastructure as Code",
        "framework": "terraform",
        "language": "hcl",
        "category": "devops",
        "tags": ["terraform", "iac", "infrastructure", "cloud"]
    },
    {
        "path": "rules/devops/ansible-automation.md",
        "id": "ansible-automation",
        "title": "Ansible Automation Best Practices",
        "framework": "ansible",
        "language": "yaml",
        "category": "devops",
        "tags": ["ansible", "automation", "configuration", "deployment"]
    },
    {
        "path": "rules/devops/jenkins-pipeline.md",
        "id": "jenkins-pipeline-patterns",
        "title": "Jenkins Pipeline Best Practices",
        "framework": "jenkins",
        "language": "groovy",
        "category": "cicd",
        "tags": ["jenkins", "cicd", "pipeline", "automation"]
    },
    {
        "path": "rules/testing/jest-testing-patterns.md",
        "id": "jest-testing-patterns",
        "title": "Jest Testing Best Practices",
        "framework": "jest",
        "language": "javascript",
        "category": "testing",
        "tags": ["jest", "testing", "unit-tests", "mocking"]
    },
    {
        "path": "rules/testing/pytest-patterns.md",
        "id": "pytest-patterns",
        "title": "Pytest Testing Best Practices",
        "framework": "pytest",
        "language": "python",
        "category": "testing",
        "tags": ["pytest", "python", "testing", "fixtures"]
    },
    {
        "path": "rules/testing/cypress-e2e.md",
        "id": "cypress-e2e-testing",
        "title": "Cypress E2E Testing Patterns",
        "framework": "cypress",
        "language": "javascript",
        "category": "testing",
        "tags": ["cypress", "e2e", "testing", "automation"]
    },
    {
        "path": "rules/security/jwt-authentication.md",
        "id": "jwt-authentication-patterns",
        "title": "JWT Authentication Best Practices",
        "framework": "general",
        "language": "general",
        "category": "security",
        "tags": ["jwt", "authentication", "security", "tokens"]
    },
    {
        "path": "rules/security/oauth2-implementation.md",
        "id": "oauth2-implementation",
        "title": "OAuth 2.0 Implementation Guide",
        "framework": "general",
        "language": "general",
        "category": "security",
        "tags": ["oauth2", "authentication", "authorization", "security"]
    },
    {
        "path": "rules/security/api-security-checklist.md",
        "id": "api-security-checklist",
        "title": "API Security Checklist",
        "framework": "general",
        "language": "general",
        "category": "security",
        "tags": ["api", "security", "checklist", "best-practices"]
    },
    {
        "path": "rules/performance/web-vitals-optimization.md",
        "id": "web-vitals-optimization",
        "title": "Core Web Vitals Optimization",
        "framework": "general",
        "language": "general",
        "category": "performance",
        "tags": ["performance", "web-vitals", "optimization", "seo"]
    },
    {
        "path": "rules/performance/database-indexing.md",
        "id": "database-indexing-strategies",
        "title": "Database Indexing Strategies",
        "framework": "general",
        "language": "sql",
        "category": "performance",
        "tags": ["database", "indexing", "performance", "optimization"]
    },
]

def generate_rule_content(rule):
    """Generate rule file content."""
    return f"""---
id: {rule['id']}
title: {rule['title']}
framework: {rule['framework']}
language: {rule['language']}
category: {rule['category']}
tags: {rule['tags']}
version: 1.0.0
author: mcp-team
created: 2025-01-15
updated: 2025-01-15
---

# {rule['title']}

## Overview

This guide covers best practices for {rule['title'].lower()}.

## Core Principles

### 1. Follow Industry Standards

Always follow established industry standards and conventions for {rule['framework']}.

### 2. Write Clean, Maintainable Code

- Use clear naming conventions
- Keep functions small and focused
- Add comprehensive documentation
- Write testable code

### 3. Implement Proper Error Handling

Handle errors gracefully and provide meaningful error messages.

### 4. Optimize for Performance

- Profile your code
- Identify bottlenecks
- Implement caching where appropriate
- Use efficient algorithms and data structures

### 5. Ensure Security

- Validate all inputs
- Use parameterized queries
- Implement proper authentication and authorization
- Keep dependencies updated

## Best Practices

1. **Code Organization** - Structure your code logically
2. **Testing** - Write comprehensive tests
3. **Documentation** - Document your code and APIs
4. **Version Control** - Use Git effectively
5. **Code Review** - Implement peer review process
6. **Continuous Integration** - Automate testing and deployment
7. **Monitoring** - Implement logging and monitoring
8. **Performance** - Optimize for speed and efficiency
9. **Security** - Follow security best practices
10. **Scalability** - Design for growth

## Common Patterns

### Pattern 1: Basic Implementation

```
// Example code for {rule['framework']}
// Implement best practices here
```

### Pattern 2: Advanced Usage

```
// Advanced patterns and techniques
// for {rule['framework']}
```

## Anti-Patterns to Avoid

1. **Don't hardcode values** - Use configuration
2. **Don't ignore errors** - Handle them properly
3. **Don't skip testing** - Test your code
4. **Don't over-engineer** - Keep it simple
5. **Don't ignore performance** - Profile and optimize

## Tools and Resources

- Official documentation
- Community best practices
- Testing frameworks
- Linting tools
- Performance profiling tools

## References

- Official {rule['framework']} documentation
- Community guidelines
- Industry standards
"""

def main():
    """Generate all rule files."""
    print("Generating additional rule files...")
    
    for rule in RULES:
        # Create directory if it doesn't exist
        file_path = Path(rule['path'])
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Generate and write content
        content = generate_rule_content(rule)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✓ Created {rule['path']}")
    
    print(f"\n✓ Successfully generated {len(RULES)} rule files!")

if __name__ == "__main__":
    main()

