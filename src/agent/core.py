"""Core agent implementation using LangGraph."""
import time
from datetime import datetime
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor
from src.agent.tools import APPOINTMENT_TOOLS
from src.agent.prompts import get_system_prompt
from src.models.schemas import Language, SessionContext, ConversationState
from src.services.memory import memory_service
from src.config import get_settings

settings = get_settings()


class AgentState(Dict):
    """State for the agent graph."""
    session_id: str
    user_input: str
    language: str
    patient_id: str
    conversation_history: list
    agent_response: str
    tool_calls: list
    iteration: int


class VoiceAgent:
    """LangGraph-based conversational agent."""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.7,
            api_key=settings.openai_api_key
        )
        self.llm_with_tools = self.llm.bind_tools(APPOINTMENT_TOOLS)
        self.tool_executor = ToolExecutor(APPOINTMENT_TOOLS)
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the agent state graph."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("tools", self._tool_node)
        
        # Set entry point
        workflow.set_entry_point("agent")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END
            }
        )
        
        # Tools always go back to agent
        workflow.add_edge("tools", "agent")
        
        return workflow.compile()
    
    async def _agent_node(self, state: AgentState) -> AgentState:
        """Agent reasoning node."""
        # Get session context
        context = await memory_service.get_session(state["session_id"])
        if not context:
            context = SessionContext(
                session_id=state["session_id"],
                language=Language(state["language"]),
                patient_id=state.get("patient_id", "unknown")
            )
        
        # Get patient summary
        patient_summary = await memory_service.get_patient_summary(
            context.patient_id
        )
        
        # Build conversation history
        history_text = "\n".join([
            f"{turn['role']}: {turn['content']}"
            for turn in context.conversation_history[-5:]
        ])
        
        # Get system prompt
        system_prompt = get_system_prompt(
            language=state["language"],
            patient_id=context.patient_id,
            patient_summary=str(patient_summary),
            conversation_history=history_text,
            current_time=datetime.utcnow().isoformat()
        )
        
        # Create messages
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=state["user_input"])
        ]
        
        # Get response
        response = await self.llm_with_tools.ainvoke(messages)
        
        # Update state
        state["agent_response"] = response.content or ""
        state["tool_calls"] = response.tool_calls if hasattr(response, "tool_calls") else []
        
        return state
    
    async def _tool_node(self, state: AgentState) -> AgentState:
        """Tool execution node."""
        tool_calls = state.get("tool_calls", [])
        
        for tool_call in tool_calls:
            # Execute tool
            result = await self.tool_executor.ainvoke(tool_call)
            
            # Add result to conversation context
            state["conversation_history"].append({
                "role": "tool",
                "tool": tool_call["name"],
                "result": str(result)
            })
        
        state["iteration"] = state.get("iteration", 0) + 1
        return state
    
    def _should_continue(self, state: AgentState) -> str:
        """Decide whether to continue with tools or end."""
        # Check if there are tool calls
        if state.get("tool_calls") and state.get("iteration", 0) < 5:
            return "continue"
        return "end"
    
    async def process_message(
        self,
        session_id: str,
        user_input: str,
        language: Language,
        patient_id: str = "patient_001"
    ) -> tuple[str, float]:
        """
        Process user message and return response.
        Returns: (response_text, latency_ms)
        """
        start_time = time.perf_counter()
        
        # Initialize state
        initial_state = AgentState(
            session_id=session_id,
            user_input=user_input,
            language=language.value,
            patient_id=patient_id,
            conversation_history=[],
            agent_response="",
            tool_calls=[],
            iteration=0
        )
        
        # Run graph
        final_state = await self.graph.ainvoke(initial_state)
        
        # Save conversation turn
        await memory_service.add_conversation_turn(
            session_id, "user", user_input
        )
        await memory_service.add_conversation_turn(
            session_id, "assistant", final_state["agent_response"]
        )
        
        latency_ms = (time.perf_counter() - start_time) * 1000
        
        return final_state["agent_response"], latency_ms


# Global instance
voice_agent = VoiceAgent()
