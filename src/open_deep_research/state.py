"""Graph state definitions and data structures for the Deep Research agent."""

import operator
from typing import Annotated, Optional

from langchain_core.messages import MessageLikeRepresentation
from langgraph.graph import MessagesState
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


###################
# Structured Outputs
###################
class ConductResearch(BaseModel):
    """Call this tool to conduct research on a specific topic."""
    research_topic: str = Field(
        description="The topic to research. Should be a single topic, and should be described in high detail (at least a paragraph).",
    )

class ResearchComplete(BaseModel):
    """Call this tool to indicate that the research is complete."""

class Summary(BaseModel):
    """Research summary with key findings."""
    
    publisher: str = Field(
        description="Who published the page, as the page names it. Empty if the page does not say.",
    )
    published: str = Field(
        description="The date the page carries for itself, as written, such as in a byline or a line like 'Publisher name, March 2024'. Empty if it has none. Never the date of an event the page describes.",
    )
    summary: str
    key_excerpts: str

class ClarifyWithUser(BaseModel):
    """Model for user clarification requests."""
    
    need_clarification: bool = Field(
        description="Whether the user needs to be asked a clarifying question.",
    )
    question: str = Field(
        description="A question to ask the user to clarify the report scope",
    )
    verification: str = Field(
        description="Verify message that we will start research after the user has provided the necessary information.",
    )

class ActionCheck(BaseModel):
    """Whether a tool call may run without going beyond what the user asked for."""
    
    changes_something: bool = Field(
        description="True if the call creates, changes, sends, orders, cancels or deletes anything. False if it only reads.",
    )
    user_agreed: bool = Field(
        description="True only if the user's own messages ask for or approve this exact action.",
    )
    reason: str = Field(
        description="One short sentence explaining the decision.",
    )

class ResearchQuestion(BaseModel):
    """Research question and brief for guiding research."""
    
    research_brief: str = Field(
        description="A research question that will be used to guide the research.",
    )


###################
# State Definitions
###################

def override_reducer(current_value, new_value):
    """Reducer function that allows overriding values in state."""
    if isinstance(new_value, dict) and new_value.get("type") == "override":
        return new_value.get("value", new_value)
    else:
        return operator.add(current_value, new_value)
    
def merge_actions(current_value, new_value):
    """Reducer that adds actions not recorded yet, so passing them between graphs never repeats one."""
    current_value = current_value or []
    known_ids = {action["id"] for action in current_value}
    return current_value + [action for action in new_value or [] if action["id"] not in known_ids]

class AgentInputState(MessagesState):
    """InputState is only 'messages'."""

class AgentState(MessagesState):
    """Main agent state containing messages and research data."""
    
    supervisor_messages: Annotated[list[MessageLikeRepresentation], override_reducer]
    research_brief: Optional[str]
    raw_notes: Annotated[list[str], override_reducer] = []
    notes: Annotated[list[str], override_reducer] = []
    final_report: str
    asked_clarification: bool
    conversation: str
    actions_taken: Annotated[list[dict], merge_actions]

class SupervisorState(TypedDict):
    """State for the supervisor that manages research tasks."""
    
    supervisor_messages: Annotated[list[MessageLikeRepresentation], override_reducer]
    research_brief: str
    notes: Annotated[list[str], override_reducer] = []
    research_iterations: int = 0
    raw_notes: Annotated[list[str], override_reducer] = []
    conversation: str
    actions_taken: Annotated[list[dict], merge_actions]

class ResearcherState(TypedDict):
    """State for individual researchers conducting research."""
    
    researcher_messages: Annotated[list[MessageLikeRepresentation], operator.add]
    tool_call_iterations: int = 0
    research_topic: str
    compressed_research: str
    raw_notes: Annotated[list[str], override_reducer] = []
    conversation: str
    actions_taken: Annotated[list[dict], merge_actions]

class ResearcherOutputState(BaseModel):
    """Output state from individual researchers."""
    
    compressed_research: str
    raw_notes: Annotated[list[str], override_reducer] = []
    actions_taken: Annotated[list[dict], merge_actions] = []
