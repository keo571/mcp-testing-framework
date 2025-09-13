# Test Case Documentation

This document explains how to write effective test cases for MCP tool selection testing.

## TestCase Structure

```python
TestCase(
    query: str,                    # User query to test
    expected_tool: str,            # Tool that should be selected
    expected_params: Dict[str, Any], # Expected parameters (excluding query strings)
    category: str,                 # Category for grouping (optional)
    description: str               # Human-readable description (optional)
)
```

## Key Principles

### 1. Query Parameters Are Ignored

The evaluation framework **excludes query-like parameters** from comparison since they are passthroughs to the tool:

```python
# ✅ GOOD: Only test structured parameters
TestCase(
    query="Export server data as CSV",
    expected_tool="text_to_sql",
    expected_params={"export_csv": True},  # Only flags/options tested
    category="export_requests"
)

# ❌ BAD: Don't test query string variations
TestCase(
    query="Export server data as CSV",
    expected_tool="text_to_sql",
    expected_params={
        "query": "Export server data",  # This will be ignored
        "export_csv": True
    }
)
```

### 2. Focus on Tool Selection + Structured Parameters

Test what actually affects tool behavior:

- **Tool Selection**: Did it choose the right tool?
- **Boolean flags**: `export_csv`, `show_explanation`, etc.
- **Enum values**: `category: "troubleshooting"`
- **Arrays**: `table_names: ["users", "orders"]`

### 3. Required vs Optional Parameters

The framework uses the tool schema to distinguish required from optional parameters:

```python
# For a tool with schema:
# - Required: ["query"]
# - Optional: ["export_csv", "show_explanation"]

TestCase(
    query="Show load balancers with explanation",
    expected_tool="text_to_sql",
    expected_params={"show_explanation": True},  # Optional param
    # Missing "query" is OK since it's excluded from evaluation
    # Missing "export_csv" is OK since it's optional
)
```

## Categories

Organize tests by intent/complexity:

### discovery
Schema exploration and metadata queries:
```python
TestCase(
    query="What tables are available?",
    expected_tool="get_schema",
    expected_params={},
    category="discovery"
)
```

### data_queries
Actual data retrieval:
```python
TestCase(
    query="List unhealthy servers",
    expected_tool="text_to_sql",
    expected_params={},
    category="data_queries"
)
```

### help_requests
User seeking guidance:
```python
TestCase(
    query="What can I ask you?",
    expected_tool="suggest_queries",
    expected_params={},
    category="help_requests"
)
```

### export_requests
Output format requirements:
```python
TestCase(
    query="Export server data as CSV",
    expected_tool="text_to_sql",
    expected_params={"export_csv": True},
    category="export_requests"
)
```

### complex_queries
Multiple requirements:
```python
TestCase(
    query="Show network traffic and explain your analysis",
    expected_tool="text_to_sql",
    expected_params={
        "show_explanation": True,
        "export_html": True
    },
    category="complex_queries"
)
```

### edge_cases
Ambiguous or challenging queries:
```python
TestCase(
    query="Tell me about load balancers",  # Could be schema OR data
    expected_tool="get_schema",           # Schema info preferred
    expected_params={"table_names": ["load_balancers"]},
    category="edge_cases"
)
```

## Best Practices

### 1. Write Clear Descriptions
```python
TestCase(
    query="...",
    expected_tool="...",
    expected_params={...},
    description="Specific table information with sample data request"
)
```

### 2. Test Parameter Combinations
```python
# Test each boolean flag
TestCase(query="...", expected_params={"export_csv": True})
TestCase(query="...", expected_params={"show_explanation": True})
TestCase(query="...", expected_params={"export_csv": True, "show_explanation": True})
```

### 3. Cover Edge Cases
```python
# Ambiguous queries
TestCase(
    query="Show me everything",
    expected_tool="get_schema",  # Schema overview preferred over data dump
    expected_params={},
    category="edge_cases",
    description="Overly broad request - should show schema not data"
)
```

### 4. Test Natural Language Variations
```python
# Same intent, different phrasing
TestCase(query="List all servers", ...)
TestCase(query="Show me all servers", ...)
TestCase(query="What servers do you have?", ...)
```

## Evaluation Metrics

Your test cases will be evaluated on:

- **Tool Selection Accuracy**: % choosing correct tool
- **Required Parameters Accuracy**: % setting required structured params correctly
- **Overall Accuracy**: Both tool and params must be correct
- **Category Breakdown**: Performance by test category

## Example Test Suite Structure

```python
NETQUERY_TEST_CASES = [
    # Discovery queries (9 tests)
    TestCase(query="What tables are available?", ...),
    TestCase(query="Tell me about load_balancers table", ...),

    # Data queries (9 tests)
    TestCase(query="Show all load balancers", ...),
    TestCase(query="List unhealthy servers", ...),

    # Export requests (4 tests)
    TestCase(query="Export server data as CSV", ...),

    # Complex queries (6 tests)
    TestCase(query="Show traffic with explanation and export", ...),

    # Edge cases (5 tests)
    TestCase(query="Show me everything", ...),
]
```

This structure provides comprehensive coverage while focusing on what actually matters for tool selection quality.