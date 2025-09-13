#!/usr/bin/env python3
"""
Basic usage example for MCP Testing Framework.

This script demonstrates how to:
1. Create test cases
2. Run evaluations
3. Generate reports

Usage:
    python examples/basic_usage.py
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_tester.client import ServerConfig
from mcp_tester.evaluator import ToolSelectionEvaluator, TestCase


# Example test cases
EXAMPLE_TEST_CASES = [
    TestCase(
        query="What data do you have?",
        expected_tool="get_schema",
        expected_params={},
        category="discovery",
        description="Basic schema discovery"
    ),

    TestCase(
        query="Show me all users",
        expected_tool="query_data",
        expected_params={},
        category="data_queries",
        description="Simple data retrieval"
    ),

    TestCase(
        query="Export user data as CSV",
        expected_tool="query_data",
        expected_params={"export_csv": True},
        category="export_requests",
        description="CSV export requirement"
    )
]


async def main():
    """Run basic evaluation example."""

    print("🔧 MCP Testing Framework - Basic Example")
    print("=" * 50)

    # 1. Configure your MCP server
    server_config = ServerConfig(
        command=["python", "-m", "your.mcp.server"],  # Update this
        timeout=30
    )

    print(f"📡 Server: {' '.join(server_config.command)}")
    print(f"📊 Test cases: {len(EXAMPLE_TEST_CASES)}")

    # 2. Create evaluator
    evaluator = ToolSelectionEvaluator(server_config, llm_type="gemini")

    try:
        # 3. Run evaluation
        print("\n🚀 Running evaluation...")
        summary = await evaluator.evaluate(EXAMPLE_TEST_CASES)

        # 4. Print results
        evaluator.print_summary()

        # 5. Generate HTML report
        report_path = Path("test_outputs/basic_example_report.html")
        evaluator.generate_detailed_report(report_path)
        print(f"\n📄 Report saved to: {report_path}")

        return 0 if summary.overall_accuracy >= 0.8 else 1

    except Exception as e:
        print(f"\n❌ Error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)