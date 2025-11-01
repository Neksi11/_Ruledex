# MCP Framework - Unified Test Suite

This directory contains the unified test suite for the MCP Framework, covering all API endpoints, services, and MCP server functionality.

## Test Types

### 🧪 Unit Tests (Mocked)
Fast tests using mocks to test individual components in isolation.

### 🔗 Live Integration Tests (Real Server)
**RECOMMENDED** - Tests against a real running API server with actual requests and responses.

## Test Structure

The test suite is organized into six main categories:

### 1. `test_unified_api.py` - API Tests
Tests all REST API endpoints including:
- **General Endpoints**: Root, health check
- **Authentication**: Registration, login, user info
- **Analysis**: Query analysis endpoint
- **Rule Management**: List rules, get rule by ID
- **Metrics & Analytics**: Get metrics, analytics data
- **Admin Endpoints**: Rule reindexing, admin operations
- **Rate Limiting**: Rate limit enforcement
- **Error Handling**: 404, invalid JSON, missing fields

### 2. `test_unified_services.py` - Service Tests
Tests all core services and components:
- **AI Orchestrator**: OpenRouter/Anthropic initialization, query analysis
- **Rule Storage**: Rule loading, creation, serialization
- **Vector Search**: Search service, queries, results
- **Gate Enforcer**: Gate enforcement, types, severity
- **Context Builder**: Context assembly, sections
- **Prompt Builder**: Prompt generation from templates
- **Cache Manager**: Redis caching, cache info
- **Feedback Collector**: Feedback collection
- **Database Logger**: Database logging
- **Token Optimizer**: Token optimization

### 3. `test_unified_mcp_server.py` - MCP Server Tests
Tests MCP server functionality:
- **Request Processor**: Request validation, ID generation, hashing
- **Development Guidelines Server**: Server initialization, framework extraction
- **MCP Orchestrator**: Query processing, stats
- **Integration Tests**: Full request flow

### 4. `test_live_integration.py` - Live Integration Tests ⭐ **RECOMMENDED**
Tests against a **real running API server** with actual HTTP requests:
- **General Endpoints**: Root, health check (real responses)
- **Authentication Flow**: Register → Login → Get Profile (complete flow)
- **Analysis**: Query analysis with real AI responses
- **Rule Management**: List and filter rules (real data)
- **Metrics**: Get analytics from real database
- **Error Handling**: 404, invalid JSON, missing fields (real errors)
- **Rate Limiting**: Test actual rate limits
- **Complete User Journey**: Full end-to-end scenario from registration to query analysis

**17 comprehensive integration tests covering real user scenarios!**

### 5. `test_security_vulnerabilities.py` - Security Penetration Tests 🔒 **NEW**
Comprehensive security testing including:
- **SQL Injection**: Tests protection against SQL injection attacks
- **XSS (Cross-Site Scripting)**: Tests XSS prevention
- **Command Injection**: Tests command injection protection
- **JWT Security**: Tests token tampering, expiration, and validation
- **Directory Traversal**: Tests path traversal protection
- **Prompt Injection**: Tests AI prompt injection prevention
- **Rate Limiting**: Tests rate limit enforcement
- **Security Headers**: Validates security headers

### 6. `test_edge_cases.py` - Edge Case & Boundary Tests 🎯 **NEW**
Tests extreme inputs and boundary conditions:
- **Extreme Inputs**: Very long queries, empty inputs, whitespace-only
- **Special Characters**: Special character handling
- **Unicode & Emoji**: Unicode and emoji support
- **Concurrent Requests**: Concurrent request handling
- **Malformed Requests**: Invalid JSON, missing fields, wrong content types
- **Boundary Values**: Maximum length inputs, boundary conditions

## Running Tests

### 🔒 Quick Start - Security Tests (NEW & RECOMMENDED)

**Step 1:** Start the API server in one terminal:
```bash
python start_api_server.py
```

**Step 2:** Run security tests in another terminal:
```bash
python run_security_tests.py
```

**Run specific security test suites:**
```bash
# Run only security penetration tests
python run_security_tests.py --security-only

# Run only edge case tests
python run_security_tests.py --edge-only

# Run with verbose output
python run_security_tests.py --verbose

# Stop on first failure
python run_security_tests.py --stop-on-fail
```

This will run comprehensive security penetration tests and edge case tests!

### 🌟 Quick Start - Live Integration Tests (RECOMMENDED)

**Step 1:** Start the API server in one terminal:
```bash
python start_api_server.py
```

**Step 2:** Run live integration tests in another terminal:
```bash
python run_live_tests.py
```

**Or start server automatically:**
```bash
python run_live_tests.py --start-server
```

This will run **17 comprehensive integration tests** against a real running server, testing actual user scenarios!

### Quick Start - Unit Tests (Mocked)

Run all unit tests:
```bash
python run_tests.py
```

### Run Specific Test Suites

Run only API tests:
```bash
python run_tests.py --type api
```

Run only service tests:
```bash
python run_tests.py --type services
```

Run only MCP server tests:
```bash
python run_tests.py --type mcp
```

### Advanced Options

Run with coverage report:
```bash
python run_tests.py --coverage
```

Run with verbose output:
```bash
python run_tests.py --verbose
```

### Using pytest Directly

Run all tests:
```bash
python -m pytest tests/ -v
```

Run specific test file:
```bash
python -m pytest tests/test_unified_api.py -v
```

Run specific test class:
```bash
python -m pytest tests/test_unified_api.py::TestAuthentication -v
```

Run specific test method:
```bash
python -m pytest tests/test_unified_api.py::TestAuthentication::test_login_success -v
```

Run tests matching a pattern:
```bash
python -m pytest tests/ -k "auth" -v
```

Run with coverage:
```bash
python -m pytest tests/ --cov=src --cov-report=html --cov-report=term
```

## Test Markers

Tests can be marked with custom markers for selective execution:

- `@pytest.mark.unit` - Unit tests
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.slow` - Slow tests
- `@pytest.mark.api` - API tests
- `@pytest.mark.mcp` - MCP server tests

Run only unit tests:
```bash
python -m pytest tests/ -m unit -v
```

Skip slow tests:
```bash
python -m pytest tests/ -m "not slow" -v
```

## Test Coverage

To generate a coverage report:

```bash
python run_tests.py --coverage
```

This will:
1. Run all tests with coverage tracking
2. Generate an HTML coverage report in `htmlcov/`
3. Display coverage summary in terminal

View the HTML report:
```bash
# Open htmlcov/index.html in your browser
```

## Writing New Tests

### Adding API Tests

Add new test methods to the appropriate class in `test_unified_api.py`:

```python
class TestMyNewFeature:
    """Test my new feature."""
    
    def test_my_endpoint(self, client):
        """Test my new endpoint."""
        response = client.get("/my-endpoint")
        assert response.status_code == 200
```

### Adding Service Tests

Add new test methods to `test_unified_services.py`:

```python
class TestMyService:
    """Test my service."""
    
    def test_service_initialization(self):
        """Test service initialization."""
        from src.my_service import MyService
        
        service = MyService()
        assert service is not None
```

### Adding MCP Server Tests

Add new test methods to `test_unified_mcp_server.py`:

```python
class TestMyMCPFeature:
    """Test my MCP feature."""
    
    @pytest.mark.asyncio
    async def test_async_feature(self):
        """Test async feature."""
        result = await my_async_function()
        assert result is not None
```

## Fixtures

Common fixtures are defined in `conftest.py`:

- `project_root_path` - Project root directory
- `test_data_dir` - Test data directory
- `mock_openrouter_key` - Mock OpenRouter API key
- `mock_anthropic_key` - Mock Anthropic API key
- `mock_pinecone_key` - Mock Pinecone API key
- `mock_all_keys` - All mock API keys

Use fixtures in your tests:

```python
def test_with_fixture(mock_openrouter_key):
    """Test using fixture."""
    assert mock_openrouter_key == 'test-openrouter-key'
```

## Continuous Integration

The test suite is designed to run in CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Run tests
  run: python run_tests.py --coverage

- name: Upload coverage
  uses: codecov/codecov-action@v3
```

## Troubleshooting

### Import Errors

If you see import errors, make sure you're running tests from the project root:

```bash
cd /path/to/MCPCodeAI-main
python run_tests.py
```

### Missing Dependencies

Install test dependencies:

```bash
pip install pytest pytest-asyncio pytest-cov pytest-mock
```

### API Key Errors

Tests use mock API keys by default. If you see API key errors, check that the fixtures are being used correctly.

### Async Test Errors

For async tests, make sure to use the `@pytest.mark.asyncio` decorator:

```python
@pytest.mark.asyncio
async def test_async_function():
    result = await my_async_function()
    assert result is not None
```

## Best Practices

1. **Keep tests isolated** - Each test should be independent
2. **Use mocks** - Mock external dependencies (APIs, databases)
3. **Test edge cases** - Test both success and failure scenarios
4. **Use descriptive names** - Test names should describe what they test
5. **Keep tests fast** - Mark slow tests with `@pytest.mark.slow`
6. **Clean up** - Use fixtures to set up and tear down test data
7. **Document tests** - Add docstrings explaining what each test does

## Test Statistics

Current test coverage:
- **API Tests**: 40+ test cases
- **Service Tests**: 30+ test cases
- **MCP Server Tests**: 20+ test cases
- **Total**: 90+ test cases

Target coverage: 80%+ code coverage across all modules

