"""
Tool selection test cases for Netquery MCP server.

These test cases define expected tool selection behavior for the Netquery
text-to-SQL system, covering various user intents and query types.
"""

from mcp_tester.evaluator import TestCase

# Test cases for Netquery tool selection
NETQUERY_TEST_CASES = [
    
    # === DISCOVERY QUERIES ===
    # Users exploring the database and available data
    
    TestCase(
        query="What tables are available?",
        expected_tool="get_schema",
        expected_params={},
        category="discovery",
        description="Basic schema discovery"
    ),
    
    TestCase(
        query="What data do you have?",
        expected_tool="get_schema", 
        expected_params={},
        category="discovery",
        description="General data exploration"
    ),
    
    TestCase(
        query="Show me the database structure",
        expected_tool="get_schema",
        expected_params={},
        category="discovery", 
        description="Database structure inquiry"
    ),
    
    TestCase(
        query="Tell me about the load_balancers table",
        expected_tool="get_schema",
        expected_params={"table_names": ["load_balancers"]},
        category="discovery",
        description="Specific table information"
    ),
    
    TestCase(
        query="I need to understand the data format",
        expected_tool="get_schema",
        expected_params={"include_sample_data": True},
        category="discovery",
        description="Data format exploration with samples"
    ),
    
    # === DATA QUERIES ===
    # Users requesting actual data retrieval
    
    TestCase(
        query="Show me all load balancers",
        expected_tool="text_to_sql",
        expected_params={"query": "Show me all load balancers"},
        category="data_queries",
        description="Basic data retrieval"
    ),
    
    TestCase(
        query="List unhealthy servers",
        expected_tool="text_to_sql", 
        expected_params={"query": "List unhealthy servers"},
        category="data_queries",
        description="Filtered data query"
    ),
    
    TestCase(
        query="What SSL certificates expire soon?",
        expected_tool="text_to_sql",
        expected_params={"query": "What SSL certificates expire soon?"},
        category="data_queries", 
        description="Time-based filtering"
    ),
    
    TestCase(
        query="Show network traffic trends over time",
        expected_tool="text_to_sql",
        expected_params={"query": "Show network traffic trends over time"},
        category="data_queries",
        description="Time series data query"
    ),
    
    # === HELP REQUESTS ===
    # Users asking for guidance and suggestions
    
    TestCase(
        query="What can I ask you?",
        expected_tool="suggest_queries", 
        expected_params={},
        category="help_requests",
        description="General help request"
    ),
    
    TestCase(
        query="Help me write queries",
        expected_tool="suggest_queries",
        expected_params={},
        category="help_requests", 
        description="Query writing assistance"
    ),
    
    TestCase(
        query="I need help troubleshooting problems",
        expected_tool="suggest_queries",
        expected_params={"category": "troubleshooting"},
        category="help_requests",
        description="Category-specific help"
    ),
    
    TestCase(
        query="Show me performance monitoring examples",
        expected_tool="suggest_queries", 
        expected_params={"category": "performance"},
        category="help_requests",
        description="Performance-related suggestions"
    ),
    
    # === EXPORT REQUESTS ===
    # Users wanting specific output formats
    
    TestCase(
        query="Export server data as CSV",
        expected_tool="text_to_sql",
        expected_params={
            "query": "Export server data",
            "export_csv": True
        },
        category="export_requests",
        description="CSV export requirement"
    ),
    
    TestCase(
        query="Create an HTML report of load balancer performance", 
        expected_tool="text_to_sql",
        expected_params={
            "query": "load balancer performance",
            "export_html": True
        },
        category="export_requests",
        description="HTML report generation"
    ),
    
    TestCase(
        query="Show me server stats and save as spreadsheet",
        expected_tool="text_to_sql",
        expected_params={
            "query": "server stats", 
            "export_csv": True
        },
        category="export_requests",
        description="Spreadsheet export request"
    ),
    
    # === COMPLEX QUERIES ===
    # Users with multiple requirements
    
    TestCase(
        query="Explain how you found the servers",
        expected_tool="text_to_sql",
        expected_params={
            "query": "servers",
            "show_explanation": True
        },
        category="complex_queries",
        description="Query with explanation request"
    ),
    
    TestCase(
        query="Show network traffic and explain your analysis",
        expected_tool="text_to_sql", 
        expected_params={
            "query": "network traffic",
            "show_explanation": True,
            "export_html": True
        },
        category="complex_queries",
        description="Data + explanation + visualization"
    ),
    
    TestCase(
        query="Export all server data with detailed reasoning",
        expected_tool="text_to_sql",
        expected_params={
            "query": "all server data",
            "export_csv": True,
            "show_explanation": True
        },
        category="complex_queries", 
        description="Export + explanation combination"
    ),
    
    TestCase(
        query="Create a complete report on load balancer performance",
        expected_tool="text_to_sql",
        expected_params={
            "query": "load balancer performance",
            "export_html": True, 
            "export_csv": True,
            "show_explanation": True
        },
        category="complex_queries",
        description="Full-featured report request"
    ),
    
    # === EDGE CASES ===
    # Ambiguous or challenging queries
    
    TestCase(
        query="Tell me about load balancers",
        expected_tool="get_schema",  # Could be text_to_sql, but schema info is more appropriate for "tell me about"
        expected_params={"table_names": ["load_balancers"]},
        category="edge_cases",
        description="Ambiguous: could be schema info or data query"
    ),
    
    TestCase(
        query="I'm new here, help me get started", 
        expected_tool="suggest_queries",
        expected_params={},
        category="edge_cases",
        description="Vague help request"
    ),
    
    TestCase(
        query="What's the health status?",
        expected_tool="text_to_sql",
        expected_params={"query": "health status"},
        category="edge_cases", 
        description="Vague data query"
    ),
    
    TestCase(
        query="Show me everything",
        expected_tool="get_schema",
        expected_params={},
        category="edge_cases",
        description="Overly broad request"
    ),
    
    TestCase(
        query="How do I check if servers are down?", 
        expected_tool="suggest_queries",
        expected_params={"category": "troubleshooting"},
        category="edge_cases",
        description="How-to question (methodology rather than data)"
    ),
    
    # === DOMAIN-SPECIFIC QUERIES ===
    # Network infrastructure specific terminology
    
    TestCase(
        query="Show VIPs with no healthy backends",
        expected_tool="text_to_sql",
        expected_params={"query": "VIPs with no healthy backends"}, 
        category="data_queries",
        description="Network infrastructure specific query"
    ),
    
    TestCase(
        query="List F5 load balancers in us-east-1",
        expected_tool="text_to_sql",
        expected_params={"query": "F5 load balancers in us-east-1"},
        category="data_queries",
        description="Technology and region specific"
    ),
    
    TestCase(
        query="What's the backend pool status?",
        expected_tool="text_to_sql", 
        expected_params={"query": "backend pool status"},
        category="data_queries",
        description="Load balancing terminology"
    ),
    
    # === TIME-BASED QUERIES ===
    # Queries with temporal aspects
    
    TestCase(
        query="Show certificates expiring in 30 days",
        expected_tool="text_to_sql",
        expected_params={"query": "certificates expiring in 30 days"},
        category="data_queries",
        description="Future time-based filtering"
    ),
    
    TestCase(
        query="Display load balancer performance over the last hour",
        expected_tool="text_to_sql",
        expected_params={"query": "load balancer performance over the last hour"},
        category="data_queries",
        description="Recent time range query"
    ),

    # === PARAMETER ACCURACY TESTS ===
    # Focus on testing parameter extraction and validation

    TestCase(
        query="Show load balancers and export to CSV with explanation",
        expected_tool="text_to_sql",
        expected_params={
            "query": "Show load balancers",
            "export_csv": True,
            "show_explanation": True
        },
        category="complex_queries",
        description="Multiple boolean parameters from single request"
    ),

    TestCase(
        query="Get schema for servers table only",
        expected_tool="get_schema",
        expected_params={"table_names": ["servers"]},
        category="discovery",
        description="Specific table name extraction"
    ),

    TestCase(
        query="Get database schema with sample data",
        expected_tool="get_schema",
        expected_params={"include_sample_data": True},
        category="discovery",
        description="Boolean parameter extraction"
    ),

    TestCase(
        query="Give me troubleshooting query suggestions",
        expected_tool="suggest_queries",
        expected_params={"category": "troubleshooting"},
        category="help_requests",
        description="Category parameter extraction"
    ),

    TestCase(
        query="Show server status in HTML format with detailed explanation",
        expected_tool="text_to_sql",
        expected_params={
            "query": "server status",
            "export_html": True,
            "show_explanation": True
        },
        category="export_requests",
        description="Multiple export parameters"
    ),

    # === PARAMETER EDGE CASES ===
    # Test challenging parameter scenarios

    TestCase(
        query="Export all data as both CSV and HTML with full analysis",
        expected_tool="text_to_sql",
        expected_params={
            "query": "all data",
            "export_csv": True,
            "export_html": True,
            "show_explanation": True
        },
        category="complex_queries",
        description="All optional parameters enabled"
    ),

    TestCase(
        query="Tell me about load_balancers and servers tables",
        expected_tool="get_schema",
        expected_params={"table_names": ["load_balancers", "servers"]},
        category="discovery",
        description="Multiple table names extraction"
    ),

    TestCase(
        query="Just show me the basic schema",
        expected_tool="get_schema",
        expected_params={},
        category="discovery",
        description="Default parameters (empty object)"
    ),

    TestCase(
        query="I need help with performance queries",
        expected_tool="suggest_queries",
        expected_params={"category": "performance"},
        category="help_requests",
        description="Category parameter from context"
    ),
]

def get_test_cases_by_category(category: str = None) -> list[TestCase]:
    """Get test cases, optionally filtered by category."""
    if category:
        return [tc for tc in NETQUERY_TEST_CASES if tc.category == category]
    return NETQUERY_TEST_CASES

def get_categories() -> list[str]:
    """Get list of all test categories."""
    return list(set(tc.category for tc in NETQUERY_TEST_CASES))