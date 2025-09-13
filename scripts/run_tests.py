#!/usr/bin/env python
"""
Main test runner script for MCP Testing Framework.

Usage:
    python scripts/run_tests.py --server netquery
    python scripts/run_tests.py --server netquery --category data_queries
    python scripts/run_tests.py --server netquery --report
"""

import sys
import asyncio
import logging
import argparse
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_tester.client import ServerConfig
from mcp_tester.evaluator import ToolSelectionEvaluator

# Import test suites
from test_suites.netquery.tool_selection_tests import NETQUERY_TEST_CASES, get_test_cases_by_category

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    parser = argparse.ArgumentParser(description='Run MCP tool selection tests')
    parser.add_argument(
        '--server',
        type=str,
        default='netquery',
        help='Server to test (default: netquery)'
    )
    parser.add_argument(
        '--category',
        type=str,
        help='Test only a specific category (e.g., data_queries, discovery)'
    )
    parser.add_argument(
        '--report',
        action='store_true',
        help='Generate HTML report'
    )
    parser.add_argument(
        '--llm',
        type=str,
        default='gemini',
        help='LLM to use for tool selection (default: gemini)'
    )
    
    args = parser.parse_args()
    
    # Load test cases based on server
    if args.server == 'netquery':
        test_cases = get_test_cases_by_category(args.category) if args.category else NETQUERY_TEST_CASES
        
        # Configure server
        netquery_python = Path(__file__).parent.parent.parent / "netquery" / ".venv" / "bin" / "python"
        server_config = ServerConfig(
            command=[str(netquery_python), "-m", "src.text_to_sql.mcp_server"],
            working_directory=Path(__file__).parent.parent.parent / "netquery"  # Go to netquery directory
        )
    else:
        logger.error(f"Unknown server: {args.server}")
        return 1
    
    # Create evaluator
    evaluator = ToolSelectionEvaluator(server_config, llm_type=args.llm)
    
    # Run evaluation
    logger.info(f"Running {len(test_cases)} test cases for {args.server}")
    summary = await evaluator.evaluate(test_cases)
    
    # Print summary
    evaluator.print_summary()
    
    # Generate report if requested
    if args.report:
        report_path = Path(f"test_outputs/{args.server}_evaluation_report.html")
        evaluator.generate_detailed_report(report_path)
    
    # Return exit code based on success
    return 0 if summary.overall_accuracy >= 0.8 else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)