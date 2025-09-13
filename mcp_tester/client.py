"""
MCP Test Client for connecting to and testing MCP servers.
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class MCPTool:
    """Represents an MCP tool with its metadata."""
    name: str
    description: str
    parameters: Dict[str, Any]
    required_params: List[str]


@dataclass
class ServerConfig:
    """Configuration for connecting to an MCP server."""
    command: List[str]
    timeout: int = 30
    working_directory: Optional[str] = None


class MCPTestClient:
    """
    A test client for connecting to MCP servers and discovering tools.
    
    This client can connect to any MCP server, discover available tools,
    and provide the information needed for tool selection testing.
    """
    
    def __init__(self, config: ServerConfig):
        self.config = config
        self.process: Optional[asyncio.subprocess.Process] = None
        self.tools: Dict[str, MCPTool] = {}
        self.connected = False
    
    async def connect(self) -> bool:
        """Connect to the MCP server and discover tools."""
        try:
            logger.info(f"Connecting to MCP server: {' '.join(self.config.command)}")
            
            # Start the MCP server process
            self.process = await asyncio.create_subprocess_exec(
                *self.config.command,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.config.working_directory
            )
            
            # Initialize MCP connection
            await self._initialize_connection()
            
            # Discover available tools
            await self._discover_tools()
            
            self.connected = True
            logger.info(f"Successfully connected. Discovered {len(self.tools)} tools.")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to MCP server: {e}")
            await self.disconnect()
            return False
    
    async def disconnect(self):
        """Disconnect from the MCP server."""
        if self.process:
            try:
                self.process.terminate()
                await asyncio.wait_for(self.process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                self.process.kill()
                await self.process.wait()
            finally:
                self.process = None
        
        self.connected = False
        self.tools.clear()
        logger.info("Disconnected from MCP server")
    
    async def _initialize_connection(self):
        """Initialize the MCP protocol connection."""
        # Send MCP initialization request
        init_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "clientInfo": {
                    "name": "mcp-testing-framework",
                    "version": "0.1.0"
                }
            }
        }
        
        response = await self._send_request(init_request)
        if "error" in response:
            raise Exception(f"MCP initialization failed: {response['error']}")
        
        # Send initialized notification
        initialized_notification = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized"
        }
        
        await self._send_notification(initialized_notification)
    
    async def _discover_tools(self):
        """Discover available tools from the MCP server."""
        tools_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list"
        }
        
        response = await self._send_request(tools_request)
        if "error" in response:
            raise Exception(f"Tool discovery failed: {response['error']}")
        
        tools_data = response.get("result", {}).get("tools", [])
        
        for tool_data in tools_data:
            tool = MCPTool(
                name=tool_data["name"],
                description=tool_data.get("description", ""),
                parameters=tool_data.get("inputSchema", {}).get("properties", {}),
                required_params=tool_data.get("inputSchema", {}).get("required", [])
            )
            self.tools[tool.name] = tool
    
    async def _send_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send a JSON-RPC request and get response."""
        if not self.process or not self.process.stdin:
            raise Exception("Not connected to MCP server")
        
        # Send request
        request_line = json.dumps(request) + "\n"
        self.process.stdin.write(request_line.encode())
        await self.process.stdin.drain()
        
        # Read response
        response_line = await asyncio.wait_for(
            self.process.stdout.readline(),
            timeout=self.config.timeout
        )
        
        if not response_line:
            raise Exception("No response from MCP server")
        
        try:
            return json.loads(response_line.decode().strip())
        except json.JSONDecodeError as e:
            raise Exception(f"Invalid JSON response: {e}")
    
    async def _send_notification(self, notification: Dict[str, Any]):
        """Send a JSON-RPC notification (no response expected)."""
        if not self.process or not self.process.stdin:
            raise Exception("Not connected to MCP server")
        
        notification_line = json.dumps(notification) + "\n"
        self.process.stdin.write(notification_line.encode())
        await self.process.stdin.drain()
    
    def get_tools(self) -> Dict[str, MCPTool]:
        """Get discovered tools."""
        return self.tools.copy()
    
    def get_tool_info(self, tool_name: str) -> Optional[MCPTool]:
        """Get information about a specific tool."""
        return self.tools.get(tool_name)
    
