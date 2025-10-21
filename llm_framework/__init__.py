"""
LLM Framework for Chatbot Testing

This package provides LLM-driven testing capabilities for chatbot automation,
replacing Excel-based test data with intelligent conversation generation and JSON results.
"""

from .prompt_manager import PromptManager
from .conversation_manager import ConversationManager
from .result_manager import ResultManager
from .decision_engine import DecisionEngine

# Version info
__version__ = "2.0.0"
__author__ = "Chatbot Testing Framework"

# Make key classes easily importable
__all__ = [
    "PromptManager",
    "ConversationManager", 
    "ResultManager",
    "DecisionEngine"
]