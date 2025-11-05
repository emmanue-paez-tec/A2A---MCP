"""
Data Agent - Specialized in retrieving data from MCP sources
"""
import asyncio
from typing import Dict, Any, Optional
from loguru import logger

from ..mcp.mcp_client import MCPClient
from ..a2a.a2a_protocol import A2AProtocol, AgentCapability, MessageType


class DataAgent:
    """Agent specialized in data retrieval from MCP sources"""

    def __init__(
        self,
        agent_id: str,
        mcp_server_url: str,
        a2a_host: str = "0.0.0.0",
        a2a_port: int = 8001
    ):
        self.agent_id = agent_id
        self.mcp_client = MCPClient(mcp_server_url)

        # Setup A2A protocol
        self.a2a = A2AProtocol(
            agent_id=agent_id,
            agent_name="DataAgent",
            capabilities=[AgentCapability.DATA_RETRIEVAL]
        )

        # Register handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register A2A message handlers"""
        self.a2a.register_handler("get_weather", self._handle_get_weather)
        self.a2a.register_handler("list_resources", self._handle_list_resources)
        self.a2a.register_handler("read_resource", self._handle_read_resource)
        self.a2a.register_handler("call_tool", self._handle_call_tool)

    async def initialize(self):
        """Initialize the agent"""
        logger.info(f"Initializing DataAgent ({self.agent_id})")

        # Connect to MCP server
        success = await self.mcp_client.initialize()
        if not success:
            raise Exception("Failed to connect to MCP server")

        logger.info("DataAgent initialized successfully")

    async def _handle_get_weather(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle weather data request"""
        city = payload.get("params", {}).get("city", "new_york")

        logger.info(f"Getting weather for {city}")

        result = await self.mcp_client.call_tool(
            tool_name="get_weather",
            arguments={"city": city}
        )

        return {
            "city": city,
            "data": result.get("text") if result else None
        }

    async def _handle_list_resources(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle list resources request"""
        resources = self.mcp_client.get_resources()

        return {
            "resources": [
                {
                    "uri": r.uri,
                    "name": r.name,
                    "description": r.description
                }
                for r in resources
            ]
        }

    async def _handle_read_resource(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle read resource request"""
        uri = payload.get("params", {}).get("uri")

        if not uri:
            raise ValueError("URI is required")

        result = await self.mcp_client.read_resource(uri)

        return {
            "uri": uri,
            "data": result.get("text") if result else None
        }

    async def _handle_call_tool(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle generic tool call request"""
        params = payload.get("params", {})
        tool_name = params.get("tool_name")
        arguments = params.get("arguments", {})

        if not tool_name:
            raise ValueError("tool_name is required")

        result = await self.mcp_client.call_tool(tool_name, arguments)

        return {
            "tool": tool_name,
            "data": result.get("text") if result else None
        }

    async def get_weather_data(self, city: str) -> Optional[str]:
        """Public method to get weather data"""
        result = await self.mcp_client.call_tool(
            tool_name="get_weather",
            arguments={"city": city}
        )
        return result.get("text") if result else None

    async def cleanup(self):
        """Cleanup resources"""
        await self.mcp_client.close()
        logger.info("DataAgent cleaned up")
