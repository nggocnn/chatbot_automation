"""
Enhanced Conversation Manager for Seat Booking Chatbot Testing

This module manages conversation state, tracks seat booking objectives,
and orchestrates intelligent interaction between the LLM decision engine and 
the seat booking chatbot.
"""

import json
import logging
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Dict, List, Optional

from .decision_engine import ConversationState
from .prompt_manager import PromptManager
from .seat_booking_models import BookingPhase, BookingRequest, ConversationContext, WorkflowType

logger = logging.getLogger(__name__)

@dataclass
class TestExecution:
    """Enhanced test execution session for seat booking"""
    session_id: str
    workflow_name: str
    start_time: datetime
    end_time: Optional[datetime] = None
    status: str = "running"  # running, completed, failed, cancelled
    total_turns: int = 0
    passed_validations: int = 0
    failed_validations: int = 0
    objectives_completed: List[str] = None
    objectives_failed: List[str] = None
    conversation_log: List[Dict] = None
    
    # Seat booking specific tracking
    booking_completion_percentage: float = 0.0
    language_patterns_detected: List[str] = None
    information_extraction_success: Dict[str, bool] = None
    phase_transitions: List[str] = None
    
    def __post_init__(self):
        if self.objectives_completed is None:
            self.objectives_completed = []
        if self.objectives_failed is None:
            self.objectives_failed = []
        if self.conversation_log is None:
            self.conversation_log = []
        if self.language_patterns_detected is None:
            self.language_patterns_detected = []
        if self.information_extraction_success is None:
            self.information_extraction_success = {}
        if self.phase_transitions is None:
            self.phase_transitions = []

class ConversationManager:
    """Enhanced conversation manager for seat booking chatbot testing"""
    
    def __init__(self, prompt_manager: PromptManager):
        self.prompt_manager = prompt_manager
        self.active_sessions: Dict[str, TestExecution] = {}
        self.conversation_states: Dict[str, ConversationState] = {}
        
        logger.info("Conversation Manager initialized for seat booking")
    
    def start_workflow_test(self, workflow_name: str) -> str:
        """Start a new seat booking workflow test session"""
        if workflow_name not in self.prompt_manager.get_available_workflows():
            raise ValueError(f"Unknown workflow: {workflow_name}")
        
        session_id = str(uuid.uuid4())
        
        # Determine workflow type
        workflow_type = self._determine_workflow_type(workflow_name)
        
        # Create enhanced test execution record
        test_execution = TestExecution(
            session_id=session_id,
            workflow_name=workflow_name,
            start_time=datetime.now()
        )
        
        # Initialize enhanced conversation state with context
        context = ConversationContext(
            workflow_type=workflow_type,
            current_phase=BookingPhase.GREETING
        )
        
        conversation_state = ConversationState(
            workflow_name=workflow_name,
            turn_count=0,
            current_phase="greeting",
            completed_objectives=[],
            pending_objectives=self._extract_workflow_objectives(workflow_name),
            conversation_history=[],
            context=context,
            booking_request=BookingRequest()
        )
        
        self.active_sessions[session_id] = test_execution
        self.conversation_states[session_id] = conversation_state
        
        logger.info(f"Started workflow test: {workflow_name} (session: {session_id})")
        return session_id
    
    def _determine_workflow_type(self, workflow_name: str) -> WorkflowType:
        """Determine the workflow type from the workflow name"""
        if 'booking' in workflow_name.lower() or 'book' in workflow_name.lower():
            return WorkflowType.BOOK_SEAT
        elif 'search' in workflow_name.lower() or 'available' in workflow_name.lower():
            return WorkflowType.SEARCH_AVAILABLE
        elif 'return' in workflow_name.lower() or 'trả' in workflow_name.lower():
            return WorkflowType.RETURN_SEAT
        else:
            logger.warning(f"Fallback: Unknown workflow type for '{workflow_name}', defaulting to BOOK_SEAT")
            return WorkflowType.BOOK_SEAT  # Default
    
    def _extract_workflow_objectives(self, workflow_name: str) -> List[str]:
        """Extract specific objectives from workflow prompt"""
        workflow_prompt = self.prompt_manager.get_workflow_prompt(workflow_name)
        if not workflow_prompt:
            logger.warning(f"Fallback: No workflow prompt found for '{workflow_name}', using default objectives")
            return self._get_default_objectives(workflow_name)
        
        objectives = []
        lines = workflow_prompt.split('\n')
        
        # Look for workflow phases and objectives
        objectives = []
        current_section = ""
        
        for line in lines:
            line = line.strip()
            
            # Identify sections
            if "GIAI ĐOẠN" in line.upper():
                current_section = line
            elif "MÔ TẢ:" in line.upper() or "MỤC TIÊU:" in line.upper():
                if current_section:
                    # Extract the objective from the section
                    section_name = current_section.replace("GIAI ĐOẠN", "").replace(":", "").strip()
                    if section_name and len(section_name) > 5:
                        objectives.append(section_name)
            
            # Look for numbered or bulleted objectives
            if line and (line[0].isdigit() or line.startswith('-') or line.startswith('•')):
                objective = line
                for prefix in ['1. ', '2. ', '3. ', '4. ', '5. ', '6. ', '7. ', '8. ', '9. ', '10. ', 
                             '- ', '• ', 'GIAI ĐOẠN ']:
                    if objective.upper().startswith(prefix.upper()):
                        objective = objective[len(prefix):].strip()
                        break
                
                if objective and len(objective) > 10:
                    objectives.append(objective)
        
        # If we found objectives, use them
        if objectives:
            return objectives[:8]  # Limit to reasonable number
        
        # Fallback to extracting any meaningful content
        logger.warning(f"Fallback: No structured objectives found for '{workflow_name}', attempting content extraction")
        for line in lines:
            line = line.strip()
            if (len(line) > 20 and 
                ('thu thập' in line.lower() or 'collect' in line.lower() or
                 'xác nhận' in line.lower() or 'confirm' in line.lower() or
                 'đặt chỗ' in line.lower() or 'booking' in line.lower())):
                objectives.append(line[:100])  # Truncate long lines
        
        if not objectives:
            logger.warning(f"Fallback: Content extraction failed for '{workflow_name}', using default objectives")
        
        return objectives if objectives else self._get_default_objectives(workflow_name)
    
    def _get_default_objectives(self, workflow_name: str) -> List[str]:
        """Get default objectives based on workflow type"""
        logger.warning(f"Fallback: Using hardcoded default objectives for workflow '{workflow_name}'")
        if 'booking' in workflow_name.lower():
            return [
                "Chào hỏi và xác định ý định đặt chỗ",
                "Thu thập thông tin tài khoản nhân viên",
                "Thu thập thông tin mã ghế hoặc vị trí mong muốn", 
                "Thu thập thông tin ngày bắt đầu và kết thúc",
                "Xác nhận thông tin đặt chỗ với người dùng",
                "Thực hiện đặt chỗ trên hệ thống",
                "Cung cấp xác nhận đặt chỗ thành công"
            ]
        elif 'search' in workflow_name.lower():
            return [
                "Chào hỏi và xác định ý định tìm kiếm",
                "Thu thập thông tin địa điểm văn phòng",
                "Tìm kiếm chỗ ngồi còn trống",
                "Cung cấp danh sách chỗ trống cho người dùng"
            ]
        elif 'return' in workflow_name.lower():
            return [
                "Chào hỏi và xác định ý định trả chỗ",
                "Thu thập thông tin tài khoản và mã ghế",
                "Thu thập thông tin ngày trả chỗ",
                "Thực hiện trả chỗ trên hệ thống",
                "Xác nhận trả chỗ thành công"
            ]
        else:
            return [
                "Khởi tạo cuộc hội thoại phù hợp",
                "Hướng dẫn người dùng qua các bước",
                "Thu thập thông tin cần thiết",
                "Cung cấp phản hồi thích hợp",
                "Hoàn thành quy trình thành công"
            ]
    
    def add_conversation_turn(self, session_id: str, user_message: str, 
                           chatbot_response: str, validation_result: Optional[Dict] = None) -> None:
        """Add a conversation turn with language analysis"""
        if session_id not in self.active_sessions:
            raise ValueError(f"Unknown session: {session_id}")
        
        execution = self.active_sessions[session_id]
        state = self.conversation_states[session_id]
        context = state.context
        
        # Analyze patterns in this turn
        detected_intents = context.detect_intent(user_message)
        language_patterns = context.detect_language_patterns(user_message + " " + chatbot_response)
        
        # Try to extract information from user message
        information_extracted = self._extract_information(user_message, state.booking_request)
        
        # Create conversation turn record
        turn = {
            "turn_number": state.turn_count + 1,
            "timestamp": datetime.now().isoformat(),
            "user_message": user_message,
            "chatbot_response": chatbot_response,
            "validation": validation_result,
            "detected_intents": list(detected_intents),
            "language_patterns": language_patterns,
            "information_extracted": information_extracted
        }
        
        # Update conversation history with enhanced context
        state.conversation_history.append({
            "turn_number": state.turn_count + 1,
            "user_message": user_message,
            "chatbot_response": chatbot_response,
            "validation_result": validation_result,
            "timestamp": datetime.now().isoformat(),
            "booking_phase": context.current_phase.value,
            "completion_percentage": state.booking_request.get_completion_status()["completion_percentage"]
        })
        
        execution.conversation_log.append(turn)
        
        # Update tracking
        execution.language_patterns_detected.extend(language_patterns)
        execution.information_extraction_success.update(information_extracted)
        
        # Update counters
        state.turn_count += 1
        execution.total_turns += 1
        
        # Track validation results
        if validation_result:
            if validation_result.get("result") in ["pass", "partial"]:
                execution.passed_validations += 1
            else:
                execution.failed_validations += 1
            
            state.last_validation = validation_result.get("result")
        
        # Update booking completion percentage
        execution.booking_completion_percentage = state.booking_request.get_completion_status()["completion_percentage"]
        
        # Check for phase transitions
        if context.should_advance_phase():
            new_phase = context.get_next_phase()
            if new_phase != context.current_phase:
                self.advance_booking_phase(session_id, new_phase)
        
        logger.debug(f"Added conversation turn {state.turn_count} to session {session_id}")
        logger.debug(f"Detected intents: {detected_intents}")
        logger.debug(f"Completion: {execution.booking_completion_percentage:.1%}")
    
    def _extract_information(self, user_message: str, booking_request: BookingRequest) -> Dict[str, bool]:
        """Extract booking information from user message"""
        extraction_success = {}
        
        # Try to extract each field
        fields_to_extract = ["account_name", "seat_code", "start_date", "end_date", "office_location"]
        
        for field in fields_to_extract:
            original_value = getattr(booking_request, field, None)
            success = booking_request.update_field(field, user_message)
            extraction_success[field] = success
            
            if success:
                new_value = getattr(booking_request, field, None)
                logger.info(f"Extracted {field}: {new_value} from message")
        
        return extraction_success
    
    def advance_booking_phase(self, session_id: str, new_phase: BookingPhase) -> None:
        """Advance to the next phase in booking workflow"""
        if session_id not in self.conversation_states:
            logger.warning(f"Fallback: Cannot advance phase for unknown session '{session_id}', operation skipped")
            return
        
        state = self.conversation_states[session_id]
        execution = self.active_sessions[session_id]
        
        old_phase = state.context.current_phase
        state.context.current_phase = new_phase
        state.booking_phase = new_phase
        state.current_phase = new_phase.value
        
        # Track phase transition
        transition = f"{old_phase.value} → {new_phase.value}"
        execution.phase_transitions.append(transition)
        
        logger.info(f"Phase transition: {transition} (session: {session_id})")
        
        # Check if this phase transition completes an objective
        phase_objectives = {
            BookingPhase.INTENT_IDENTIFICATION: "Chào hỏi và xác định ý định đặt chỗ",
            BookingPhase.ACCOUNT_COLLECTION: "Thu thập thông tin tài khoản nhân viên",
            BookingPhase.SEAT_SELECTION: "Thu thập thông tin mã ghế hoặc vị trí mong muốn",
            BookingPhase.DATE_COLLECTION: "Thu thập thông tin ngày bắt đầu và kết thúc",
            BookingPhase.INFORMATION_CONFIRMATION: "Xác nhận thông tin đặt chỗ với người dùng",
            BookingPhase.BOOKING_EXECUTION: "Thực hiện đặt chỗ trên hệ thống",
            BookingPhase.COMPLETION: "Cung cấp xác nhận đặt chỗ thành công"
        }
        
        if new_phase in phase_objectives:
            objective = phase_objectives[new_phase]
            if objective in state.pending_objectives:
                self.complete_objective(session_id, objective)
    
    def complete_objective(self, session_id: str, objective: str) -> None:
        """Mark an objective as completed"""
        if session_id not in self.conversation_states:
            logger.warning(f"Fallback: Cannot complete objective for unknown session '{session_id}', operation skipped")
            return
        
        state = self.conversation_states[session_id]
        execution = self.active_sessions[session_id]
        
        if objective in state.pending_objectives:
            state.pending_objectives.remove(objective)
            state.completed_objectives.append(objective)
            execution.objectives_completed.append(objective)
            logger.info(f"Completed objective: {objective} (session: {session_id})")
    
    def complete_session(self, session_id: str, status: str = "completed") -> TestExecution:
        """
        Complete a test session and return final results
        
        Args:
            session_id: Session to complete
            status: Final status (completed, failed, cancelled)
            
        Returns:
            Final test execution results
        """
        if session_id not in self.active_sessions:
            raise ValueError(f"Unknown session: {session_id}")
        
        execution = self.active_sessions[session_id]
        execution.end_time = datetime.now()
        execution.status = status
        
        # Clean up active session
        del self.conversation_states[session_id]
        
        logger.info(f"Completed session {session_id} with status: {status}")
        return execution
    
    def get_conversation_state(self, session_id: str) -> Optional[ConversationState]:
        """Get current conversation state for a session"""
        return self.conversation_states.get(session_id)
    
    def get_session_summary(self, session_id: str) -> Dict:
        """Get enhanced summary with seat booking metrics"""
        if session_id not in self.active_sessions:
            return {"error": "Session not found"}
        
        execution = self.active_sessions[session_id]
        state = self.conversation_states.get(session_id)
        
        summary = {
            "session_id": session_id,
            "workflow": execution.workflow_name,
            "status": execution.status,
            "duration_minutes": self._calculate_duration(execution),
            "total_turns": execution.total_turns,
            "validations": {
                "passed": execution.passed_validations,
                "failed": execution.failed_validations,
                "pass_rate": execution.passed_validations / max(1, execution.total_turns)
            },
            "objectives": {
                "completed": len(execution.objectives_completed),
                "failed": len(execution.objectives_failed),
                "pending": len(state.pending_objectives) if state else 0
            },
            # Enhanced seat booking metrics
            "language_metrics": {
                "booking_completion": execution.booking_completion_percentage,
                "patterns_detected": len(set(execution.language_patterns_detected)),
                "information_extracted": sum(execution.information_extraction_success.values()),
                "phase_transitions": len(execution.phase_transitions)
            }
        }
        
        if state:
            summary["current_phase"] = state.current_phase
            summary["booking_phase"] = state.context.current_phase.value
            summary["last_validation"] = state.last_validation
            summary["detected_intents"] = list(state.context.detected_intents)
            
            # Booking request status
            booking_status = state.booking_request.get_completion_status()
            summary["booking_status"] = {
                "is_complete": booking_status["is_complete"],
                "missing_fields": booking_status["missing_fields"],
                "collected_fields": booking_status["collected_fields"],
                "summary": state.booking_request.get_summary()
            }
        
        return summary
    

    
    def _calculate_duration(self, execution: TestExecution) -> float:
        """Calculate session duration in minutes"""
        if not execution.end_time:
            end_time = datetime.now()
        else:
            end_time = execution.end_time
        
        duration = end_time - execution.start_time
        return round(duration.total_seconds() / 60, 2)
