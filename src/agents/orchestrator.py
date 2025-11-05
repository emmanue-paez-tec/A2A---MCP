"""
Orchestrator Agent - Coordinates multiple agents
"""
import asyncio
from typing import Dict, Any, List, Optional
from loguru import logger

from .data_agent import DataAgent
from .analysis_agent import AnalysisAgent
from ..a2a.a2a_protocol import AgentInfo, AgentCapability


class OrchestratorAgent:
    """Coordinates multiple agents to accomplish complex tasks"""

    def __init__(self, mcp_server_url: str):
        self.mcp_server_url = mcp_server_url
        self.agents: Dict[str, Any] = {}

        # Create specialized agents
        self.data_agent: Optional[DataAgent] = None
        self.analysis_agent: Optional[AnalysisAgent] = None

    async def initialize(self):
        """Initialize all agents"""
        logger.info("Initializing Orchestrator and all agents")

        # Create and initialize DataAgent
        self.data_agent = DataAgent(
            agent_id="data_agent_001",
            mcp_server_url=self.mcp_server_url,
            a2a_port=8001
        )
        await self.data_agent.initialize()
        self.agents["data_agent"] = self.data_agent

        # Create and initialize AnalysisAgent
        self.analysis_agent = AnalysisAgent(
            agent_id="analysis_agent_001",
            a2a_port=8002
        )
        await self.analysis_agent.initialize()
        self.agents["analysis_agent"] = self.analysis_agent

        # Register agents with each other
        self._register_agents()

        logger.info("All agents initialized successfully")

    def _register_agents(self):
        """Register agents in each other's A2A protocols"""
        if self.data_agent and self.analysis_agent:
            # Register DataAgent with AnalysisAgent
            self.analysis_agent.a2a.register_agent(
                self.data_agent.a2a.get_agent_info()
            )

            # Register AnalysisAgent with DataAgent
            self.data_agent.a2a.register_agent(
                self.analysis_agent.a2a.get_agent_info()
            )

            logger.info("Agents registered with each other")

    async def get_and_analyze_weather(self, city: str) -> Dict[str, Any]:
        """
        Complex task: Get weather data and analyze it
        This demonstrates coordination between DataAgent and AnalysisAgent
        """
        logger.info(f"Orchestrating weather analysis for {city}")

        try:
            # Step 1: Get weather data from DataAgent (via MCP)
            logger.info("Step 1: Requesting weather data from DataAgent")
            weather_data = await self.data_agent.get_weather_data(city)

            if not weather_data:
                return {
                    "success": False,
                    "error": "Failed to retrieve weather data"
                }

            logger.info(f"Received weather data: {weather_data[:100]}...")

            # Step 2: Send data to AnalysisAgent for analysis (via A2A)
            logger.info("Step 2: Requesting analysis from AnalysisAgent")
            analysis_response = await self.analysis_agent.a2a.request_and_wait(
                receiver_id=self.data_agent.agent_id,
                action="get_weather",
                params={"city": city}
            )

            if analysis_response and analysis_response.get("success"):
                data_result = analysis_response.get("result", {}).get("data")

                # Analyze the data
                analysis = self.analysis_agent._analyze_weather_string(data_result)

                return {
                    "success": True,
                    "city": city,
                    "raw_data": weather_data,
                    "analysis": analysis,
                    "workflow": [
                        "DataAgent retrieved data via MCP",
                        "AnalysisAgent analyzed data",
                        "Orchestrator coordinated the process"
                    ]
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to analyze data"
                }

        except Exception as e:
            logger.error(f"Error in orchestration: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    async def compare_multiple_cities(self, cities: List[str]) -> Dict[str, Any]:
        """
        Get weather for multiple cities and compare them
        """
        logger.info(f"Comparing weather for cities: {cities}")

        results = {}

        # Get weather data for all cities in parallel
        tasks = [
            self.data_agent.get_weather_data(city)
            for city in cities
        ]

        weather_data_list = await asyncio.gather(*tasks, return_exceptions=True)

        # Analyze each result
        for city, weather_data in zip(cities, weather_data_list):
            if isinstance(weather_data, Exception):
                results[city] = {"error": str(weather_data)}
            elif weather_data:
                analysis = self.analysis_agent._analyze_weather_string(weather_data)
                results[city] = {
                    "raw_data": weather_data,
                    "analysis": analysis
                }
            else:
                results[city] = {"error": "No data available"}

        return {
            "success": True,
            "cities": cities,
            "results": results,
            "summary": f"Compared weather data for {len(cities)} cities"
        }

    async def get_mcp_resources(self) -> Dict[str, Any]:
        """Get available MCP resources"""
        resources = self.data_agent.mcp_client.get_resources()

        return {
            "success": True,
            "resources": [
                {
                    "uri": r.uri,
                    "name": r.name,
                    "description": r.description
                }
                for r in resources
            ]
        }

    async def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all agents"""
        return {
            "orchestrator": "active",
            "agents": {
                name: {
                    "id": agent.agent_id,
                    "capabilities": [cap.value for cap in agent.a2a.capabilities],
                    "status": "active"
                }
                for name, agent in self.agents.items()
            }
        }

    async def cleanup(self):
        """Cleanup all agents"""
        logger.info("Cleaning up all agents")

        if self.data_agent:
            await self.data_agent.cleanup()

        if self.analysis_agent:
            await self.analysis_agent.cleanup()

        logger.info("Cleanup complete")
