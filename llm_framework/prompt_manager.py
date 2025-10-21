"""
Prompt Management System for LLM-driven Chatbot Testing

This module handles loading and managing prompts for the LLM testing framework,
including root context, workflow scenarios, and validation criteria.
"""

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

class PromptManager:
    """Manages loading and organizing prompts for LLM-driven testing"""
    
    def __init__(self, prompts_dir: str = "prompts"):
        self.prompts_dir = Path(prompts_dir)
        self.root_context = {}
        self.workflows = {}
        self.validation_criteria = {}
        
        self._load_all_prompts()
    
    def _load_all_prompts(self):
        """Load all prompts from the prompts directory"""
        try:
            self._load_root_context()
            self._load_workflows()
            self._load_validation_criteria()
            logger.info("All prompts loaded successfully")
        except Exception as e:
            logger.error(f"Error loading prompts: {e}")
            raise
    
    def _load_root_context(self):
        """Load root context files that describe the chatbot"""
        context_dir = self.prompts_dir / "root_context"
        if not context_dir.exists():
            logger.warning(f"Root context directory not found: {context_dir}")
            return
        
        for file_path in context_dir.glob("*.txt"):
            key = file_path.stem
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.root_context[key] = f.read().strip()
                logger.debug(f"Loaded root context: {key}")
            except Exception as e:
                logger.error(f"Error loading root context {key}: {e}")
    
    def _load_workflows(self):
        """Load workflow scenario files"""
        workflows_dir = self.prompts_dir / "workflows"
        if not workflows_dir.exists():
            logger.warning(f"Workflows directory not found: {workflows_dir}")
            return
        
        for file_path in workflows_dir.glob("*.txt"):
            workflow_name = file_path.stem
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.workflows[workflow_name] = f.read().strip()
                logger.debug(f"Loaded workflow: {workflow_name}")
            except Exception as e:
                logger.error(f"Error loading workflow {workflow_name}: {e}")
    
    def _load_validation_criteria(self):
        """Load validation criteria and patterns"""
        validation_dir = self.prompts_dir / "validation"
        if not validation_dir.exists():
            logger.warning(f"Validation directory not found: {validation_dir}")
            return
        
        for file_path in validation_dir.glob("*.txt"):
            criteria_name = file_path.stem
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.validation_criteria[criteria_name] = f.read().strip()
                logger.debug(f"Loaded validation criteria: {criteria_name}")
            except Exception as e:
                logger.error(f"Error loading validation criteria {criteria_name}: {e}")
    
    def get_root_context(self) -> str:
        """Get combined root context describing the chatbot"""
        context_parts = []
        
        if "chatbot_description" in self.root_context:
            context_parts.append("CHATBOT DESCRIPTION:")
            context_parts.append(self.root_context["chatbot_description"])
            context_parts.append("")
        
        if "capabilities" in self.root_context:
            context_parts.append("CAPABILITIES:")
            context_parts.append(self.root_context["capabilities"])
            context_parts.append("")
        
        if "interaction_patterns" in self.root_context:
            context_parts.append("INTERACTION PATTERNS:")
            context_parts.append(self.root_context["interaction_patterns"])
            context_parts.append("")
        
        return "\n".join(context_parts)
    
    def get_workflow_prompt(self, workflow_name: str) -> Optional[str]:
        """Get specific workflow prompt by name"""
        return self.workflows.get(workflow_name)
    
    def get_available_workflows(self) -> List[str]:
        """Get list of available workflow names"""
        return list(self.workflows.keys())
    
    def get_validation_criteria(self, criteria_name: str = "response_criteria") -> Optional[str]:
        """Get validation criteria for response evaluation"""
        return self.validation_criteria.get(criteria_name)
    
    def create_conversation_context_prompt(self, workflow_name: str, 
                                         conversation_history: List[Dict],
                                         current_state: str = "") -> str:
        """
        Create a comprehensive context prompt for the LLM including:
        - Root context about the chatbot
        - Current workflow being tested
        - Conversation history
        - Current state/phase
        """
        prompt_parts = []
        
        # Add root context
        prompt_parts.append("=== CHATBOT CONTEXT ===")
        prompt_parts.append(self.get_root_context())
        
        # Add workflow context
        workflow_prompt = self.get_workflow_prompt(workflow_name)
        if workflow_prompt:
            prompt_parts.append("=== CURRENT WORKFLOW BEING TESTED ===")
            prompt_parts.append(workflow_prompt)
            prompt_parts.append("")
        
        # Add conversation history
        if conversation_history:
            prompt_parts.append("=== CONVERSATION HISTORY ===")
            for i, exchange in enumerate(conversation_history, 1):
                prompt_parts.append(f"Turn {i}:")
                prompt_parts.append(f"User: {exchange.get('user', '')}")
                prompt_parts.append(f"Chatbot: {exchange.get('chatbot', '')}")
                if exchange.get('validation'):
                    prompt_parts.append(f"Validation: {exchange['validation']}")
                prompt_parts.append("")
        
        # Add current state if provided
        if current_state:
            prompt_parts.append("=== CURRENT STATE ===")
            prompt_parts.append(current_state)
            prompt_parts.append("")
        
        return "\n".join(prompt_parts)
