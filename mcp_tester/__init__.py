"""
MCP Testing Framework

A universal testing framework for Model Context Protocol (MCP) servers.
"""

__version__ = "0.1.0"
__author__ = "MCP Testing Framework Contributors"

from .client import MCPTestClient
from .tool_selector import ToolSelector
from .evaluator import ToolSelectionEvaluator

__all__ = ["MCPTestClient", "ToolSelector", "ToolSelectionEvaluator"]