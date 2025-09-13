#!/usr/bin/env python
"""
Test a single query for tool selection.

Useful for debugging specific tool selection scenarios.

Usage:
    python scripts/test_single_query.py "Show me all load balancers"
    python scripts/test_single_query.py "What tables are available?" --verbose
"""

import sys
import asyncio
import logging
import argparse
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from mcp_tester.client import MCPTestClient, ServerConfig
from mcp_tester.tool_selector import ToolSelector

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    parser = argparse.ArgumentParser(description='Test tool selection for a single query')
    parser.add_argument('query', help='The query to test')
    parser.add_argument(
        '--server',
        type=str,
        default='netquery',
        help='Server to test (default: netquery)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed output'
    )
    parser.add_argument(
        '--llm',
        type=str,
        default='gemini',
        help='LLM to use for tool selection (default: gemini)'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Configure server
    if args.server == 'netquery':
        server_config = ServerConfig(
            command=["python", "-m", "src.text_to_sql.mcp_server"],
            working_directory=Path(__file__).parent.parent.parent  # Go up to netquery root
        )
    else:
        logger.error(f"Unknown server: {args.server}")
        return 1
    
    # Create client and selector
    client = MCPTestClient(server_config)
    selector = ToolSelector(llm_type=args.llm)
    
    try:
        # Connect to server
        logger.info(f"Connecting to {args.server} MCP server...")
        if not await client.connect():
            logger.error("Failed to connect to MCP server")
            return 1
        
        # Get available tools
        tools = client.get_tools()
        logger.info(f"Available tools: {[t['name'] for t in tools]}")
        
        # Select tool for query
        logger.info(f"\nQuery: '{args.query}'")
        logger.info("Selecting tool...")
        
        selection = await selector.select_tool(args.query, tools)
        
        # Display results
        print("\n" + "="*60)
        print(f"📊 Tool Selection Results")
        print("="*60)
        print(f"Query: {args.query}")
        print(f"Selected Tool: {selection.tool_name}")
        print(f"Confidence: {selection.confidence:.1%}")
        print(f"Parameters: {selection.parameters}")
        print(f"\nReasoning: {selection.reasoning}")
        print("="*60)
        
        # Optionally execute the tool
        if selection.tool_name != "none":
            logger.info(f"\nExecuting {selection.tool_name}...")
            try:
                result = await client.call_tool(
                    selection.tool_name,
                    selection.parameters
                )
                
                if args.verbose:
                    print(f"\nTool Result:")
                    print(result.get('result', 'No result'))
                else:
                    print(f"\n✅ Tool executed successfully")
            except Exception as e:
                print(f"\n❌ Tool execution failed: {e}")
        
    finally:
        await client.disconnect()
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)