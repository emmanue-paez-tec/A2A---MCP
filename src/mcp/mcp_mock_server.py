"""
Mock MCP Server for testing
Simulates a weather data source
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
import random
from datetime import datetime

app = FastAPI(title="Mock MCP Server")


class MCPInitializeRequest(BaseModel):
    protocolVersion: str
    capabilities: Dict[str, Any]
    clientInfo: Dict[str, str]


class MCPResourceRead(BaseModel):
    uri: str


class MCPToolCall(BaseModel):
    name: str
    arguments: Dict[str, Any]


# Mock weather data
WEATHER_DATA = {
    "new_york": {
        "temperature": 22,
        "humidity": 65,
        "conditions": "Partly cloudy",
        "wind_speed": 15
    },
    "london": {
        "temperature": 18,
        "humidity": 70,
        "conditions": "Rainy",
        "wind_speed": 20
    },
    "tokyo": {
        "temperature": 25,
        "humidity": 60,
        "conditions": "Sunny",
        "wind_speed": 10
    }
}


@app.post("/mcp/initialize")
async def initialize(request: MCPInitializeRequest):
    """Initialize MCP connection"""
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "resources": {"subscribe": True},
            "tools": {}
        },
        "serverInfo": {
            "name": "WeatherMCPServer",
            "version": "1.0.0"
        }
    }


@app.post("/mcp/resources/list")
async def list_resources():
    """List available resources"""
    return {
        "resources": [
            {
                "uri": "weather://current",
                "name": "Current Weather Data",
                "description": "Real-time weather information for major cities",
                "mime_type": "application/json"
            },
            {
                "uri": "weather://forecast",
                "name": "Weather Forecast",
                "description": "7-day weather forecast",
                "mime_type": "application/json"
            }
        ]
    }


@app.post("/mcp/resources/read")
async def read_resource(request: MCPResourceRead):
    """Read a specific resource"""
    if request.uri == "weather://current":
        return {
            "contents": [{
                "uri": request.uri,
                "mimeType": "application/json",
                "text": str(WEATHER_DATA)
            }]
        }
    elif request.uri == "weather://forecast":
        forecast = {city: {
            "day1": {"temp": data["temperature"] + random.randint(-3, 3)},
            "day2": {"temp": data["temperature"] + random.randint(-3, 3)},
            "day3": {"temp": data["temperature"] + random.randint(-3, 3)}
        } for city, data in WEATHER_DATA.items()}
        return {
            "contents": [{
                "uri": request.uri,
                "mimeType": "application/json",
                "text": str(forecast)
            }]
        }
    else:
        raise HTTPException(status_code=404, detail="Resource not found")


@app.post("/mcp/tools/list")
async def list_tools():
    """List available tools"""
    return {
        "tools": [
            {
                "name": "get_weather",
                "description": "Get current weather for a specific city",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "City name (e.g., 'new_york', 'london', 'tokyo')"
                        }
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_forecast",
                "description": "Get weather forecast for a city",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string"},
                        "days": {"type": "integer", "default": 3}
                    },
                    "required": ["city"]
                }
            }
        ]
    }


@app.post("/mcp/tools/call")
async def call_tool(request: MCPToolCall):
    """Execute a tool"""
    if request.name == "get_weather":
        city = request.arguments.get("city", "").lower()
        if city in WEATHER_DATA:
            return {
                "content": [{
                    "type": "text",
                    "text": str(WEATHER_DATA[city])
                }]
            }
        else:
            raise HTTPException(status_code=404, detail=f"Weather data not found for {city}")

    elif request.name == "get_forecast":
        city = request.arguments.get("city", "").lower()
        days = request.arguments.get("days", 3)
        if city in WEATHER_DATA:
            base_temp = WEATHER_DATA[city]["temperature"]
            forecast = {
                f"day{i+1}": {
                    "temperature": base_temp + random.randint(-5, 5),
                    "conditions": random.choice(["Sunny", "Cloudy", "Rainy"])
                }
                for i in range(days)
            }
            return {
                "content": [{
                    "type": "text",
                    "text": str(forecast)
                }]
            }
        else:
            raise HTTPException(status_code=404, detail=f"City not found: {city}")

    else:
        raise HTTPException(status_code=404, detail="Tool not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
