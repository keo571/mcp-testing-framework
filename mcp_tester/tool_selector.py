"""
Tool Selection Logic for MCP Testing Framework.

This module implements the "brain" that decides which tool to call
for a given user query, simulating how AI assistants make tool selection decisions.
"""

import os
import logging
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import google.generativeai as genai
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

from .client import MCPTool

logger = logging.getLogger(__name__)


@dataclass
class ToolSelection:
    """Represents a tool selection decision."""
    tool_name: str
    parameters: Dict[str, Any]
    confidence: float  # 0.0 to 1.0
    reasoning: str


class ToolSelector:
    """
    Intelligent tool selection for MCP servers.
    
    Uses LLM-based reasoning to determine which tool should be called
    for a given user query, simulating Claude Desktop's decision process.
    """
    
    def __init__(self, llm_type: str = "gemini"):
        self.llm_type = llm_type
        self.llm = None
        self._initialize_llm()
    
    def _initialize_llm(self):
        """Initialize the LLM for tool selection."""
        if self.llm_type == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY not set. LLM is required for tool selection testing.")
            
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model="gemini-2.5-flash",
                    google_api_key=api_key,
                    temperature=0.1  # Low temperature for consistent decisions
                )
                logger.info("Initialized Gemini LLM for tool selection")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini LLM: {e}")
        else:
            raise ValueError(f"Unsupported LLM type: {self.llm_type}")
    
    async def select_tool(
        self, 
        user_query: str, 
        available_tools: Dict[str, MCPTool]
    ) -> ToolSelection:
        """
        Select the appropriate tool for a user query.
        
        Args:
            user_query: The user's natural language query
            available_tools: Dictionary of available MCP tools
            
        Returns:
            ToolSelection with chosen tool, parameters, and reasoning
        """
        if not self.llm:
            raise ValueError("LLM not initialized. Cannot perform tool selection without LLM.")
        return await self._llm_based_selection(user_query, available_tools)
    
    async def _llm_based_selection(
        self, 
        user_query: str, 
        available_tools: Dict[str, MCPTool]
    ) -> ToolSelection:
        """Use LLM to make tool selection decision."""
        
        # Build tool descriptions for the prompt
        tool_descriptions = []
        for name, tool in available_tools.items():
            params_str = ", ".join([
                f"{param_name}{'*' if param_name in tool.required_params else ''}"
                for param_name in tool.parameters.keys()
            ])
            
            tool_descriptions.append(f"""
**{name}**
- Description: {tool.description}
- Parameters: {params_str}
- Required: {', '.join(tool.required_params) if tool.required_params else 'none'}
""".strip())
        
        tools_text = "\n\n".join(tool_descriptions)
        
        prompt = f"""You are an AI assistant that needs to select the appropriate tool for a user query.

USER QUERY: "{user_query}"

AVAILABLE TOOLS:
{tools_text}

Analyze the user's intent and select the most appropriate tool. Consider:
1. What is the user trying to accomplish?
2. Which tool best matches their intent?
3. What parameters should be passed to the tool?

Respond with JSON in this exact format:
{{
    "tool_name": "selected_tool_name",
    "parameters": {{"param1": "value1", "param2": true}},
    "confidence": 0.95,
    "reasoning": "Brief explanation of why this tool was selected"
}}

Be precise with parameter types (strings, booleans, numbers) and only include parameters that are relevant to the query."""
        
        try:
            response = await self.llm.ainvoke([HumanMessage(content=prompt)])
            result = self._parse_llm_response(response.content, available_tools)
            
            if result:
                return result
            else:
                raise ValueError("Failed to parse LLM response for tool selection")
                
        except Exception as e:
            logger.error(f"LLM-based tool selection failed: {e}")
            raise
    
    def _parse_llm_response(
        self, 
        response_text: str, 
        available_tools: Dict[str, MCPTool]
    ) -> Optional[ToolSelection]:
        """Parse LLM response JSON into ToolSelection."""
        try:
            import json
            import re
            
            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(1)
            else:
                # Try to find JSON directly
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    json_text = json_match.group(0)
                else:
                    return None
            
            data = json.loads(json_text)
            
            # Validate required fields
            if not all(key in data for key in ["tool_name", "parameters", "confidence", "reasoning"]):
                return None
            
            tool_name = data["tool_name"]
            if tool_name not in available_tools:
                return None
            
            return ToolSelection(
                tool_name=tool_name,
                parameters=data["parameters"],
                confidence=float(data["confidence"]),
                reasoning=data["reasoning"]
            )
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            logger.error(f"Failed to parse LLM response: {e}")
            return None
    
    
    def explain_selection(
        self, 
        selection: ToolSelection, 
        user_query: str, 
        available_tools: Dict[str, MCPTool]
    ) -> str:
        """Generate a human-readable explanation of the tool selection."""
        tool = available_tools.get(selection.tool_name)
        if not tool:
            return f"Selected unknown tool: {selection.tool_name}"
        
        explanation = f"""Tool Selection Analysis:
Query: "{user_query}"

Selected Tool: {selection.tool_name}
Description: {tool.description}
Parameters: {selection.parameters}
Confidence: {selection.confidence:.1%}

Reasoning: {selection.reasoning}"""
        
        return explanation