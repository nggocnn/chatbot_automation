"""
LLM Decision Engine for Seat Booking Chatbot Testing
"""

import json
import logging
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from openai import OpenAI
from pydantic import BaseModel, Field

from .seat_booking_models import BookingPhase, BookingRequest, ConversationContext
from .language_utils import LanguageProcessor, PromptBuilder

logger = logging.getLogger(__name__)

@dataclass
class ConversationState:
    """Conversation state with seat booking context"""
    workflow_name: str
    turn_count: int
    current_phase: str
    completed_objectives: List[str]
    pending_objectives: List[str]
    conversation_history: List[Dict]
    context: Optional[ConversationContext] = None
    booking_phase: BookingPhase = BookingPhase.GREETING
    booking_request: Optional[BookingRequest] = None

    def __post_init__(self):
        if self.context is None:
            self.context = ConversationContext()
        if self.booking_request is None:
            self.booking_request = BookingRequest()

class NextActionDecision(BaseModel):
    """Structured output for LLM decisions"""
    action_type: str
    message: Optional[str] = None
    reasoning: str
    confidence: float
    completed_objective: Optional[str] = None
    detected_intent: Optional[str] = None
    information_extracted: Dict[str, str] = Field(default_factory=dict)
    booking_phase_transition: Optional[str] = None

class ResponseValidation(BaseModel):
    """Structured output for response validation"""
    result: str
    score: float
    reasoning: str
    missing_elements: List[str] = Field(default_factory=list)
    good_elements: List[str] = Field(default_factory=list)
    next_action_suggestion: str = ""

class DecisionEngine:
    """Main LLM Decision Engine for chatbot testing"""
    
    def __init__(self, model_name: str = None, api_key: str = None, 
                 temperature: float = 0.7, max_expected_length: int = 500):
        """Initialize with custom OpenAI configuration"""
        
        # Get configuration from environment
        self.model_name = model_name or os.getenv("OPENAI_LLM_MODEL", "GPT-4o-mini")
        self.api_key = api_key or os.getenv("OPENAI_LLM_API_KEY")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.temperature = temperature
        self.max_expected_length = max_expected_length
        
        if not self.api_key:
            raise ValueError("OPENAI_LLM_API_KEY not found in environment variables")
        
        # Initialize OpenAI client
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        
        logger.info(f"Decision Engine initialized")
    
    def _call_openai(self, messages: List[Dict], system_prompt: str = None) -> str:
        """Make a call to OpenAI API with proper role configuration"""
        
        # Prepare messages with proper roles
        formatted_messages = []
        
        # Add system prompt if provided
        if system_prompt:
            formatted_messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Add conversation messages with proper role handling
        for msg in messages:
            if isinstance(msg, dict):
                # Validate and ensure proper role
                if "role" not in msg:
                    msg["role"] = "user"  # Default to user if no role specified
                
                # Ensure role is valid OpenAI role
                valid_roles = {"system", "user", "assistant"}
                if msg["role"] not in valid_roles:
                    logger.warning(f"Invalid role '{msg['role']}' changed to 'user'")
                    msg["role"] = "user"
                
                formatted_messages.append(msg)
            else:
                # String message defaults to user role
                formatted_messages.append({
                    "role": "user",
                    "content": str(msg)
                })

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=formatted_messages,
                temperature=self.temperature,
                max_tokens=1000,
                response_format={"type": "json_object"}
            )
            
            response_content = response.choices[0].message.content
            if not response_content or not response_content.strip():
                raise ValueError("Empty response from OpenAI API")
            
            return response_content
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            logger.error(f"Exception details: {str(e)}")
            raise
    
    def decide_next_action(self, context_prompt: str, conversation_state: ConversationState) -> 'NextActionDecision':
        """Enhanced decision making with seat booking context understanding"""
        
        system_prompt = self._get_enhanced_decision_system_prompt()
        
        # Analyze context
        context = conversation_state.context
        booking_request = conversation_state.booking_request
        
        # Build enhanced conversation context
        conversation_context = self._build_conversation_context(conversation_state)
        
        # Get booking completion status
        completion_status = booking_request.get_completion_status()
        summary = booking_request.get_summary()
        
        user_message = f"""{context_prompt}

=== SEAT BOOKING CONTEXT ===
Workflow: {conversation_state.workflow_name}
Current Phase: {context.current_phase.value}
Booking Type: {context.workflow_type.value}

=== BOOKING REQUEST STATUS ===
{summary}
Completion: {completion_status['completion_percentage']:.1%} ({completion_status['collected_count']}/{completion_status['required_count']})
Missing Information: {completion_status['missing_fields']}
Detected Intents: {list(context.detected_intents)}

=== CONVERSATION ANALYSIS ===
Turn Count: {conversation_state.turn_count}
Consecutive Clarifications: {context.consecutive_clarifications}
Patterns Used: {context.language_patterns_used[-3:] if context.language_patterns_used else []}

{conversation_context}

=== DECISION INSTRUCTIONS ===
You are a USER testing a seat booking chatbot. Generate SHORT, NATURAL Vietnamese responses.

IMPORTANT: Keep messages under 20 words. Be direct and realistic like a real user.

ANALYZE THE SITUATION:
1. What information has been collected so far?
2. What is the bot's last response asking for?
3. What should the user provide next to progress the booking?
4. Is the conversation stuck or progressing naturally?

VIETNAMESE BOOKING WORKFLOW:
- Greeting → Intent → Account → Seat → Dates → Confirmation → Execution → Completion
- Required info: account (EMP001), seatcode (A2-001), start_date, end_date
- User types: PM/admin (can book), employees (can search only)

GENERATE NEXT ACTION:
- If missing required info: provide realistic Vietnamese data
- If bot asks for clarification: respond appropriately in Vietnamese  
- If ready to confirm: agree to proceed
- If workflow complete: complete_workflow

VIETNAMESE RESPONSE PATTERNS (keep SHORT):
- Provide account: "Tài khoản của tôi là EMP001"
- Provide seat: "Tôi muốn đặt ghế A2-001"
- Provide dates: "Từ ngày 25/10/2025 đến 30/10/2025"
- Confirm: "Đúng rồi, xác nhận đặt chỗ"
- Simple yes: "Có"
- Simple no: "Không"

=== AVAILABLE PHASE TRANSITIONS ===
Valid booking_phase_transition values:
- "intent" or "intent_id" → INTENT_IDENTIFICATION
- "account" or "account_collection" → ACCOUNT_COLLECTION  
- "seat" or "seat_selection" → SEAT_SELECTION
- "dates" or "date_collection" → DATE_COLLECTION
- "confirmation" → INFORMATION_CONFIRMATION
- "execution" → BOOKING_EXECUTION
- "completion" → COMPLETION

Respond in JSON format:
{{
    "action_type": "send_message|complete_workflow|fail_test",
    "message": "SHORT Vietnamese response (under 20 words)",
    "reasoning": "brief explanation of why this response makes sense",
    "confidence": 0.8,
    "completed_objective": "objective completed if any",
    "detected_intent": "intent detected in conversation",
    "information_extracted": {{"field": "value"}},
    "booking_phase_transition": "next phase in booking workflow (use exact values from list above)"
}}"""

        try:
            # Create properly formatted messages for decision making
            # Create properly formatted messages for decision making
            messages = PromptBuilder.create_chat_messages(
                system_prompt=system_prompt,
                user_content=user_message,
                conversation_history=conversation_state.conversation_history[-3:] if conversation_state.conversation_history else None
            )
            response = self._call_openai(messages, system_prompt=None)  # System prompt already in messages
            
            # Clean the response
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Validate JSON before parsing
            if not response_text:
                logger.error("Empty response text after cleaning")
                raise ValueError("Empty JSON response")
            
            logger.info(f"Response: {response_text}")
            
            # Parse JSON response with detailed error handling
            try:
                result_dict = json.loads(response_text)
            except json.JSONDecodeError as json_err:
                logger.error(f"JSON parsing failed: {json_err}")
                logger.error(f"Response text that failed: '{response_text}'")
                logger.error(f"Response length: {len(response_text)}")
                logger.error(f"First 100 chars: '{response_text}'")
                raise ValueError(f"Invalid JSON in LLM response: {json_err}")
            
            # Update context based on decision
            decision = NextActionDecision(**result_dict)
            self._update_context(decision, conversation_state)
            
            return decision
                
        except Exception as e:
            logger.error(f"Error in enhanced decide_next_action: {e}")
            logger.error(f"Raw response was: {response if 'response' in locals() else 'No response'}")
            
            # Intelligent fallback based on current phase
            logger.warning(f"Fallback: Creating fallback decision due to error in LLM response")
            return self._create_fallback_decision(conversation_state)
    
    def validate_response(self, context_prompt: str, user_message: str, 
                         chatbot_response: str, validation_criteria: str) -> 'ResponseValidation':
        """Enhanced validation with seat booking domain knowledge"""
        
        system_prompt = self._get_validation_system_prompt()
        
        # Analyze response patterns
        analysis = LanguageProcessor.analyze_response_quality(chatbot_response)
        
        user_prompt = f"""{context_prompt}

=== VIETNAMESE SEAT BOOKING VALIDATION ===
{validation_criteria}

=== INTERACTION TO EVALUATE ===
User Message: {user_message}
Chatbot Response: {chatbot_response}

=== VIETNAMESE RESPONSE ANALYSIS ===
Language Used: {analysis['language']}
Politeness Level: {analysis['politeness']}
Information Requests: {analysis['info_requests']}
Domain Knowledge: {analysis['domain_knowledge']}
Response Completeness: {analysis['completeness']}

=== SEAT BOOKING VALIDATION CRITERIA ===
- VIETNAMESE LANGUAGE: Response must be in Vietnamese with proper grammar
- BOOKING CONTEXT: Must understand seat booking domain (accounts, seats, dates)
- INFORMATION COLLECTION: Should ask for missing required information systematically
- PROFESSIONAL TONE: Appropriate for office/workplace communication
- PROGRESS TRACKING: Should advance the booking workflow appropriately
- ERROR HANDLING: Handle invalid inputs gracefully in Vietnamese

=== YOUR VALIDATION TASK ===
Evaluate how well the chatbot response supports Vietnamese seat booking workflow.

Respond in JSON format:
{{
    "result": "pass|fail|partial|needs_followup",
    "score": 0.85,
    "reasoning": "detailed Vietnamese seat booking validation",
    "missing_elements": ["what was missing for seat booking"],
    "good_elements": ["what was good about Vietnamese response"],
    "next_action_suggestion": "what user should do next in Vietnamese"
}}"""

        try:
            # Create properly formatted validation messages
            messages = PromptBuilder.create_validation_messages(
                system_prompt=system_prompt,
                context=context_prompt,
                user_msg=user_message,
                chatbot_response=chatbot_response
            )
            response = self._call_openai(messages, system_prompt=None)  # System prompt already in messages
            
            # Clean and validate response
            response_text = response.strip()
            if not response_text:
                logger.error("Empty validation response")
                raise ValueError("Empty validation response")
            
            # Clean markdown formatting if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse JSON response with error handling
            try:
                result_dict = json.loads(response_text)
            except json.JSONDecodeError as json_err:
                logger.error(f"Validation JSON parsing failed: {json_err}")
                logger.error(f"Response: '{response_text}'")
                raise ValueError(f"Invalid JSON in validation response: {json_err}")
            
            validation = ResponseValidation(**result_dict)
            
            # Enhance with language-specific scoring
            language_score = LanguageProcessor.calculate_language_score(chatbot_response, user_message)
            validation.score = (validation.score + language_score) / 2
            
            return validation
                
        except Exception as e:
            logger.error(f"Error in enhanced validate_response: {e}")
            logger.warning(f"Fallback: Creating fallback validation due to error in LLM response")
            return self._create_fallback_validation(chatbot_response, user_message)
    
    def generate_expected_response(self, context_prompt: str, user_message: str, 
                                 workflow_phase: str, completed_objectives: List[str]) -> str:
        """Generate what an ideal chatbot response should be"""
        
        system_prompt = self._get_expected_response_system_prompt()
        
        user_prompt = f"""{context_prompt}

=== CURRENT SITUATION ===
User Message: {user_message}
Workflow Phase: {workflow_phase}
Completed Objectives: {completed_objectives}

=== YOUR TASK ===
Generate what an IDEAL chatbot response should be. Keep it under {self.max_expected_length} characters.

Respond in JSON format:
{{
    "expected_response": "what the ideal response should be",
    "key_elements": ["essential elements that should be present"],
    "tone": "professional, friendly, helpful",
    "max_length": {self.max_expected_length},
    "alternative_responses": ["other acceptable variations"]
}}"""

        try:
            # Create simple message for expected response generation
            messages = [{
                "role": "system",
                "content": system_prompt
            }, {
                "role": "user", 
                "content": user_prompt
            }]
            response = self._call_openai(messages, system_prompt=None)  # System prompt already in messages
            
            # Clean and validate response
            response_text = response.strip()
            if not response_text:
                logger.error("Empty expected response")
                raise ValueError("Empty expected response")
            
            # Clean markdown formatting if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse JSON response with error handling
            try:
                result_dict = json.loads(response_text)
            except json.JSONDecodeError as json_err:
                logger.error(f"Expected response JSON parsing failed: {json_err}")
                logger.error(f"Response: '{response_text}'")
                raise ValueError(f"Invalid JSON in expected response: {json_err}")
            
            expected_text = result_dict.get("expected_response", "")
            
            # Truncate if too long
            if len(expected_text) > self.max_expected_length:
                expected_text = expected_text[:self.max_expected_length]
            
            return expected_text
            
        except Exception as e:
            logger.error(f"Error generating expected response: {e}")
            return f"A helpful response addressing: {user_message}"
    
    def decide_next_action_with_expected(self, context_prompt: str, conversation_state: ConversationState) -> Tuple['NextActionDecision', str]:
        """Decide next action and generate expected response"""
        
        # Get the next action decision
        decision = self.decide_next_action(context_prompt, conversation_state)
        
        # Generate expected response for this action
        expected_response = ""
        if hasattr(decision, 'action_type') and decision.action_type == "send_message" and hasattr(decision, 'message') and decision.message:
            expected_response = self.generate_expected_response(
                context_prompt=context_prompt,
                user_message=decision.message,
                workflow_phase=conversation_state.current_phase,
                completed_objectives=conversation_state.completed_objectives
            )
        
        return decision, expected_response
    
    def validate_with_expected_comparison(self, context_prompt: str, user_message: str,
                                        chatbot_response: str, expected_response: str,
                                        validation_criteria: str) -> 'ResponseValidation':
        """Enhanced validation comparing actual vs expected responses"""
        
        system_prompt = self._get_validation_system_prompt()
        
        user_prompt = f"""{context_prompt}

=== VALIDATION CRITERIA ===
{validation_criteria}

=== INTERACTION TO EVALUATE ===
User Message: {user_message}
Actual Chatbot Response: {chatbot_response}
Expected Response: {expected_response}

=== YOUR TASK ===
Compare the actual response to the expected response and evaluate quality.

Respond in JSON format:
{{
    "result": "pass|fail|partial|needs_followup",
    "score": 0.85,
    "reasoning": "detailed comparison and evaluation",
    "missing_elements": ["what was missing compared to expected"],
    "good_elements": ["what was good about the actual response"],
    "next_action_suggestion": "suggested next action"
}}"""

        try:
            # Create properly formatted comparison validation messages
            messages = PromptBuilder.create_validation_messages(
                system_prompt=system_prompt,
                context=context_prompt,
                user_msg=user_message,
                chatbot_response=chatbot_response,
                expected_response=expected_response
            )
            response = self._call_openai(messages, system_prompt=None)  # System prompt already in messages
            
            # Clean and validate response
            response_text = response.strip()
            if not response_text:
                logger.error("Empty comparison validation response")
                raise ValueError("Empty comparison validation response")
            
            # Clean markdown formatting if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()
            
            # Parse JSON response with error handling
            try:
                result_dict = json.loads(response_text)
            except json.JSONDecodeError as json_err:
                logger.error(f"Comparison validation JSON parsing failed: {json_err}")
                logger.error(f"Response: '{response_text}'")
                raise ValueError(f"Invalid JSON in comparison validation: {json_err}")
            
            validation = ResponseValidation(**result_dict)
            
            # Enhance reasoning with expected comparison
            validation.reasoning += f"\n\nExpected vs Actual: "
            if validation.score >= 0.8:
                validation.reasoning += "Response meets or exceeds expectations."
            elif validation.score >= 0.6:
                validation.reasoning += "Response partially meets expectations."
            else:
                validation.reasoning += "Response significantly differs from expectations."
            
            return validation
            
        except Exception as e:
            logger.error(f"Error in enhanced validation: {e}")
            return self.validate_response(context_prompt, user_message, chatbot_response, validation_criteria)
    
    def _get_enhanced_decision_system_prompt(self) -> str:
        """Enhanced system prompt for seat booking decision making"""
        base_context = PromptBuilder.get_base_context()
        
        return f"""{base_context}

=== YOUR ROLE AS USER (NOT CHATBOT) ===
You are a PM/Admin USER testing the Vietnamese seat booking CHATBOT.
You are the HUMAN USER, not the chatbot.
Generate what the USER should say to the CHATBOT.

=== USER DECISION MAKING INSTRUCTIONS ===
ANALYZE THE CHATBOT'S RESPONSE:
1. What is the chatbot asking for?
2. What information should you (the PM/Admin user) provide next?
3. What would a real PM/Admin say in Vietnamese?
4. Is the chatbot helping you progress the booking?

GENERATE USER MESSAGES (NOT CHATBOT RESPONSES):
- Provide realistic Vietnamese employee booking requests
- Answer chatbot's questions with appropriate Vietnamese data
- Act like a real PM/Admin booking seats for team members
- Use natural Vietnamese business communication

REALISTIC USER SCENARIOS:
- Start: "Xin chào, tôi cần đặt chỗ cho nhân viên EMP001"
- Provide info: "Tài khoản là EMP001, ghế A2-001"
- Confirm: "Đúng rồi, xác nhận đặt chỗ"

REMEMBER: You are the USER talking TO the chatbot, not the chatbot talking to users.
Generate all USER messages in professional Vietnamese as used by FPT Software PM/Admin employees."""

    def _build_conversation_context(self, conversation_state: ConversationState) -> str:
        """Build detailed conversation context"""
        context_parts = []
        
        if conversation_state.conversation_history:
            context_parts.append("=== RECENT CONVERSATION ===")
            # Show last 3 turns for context
            for turn in conversation_state.conversation_history[-3:]:
                context_parts.append(f"Turn {turn.get('turn_number', 0)}:")
                context_parts.append(f"User: {turn.get('user_message', 'N/A')}")
                context_parts.append(f"Bot: {turn.get('chatbot_response', 'N/A')}")
                if 'validation_result' in turn:
                    val = turn['validation_result']
                    context_parts.append(f"Quality: {val.get('result', 'N/A')} ({val.get('score', 0.0):.2f})")
                context_parts.append("")
        
        return "\n".join(context_parts)
    
    def _update_context(self, decision: NextActionDecision, conversation_state: ConversationState):
        """Update context based on LLM decision"""
        context = conversation_state.context
        booking_request = conversation_state.booking_request
        
        # Update detected intents
        if hasattr(decision, 'detected_intent') and decision.detected_intent:
            context.detected_intents.add(decision.detected_intent)
        
        # Update information extraction
        if hasattr(decision, 'information_extracted') and decision.information_extracted:
            for field, value in decision.information_extracted.items():
                if booking_request.update_field(field, value):
                    logger.info(f"Updated {field}: {value}")
        
        # Update patterns
        if hasattr(decision, 'language_patterns') and decision.language_patterns:
            context.language_patterns_used.extend(decision.language_patterns)
        
        # Update booking phase
        if hasattr(decision, 'booking_phase_transition') and decision.booking_phase_transition:
            # Support common phase names and variations
            phase_mapping = {
                "intent": BookingPhase.INTENT_IDENTIFICATION,
                "account": BookingPhase.ACCOUNT_COLLECTION,
                "seat": BookingPhase.SEAT_SELECTION,
                "dates": BookingPhase.DATE_COLLECTION,
                "confirmation": BookingPhase.INFORMATION_CONFIRMATION,
                "execution": BookingPhase.BOOKING_EXECUTION,
                "completion": BookingPhase.COMPLETION,
                # Add flexible mappings
                "intent_id": BookingPhase.INTENT_IDENTIFICATION,
                "account_collection": BookingPhase.ACCOUNT_COLLECTION,
                "seat_selection": BookingPhase.SEAT_SELECTION,
                "date_collection": BookingPhase.DATE_COLLECTION,
                "dates_collection": BookingPhase.DATE_COLLECTION,
                "search_available_seats": BookingPhase.SEAT_SELECTION,
            }
            
            phase_key = decision.booking_phase_transition.lower().strip()
            if phase_key in phase_mapping:
                new_phase = phase_mapping[phase_key]
                context.current_phase = new_phase
                conversation_state.booking_phase = new_phase
                logger.info(f"Phase transition: {new_phase.value}")
            else:
                logger.warning(f"Invalid phase transition: {decision.booking_phase_transition}")
    
    def _create_fallback_decision(self, conversation_state: ConversationState) -> NextActionDecision:
        """Create intelligent fallback decision based on booking context"""
        logger.warning("Fallback: Creating intelligent fallback decision due to LLM decision parsing failure")
        context = conversation_state.context
        booking_request = conversation_state.booking_request
        
        # Determine what information is missing
        completion_status = booking_request.get_completion_status()
        
        if not booking_request.account_name:
            message = "Tài khoản của tôi là EMP001."
            intent = "provide_account"
            extracted = {"account_name": "EMP001"}
        elif not booking_request.seat_code:
            message = "Tôi muốn đặt chỗ ngồi A2-001."
            intent = "provide_seat"
            extracted = {"seat_code": "A2-001"}
        elif not booking_request.start_date:
            message = "Từ ngày 25/10/2025."
            intent = "provide_date"
            extracted = {"start_date": "25/10/2025"}
        elif not booking_request.end_date:
            message = "Đến ngày 30/10/2025."
            intent = "provide_date"
            extracted = {"end_date": "30/10/2025"}
        else:
            message = "Xin chào, tôi cần đặt chỗ ngồi cho nhân viên."
            intent = "book_seat"
            extracted = {}
        
        # Create fallback decision with proper structure
        class FallbackDecision:
            def __init__(self):
                self.action_type = "send_message"
                self.message = message
                self.reasoning = f"Fallback: Providing missing {intent} information"
                self.confidence = 0.3
                self.phase_update = None
                self.completed_objective = None
                self.detected_intent = intent
                self.information_extracted = extracted
                self.booking_phase_transition = None
                self.language_patterns = ["fallback_pattern"]
                self.validation_suggestions = ["Check if bot understood the information"]
        
        return FallbackDecision()

    def _get_validation_system_prompt(self) -> str:
        """Enhanced validation system prompt for seat booking"""
        json_format = PromptBuilder.get_json_format_instructions()
        
        return f"""You are an expert QA analyst evaluating CHATBOT responses for seat booking.

=== CONTEXT ===
You are evaluating a Vietnamese seat booking chatbot for FPT Software employees.
Users are PM/Admin booking seats for their team members.
You are analyzing the CHATBOT's responses (not user messages).

=== CHATBOT VALIDATION CRITERIA ===
QUALITY INDICATORS (Good Chatbot Response):
- Responds in fluent Vietnamese with proper grammar
- Welcomes PM/Admin users appropriately  
- Asks for specific required information systematically
- Provides clear guidance on next steps in Vietnamese
- Uses appropriate business Vietnamese customer service tone
- Shows understanding of employee seat booking workflow
- Recognizes user's authority to book seats for team members

FAILURE PATTERNS (Poor Chatbot Response):
- Responds in wrong language (not Vietnamese)
- Doesn't understand PM/Admin can book for employees
- Asks for irrelevant information
- Provides confusing or unclear guidance in Vietnamese
- Uses inappropriate tone for Vietnamese business context
- Shows no understanding of seat booking process
- Blocks legitimate booking requests

=== EVALUATION FOCUS ===
Evaluate how well the CHATBOT serves Vietnamese PM/Admin users who need to book seats for their employees.

{json_format}"""


    
    def _create_fallback_validation(self, chatbot_response: str, user_message: str) -> ResponseValidation:
        """Create fallback validation for responses"""
        logger.warning("Fallback: Creating fallback response validation due to LLM validation failure")
        language_score = LanguageProcessor.calculate_language_score(chatbot_response, user_message)
        
        if language_score >= 0.7:
            result = "pass"
            reasoning = "Fallback validation: Response appears to be good Vietnamese"
        elif language_score >= 0.4:
            result = "partial"
            reasoning = "Fallback validation: Response has some elements"
        else:
            result = "fail"
            reasoning = "Fallback validation: Response lacks or domain knowledge"
        
        class FallbackValidation:
            def __init__(self):
                self.result = result
                self.score = language_score
                self.reasoning = reasoning
                self.missing_elements = ["Detailed validation unavailable due to error"]
                self.good_elements = ["Basic pattern analysis completed"]
                self.next_action_suggestion = "Continue conversation in Vietnamese"
        
        return FallbackValidation()

    def _get_expected_response_system_prompt(self) -> str:
        """System prompt for expected response generation"""
        return """You are an expert Vietnamese chatbot analyst. Generate what an IDEAL CHATBOT response should be.

=== CONTEXT ===
You are evaluating a Vietnamese seat booking chatbot for FPT Software employees.
The CHATBOT should help PM/Admin users book seats for their team members.

=== EXPECTED CHATBOT BEHAVIOR ===
The chatbot should:
- Greet users professionally in Vietnamese
- Understand that PM/Admin users can book seats for employees
- Ask for required information systematically: tài khoản nhân viên, mã ghế, thời gian đặt chỗ
- Provide helpful guidance in Vietnamese business language
- Confirm bookings clearly
- Handle errors gracefully

=== YOUR TASK ===
Generate what the CHATBOT should respond with (not what the user should say).

IMPORTANT: Generate CHATBOT responses in Vietnamese that:
- Welcome PM/Admin users appropriately
- Ask for missing booking information step-by-step
- Use professional Vietnamese customer service language
- Guide users through the booking process

You must respond with valid JSON containing these fields:
- expected_response: ideal Vietnamese CHATBOT response text
- key_elements: array of essential elements the chatbot should include
- tone: expected tone description
- max_length: maximum reasonable length
- alternative_responses: array of alternative valid chatbot responses"""

    def test_connection(self) -> bool:
        """Test the OpenAI connection and configuration"""
        try:
            # Create simple test message with proper role
            messages = [{
                "role": "user", 
                "content": "Hello, please respond with 'Connection successful'"
            }]
            response = self._call_openai(messages, system_prompt=None)
            logger.info(f"OpenAI connection test successful: {response}")
            return True
        except Exception as e:
            logger.error(f"OpenAI connection test failed: {e}")
            return False
