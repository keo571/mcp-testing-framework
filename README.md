# MCP Testing Framework

A universal testing framework for Model Context Protocol (MCP) servers, focusing on tool selection validation and server functionality testing.

## Features

### Current
- **Tool Selection Testing** - Validates that the right tools are called for given queries
- **Batch Evaluation** - Run hundreds of test cases automatically
- **Universal Design** - Works with any MCP server
- **Configurable Test Suites** - Define server-specific test cases

### Planned
- Protocol compliance testing
- Performance and load testing
- Health monitoring
- End-to-end functional testing

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

### Basic Usage

```bash
# Test all categories for a server
python scripts/run_tests.py --server netquery --report

# Test specific category
python scripts/run_tests.py --server netquery --category data_queries

# Generate HTML report
python scripts/run_tests.py --server netquery --report
```

### Environment Setup

Set up your environment for LLM-based tool selection:

```bash
# Create .env file with your API key
echo "GEMINI_API_KEY=your-api-key-here" > .env
```

### Test Cases

Define test cases in Python (see `test_suites/netquery/tool_selection_tests.py`):

```python
TestCase(
    query="What data do you have?",
    expected_tool="get_schema",
    expected_params={},  # Query params excluded from evaluation
    category="discovery",
    description="Basic schema discovery"
),

TestCase(
    query="Export server data as CSV",
    expected_tool="text_to_sql",
    expected_params={"export_csv": True},  # Only non-query params tested
    category="export_requests",
    description="CSV export requirement"
)
```

## Architecture

### Core Components

- **`mcp_tester.client`** - MCP protocol client for connecting to servers
- **`mcp_tester.tool_selector`** - Tool selection logic (LLM-based or rule-based)
- **`mcp_tester.evaluator`** - Batch testing and evaluation framework

### Test Suites

- **`test_suites/netquery/`** - Tests for Netquery text-to-SQL server
- **`test_suites/generic/`** - Universal test patterns for any MCP server

## Tool Selection Testing

The framework simulates how AI assistants (like Claude Desktop) select tools for user queries:

1. **Connect** to your MCP server
2. **Discover** available tools and their schemas  
3. **Analyze** user query to determine intent
4. **Select** appropriate tool with correct parameters
5. **Compare** against expected behavior

### Evaluation Metrics

- **Tool Selection Accuracy** - Percentage of queries routed to correct tool
- **Required Parameters Accuracy** - Percentage of correct structured parameters (excluding query strings)
- **Overall Accuracy** - Combines tool selection and parameter accuracy
- **Category Breakdown** - Performance by query type (discovery, data_queries, etc.)

## Example Results

### Console Output

```
🔧 MCP Tool Selection Evaluation Summary
========================================================

📊 Overall Results:
  Total Tests: 39
  Overall Accuracy: 94.9%
  Tool Selection Accuracy: 94.9%
  Required Parameters Accuracy: 100.0%

📈 Results by Category:
  discovery: 100.0% (9/9)
  data_queries: 100.0% (9/9)
  help_requests: 100.0% (6/6)
  export_requests: 100.0% (4/4)
  complex_queries: 100.0% (6/6)
  edge_cases: 60.0% (3/5)

⚡ Performance:
  Total Time: 131.1s
  Average per Test: 3.4s
```

### HTML Report

When using the `--report` flag, detailed HTML reports are generated in the `test_outputs/` directory. See [`test_outputs/netquery_evaluation_report.html`](test_outputs/netquery_evaluation_report.html) for an example of the clean, professional output format with:

- Individual test results with pass/fail indicators
- Tool selection and required parameter validation
- Execution time tracking
- Category-based performance breakdowns
- Clean metrics focused on actionable insights

## Supported MCP Servers

- **Netquery** - Network infrastructure text-to-SQL
- **Generic** - Any MCP server with proper configuration

Add your MCP server test suite to help grow the ecosystem!

## License

MIT License - see LICENSE file for details.