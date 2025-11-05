"""
Analysis Agent - Specialized in analyzing data from other agents
"""
import asyncio
from typing import Dict, Any, Optional
from loguru import logger
import json
import re

from ..a2a.a2a_protocol import A2AProtocol, AgentCapability, MessageType


class AnalysisAgent:
    """Agent specialized in data analysis"""

    def __init__(
        self,
        agent_id: str,
        a2a_host: str = "0.0.0.0",
        a2a_port: int = 8002
    ):
        self.agent_id = agent_id

        # Setup A2A protocol
        self.a2a = A2AProtocol(
            agent_id=agent_id,
            agent_name="AnalysisAgent",
            capabilities=[AgentCapability.DATA_ANALYSIS, AgentCapability.REASONING]
        )

        # Register handlers
        self._register_handlers()

    def _register_handlers(self):
        """Register A2A message handlers"""
        self.a2a.register_handler("analyze_weather", self._handle_analyze_weather)
        self.a2a.register_handler("compare_data", self._handle_compare_data)
        self.a2a.register_handler("summarize", self._handle_summarize)

    async def initialize(self):
        """Initialize the agent"""
        logger.info(f"Initializing AnalysisAgent ({self.agent_id})")
        logger.info("AnalysisAgent initialized successfully")

    async def _handle_analyze_weather(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle weather analysis request"""
        weather_data = payload.get("params", {}).get("data")

        if not weather_data:
            raise ValueError("Weather data is required")

        # Parse the weather data string
        analysis = self._analyze_weather_string(weather_data)

        return {
            "analysis": analysis,
            "raw_data": weather_data
        }

    def _analyze_weather_string(self, data_str: str) -> Dict[str, Any]:
        """Analyze weather data from string format"""
        try:
            # Try to extract temperature and conditions
            analysis = {
                "summary": "Weather data analysis",
                "insights": []
            }

            # Extract temperature
            temp_match = re.search(r"'temperature':\s*(\d+)", data_str)
            if temp_match:
                temp = int(temp_match.group(1))
                analysis["temperature"] = temp

                if temp > 25:
                    analysis["insights"].append("Hot weather - stay hydrated")
                elif temp < 15:
                    analysis["insights"].append("Cold weather - dress warmly")
                else:
                    analysis["insights"].append("Pleasant temperature")

            # Extract humidity
            humidity_match = re.search(r"'humidity':\s*(\d+)", data_str)
            if humidity_match:
                humidity = int(humidity_match.group(1))
                analysis["humidity"] = humidity

                if humidity > 70:
                    analysis["insights"].append("High humidity - may feel uncomfortable")

            # Extract conditions
            conditions_match = re.search(r"'conditions':\s*'([^']+)'", data_str)
            if conditions_match:
                conditions = conditions_match.group(1)
                analysis["conditions"] = conditions

                if "rain" in conditions.lower():
                    analysis["insights"].append("Rainy - bring an umbrella")
                elif "sunny" in conditions.lower():
                    analysis["insights"].append("Sunny - apply sunscreen")

            return analysis

        except Exception as e:
            logger.error(f"Error analyzing weather data: {e}")
            return {"error": str(e)}

    async def _handle_compare_data(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle data comparison request"""
        data1 = payload.get("params", {}).get("data1")
        data2 = payload.get("params", {}).get("data2")

        if not data1 or not data2:
            raise ValueError("Both data1 and data2 are required")

        comparison = {
            "data1_summary": self._summarize_data(data1),
            "data2_summary": self._summarize_data(data2),
            "differences": "Data sets have different values"
        }

        return comparison

    async def _handle_summarize(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Handle summarization request"""
        data = payload.get("params", {}).get("data")

        if not data:
            raise ValueError("Data is required")

        summary = self._summarize_data(data)

        return {"summary": summary}

    def _summarize_data(self, data: Any) -> str:
        """Create a summary of data"""
        if isinstance(data, dict):
            return f"Dictionary with {len(data)} keys: {', '.join(list(data.keys())[:5])}"
        elif isinstance(data, list):
            return f"List with {len(data)} items"
        elif isinstance(data, str):
            return f"String with {len(data)} characters"
        else:
            return f"Data of type {type(data).__name__}"

    async def analyze_weather_from_agent(
        self,
        data_agent_id: str,
        city: str
    ) -> Optional[Dict[str, Any]]:
        """Request weather data from DataAgent and analyze it"""
        logger.info(f"Requesting weather data for {city} from {data_agent_id}")

        # Request data from DataAgent
        response = await self.a2a.request_and_wait(
            receiver_id=data_agent_id,
            action="get_weather",
            params={"city": city}
        )

        if not response or not response.get("success"):
            logger.error("Failed to get weather data")
            return None

        weather_data = response.get("result", {}).get("data")

        if weather_data:
            # Analyze the data
            analysis = self._analyze_weather_string(weather_data)
            return {
                "city": city,
                "analysis": analysis
            }

        return None

    async def cleanup(self):
        """Cleanup resources"""
        logger.info("AnalysisAgent cleaned up")
