"""
MCP (Model Context Protocol) Client Implementation
Connects to MCP servers and retrieves data sources
"""
import asyncio
import httpx
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field
from loguru import logger


class MCPResource(BaseModel):
    """Represents a resource available via MCP"""
    uri: str
    name: str
    description: Optional[str] = None
    mime_type: Optional[str] = "application/json"


class MCPTool(BaseModel):
    """Represents a tool available via MCP"""
    name: str
    description: str
    input_schema: Dict[str, Any]


class MCPClient:
    """Client for interacting with MCP servers"""

    def __init__(self, server_url: str, timeout: int = 30):
        self.server_url = server_url.rstrip('/')
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
        self._resources: List[MCPResource] = []
        self._tools: List[MCPTool] = []

    async def initialize(self) -> bool:
        """Initialize connection to MCP server"""
        try:
            response = await self.client.post(
                f"{self.server_url}/mcp/initialize",
                json={
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "resources": {"subscribe": True},
                        "tools": {}
                    },
                    "clientInfo": {
                        "name": "PythonMCPClient",
                        "version": "1.0.0"
                    }
                }
            )
            response.raise_for_status()
            logger.info(f"Connected to MCP server: {self.server_url}")

            # Load available resources and tools
            await self._load_resources()
            await self._load_tools()

            return True
        except Exception as e:
            logger.error(f"Failed to initialize MCP client: {e}")
            return False

    async def _load_resources(self):
        """Load available resources from MCP server"""
        try:
            response = await self.client.post(
                f"{self.server_url}/mcp/resources/list",
                json={}
            )
            response.raise_for_status()
            data = response.json()

            self._resources = [
                MCPResource(**resource)
                for resource in data.get("resources", [])
            ]
            logger.info(f"Loaded {len(self._resources)} MCP resources")
        except Exception as e:
            logger.error(f"Failed to load resources: {e}")

    async def _load_tools(self):
        """Load available tools from MCP server"""
        try:
            response = await self.client.post(
                f"{self.server_url}/mcp/tools/list",
                json={}
            )
            response.raise_for_status()
            data = response.json()

            self._tools = [
                MCPTool(**tool)
                for tool in data.get("tools", [])
            ]
            logger.info(f"Loaded {len(self._tools)} MCP tools")
        except Exception as e:
            logger.error(f"Failed to load tools: {e}")

    async def read_resource(self, uri: str) -> Optional[Dict[str, Any]]:
        """Read data from an MCP resource"""
        try:
            response = await self.client.post(
                f"{self.server_url}/mcp/resources/read",
                json={"uri": uri}
            )
            response.raise_for_status()
            data = response.json()

            logger.info(f"Successfully read resource: {uri}")
            return data.get("contents", [{}])[0]
        except Exception as e:
            logger.error(f"Failed to read resource {uri}: {e}")
            return None

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Call an MCP tool"""
        try:
            response = await self.client.post(
                f"{self.server_url}/mcp/tools/call",
                json={
                    "name": tool_name,
                    "arguments": arguments
                }
            )
            response.raise_for_status()
            data = response.json()

            logger.info(f"Successfully called tool: {tool_name}")
            return data.get("content", [{}])[0]
        except Exception as e:
            logger.error(f"Failed to call tool {tool_name}: {e}")
            return None

    def get_resources(self) -> List[MCPResource]:
        """Get list of available resources"""
        return self._resources

    def get_tools(self) -> List[MCPTool]:
        """Get list of available tools"""
        return self._tools

    async def close(self):
        """Close the client connection"""
        await self.client.aclose()
        logger.info("MCP client closed")
