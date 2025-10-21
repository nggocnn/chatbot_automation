"""
Shared Language Utilities

Centralized language processing utilities to eliminate redundancy
across the LLM framework components.
"""

import re
from datetime import date
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple

class LanguagePatterns:
    """Centralized language patterns"""
    
    # employee account patterns
    ACCOUNT_PATTERNS = [
        r'(EMP\d+|emp\d+|PM\d+|pm\d+|ADMIN\d+|admin\d+)',
        r'([A-Z]{2,4}\d{2,4})',
        r'(DEV\d+|dev\d+|QA\d+|qa\d+|BA\d+|ba\d+|TL\d+|tl\d+)'
    ]
    
    # seat code patterns
    SEAT_PATTERNS = [
        r'([A-Z]\d{1,2}[-_]\d{2,3})',  # A2-001, B1_025
        r'([A-Z]\d{3,4})'              # A001, B123
    ]
    
    # date patterns
    DATE_PATTERNS = [
        r'(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{4})',     # 25/9/2025, 25-9-2025
        r'(\d{1,2})\s*tháng\s*(\d{1,2})\s*năm\s*(\d{4})', # 25 tháng 9 năm 2025
        r'ngày\s*(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{4})',  # ngày 25/9/2025
        r'(\d{4})[\/\-](\d{1,2})[\/\-](\d{1,2})'       # 2025/9/25
    ]
    
    # politeness markers
    POLITENESS_MARKERS = [
        'xin chào', 'dạ', 'ạ', 'em', 'anh', 'chị', 'cảm ơn',
        'xin lỗi', 'cho phép', 'được không', 'có thể'
    ]
    
    # booking intents
    BOOKING_INTENTS = {
        'book_seat': ['đặt chỗ', 'book chỗ', 'đặt ghế', 'book ghế', 'muốn đặt', 'cần đặt', 'booking', 'reserve'],
        'search_available': ['tìm kiếm', 'tìm chỗ', 'chỗ trống', 'còn chỗ', 'available', 'ghế trống', 'xem chỗ'],
        'return_seat': ['trả chỗ', 'return', 'hủy đặt', 'cancel', 'trả ghế', 'hủy book'],
        'provide_account': ['tài khoản', 'account', 'mã', 'emp'],
        'provide_seat': ['ghế', 'chỗ', 'seat', 'vị trí'],
        'provide_date': ['ngày', 'tháng', 'năm', 'từ', 'đến', 'thời gian']
    }

class LanguageProcessor:
    """Centralized language processing utilities"""
    
    @staticmethod
    def detect_intents(message: str) -> Set[str]:
        """Detect booking intents in message"""
        intents = set()
        message_lower = message.lower()
        
        for intent_type, patterns in LanguagePatterns.BOOKING_INTENTS.items():
            if any(pattern in message_lower for pattern in patterns):
                intents.add(intent_type)
        
        return intents
    
    @staticmethod
    def detect_patterns(message: str) -> List[str]:
        """Detect language patterns"""
        patterns = []
        message_lower = message.lower()
        
        # Politeness detection
        if any(marker in message_lower for marker in LanguagePatterns.POLITENESS_MARKERS):
            patterns.append('polite_formal')
        
        # Question patterns
        if any(word in message for word in ['như thế nào', 'làm sao', 'có thể', 'được không']):
            patterns.append('question_request')
        
        # Uncertainty patterns
        if any(word in message_lower for word in ['có thể', 'có lẽ', 'chắc', 'không chắc']):
            patterns.append('uncertainty')
        
        # Confirmation patterns
        if any(word in message_lower for word in ['đúng', 'chính xác', 'ok', 'được', 'xác nhận']):
            patterns.append('confirmation')
        
        return patterns
    
    @staticmethod
    def extract_account(text: str) -> Optional[str]:
        """Extract employee account from text"""
        for pattern in LanguagePatterns.ACCOUNT_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group().upper()
        return None
    
    @staticmethod
    def extract_seat_code(text: str) -> Optional[str]:
        """Extract seat code from text"""
        for pattern in LanguagePatterns.SEAT_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group().upper()
        return None
    
    @staticmethod
    def parse_date(text: str) -> Optional[date]:
        """Parse date formats"""
        for pattern in LanguagePatterns.DATE_PATTERNS:
            match = re.search(pattern, text)
            if match:
                try:
                    if 'tháng' in pattern:  # format
                        day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                    elif match.group(1).startswith('20'):  # Year first
                        year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
                    else:  # Day first
                        day, month, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
                    
                    return date(year, month, day)
                except ValueError:
                    continue
        return None
    
    @staticmethod
    def analyze_response_quality(message: str) -> Dict[str, str]:
        """Analyze response quality"""
        analysis = {
            "language": "unknown",
            "politeness": "none",
            "info_requests": "none",
            "domain_knowledge": "none",
            "completeness": "incomplete"
        }
        
        message_lower = message.lower()
        
        # Language detection
        language_words = ['xin', 'chào', 'tôi', 'bạn', 'của', 'là', 'có', 'không', 'được', 'cần', 'muốn']
        language_count = sum(1 for word in language_words if word in message_lower)
        if language_count >= 3:
            analysis["language"] = "local"
        elif any(word in message_lower for word in ['hello', 'please', 'thank', 'you']):
            analysis["language"] = "english"
        
        # Politeness detection
        if any(marker in message_lower for marker in LanguagePatterns.POLITENESS_MARKERS):
            analysis["politeness"] = "formal"
        
        # Information requests
        info_patterns = ['tài khoản', 'account', 'ghế', 'seat', 'ngày', 'date', 'thời gian']
        if any(pattern in message_lower for pattern in info_patterns):
            analysis["info_requests"] = "present"
        
        # Domain knowledge
        domain_terms = ['đặt chỗ', 'booking', 'nhân viên', 'employee', 'văn phòng', 'office']
        if any(term in message_lower for term in domain_terms):
            analysis["domain_knowledge"] = "good"
        
        # Completeness
        if len(message.strip()) > 50 and '?' in message:
            analysis["completeness"] = "complete"
        
        return analysis
    
    @staticmethod
    def calculate_language_score(chatbot_response: str, user_message: str) -> float:
        """Calculate language and domain-specific score"""
        score = 0.0
        analysis = LanguageProcessor.analyze_response_quality(chatbot_response)
        
        # Language score (40% weight)
        if analysis["language"] == "local":
            score += 0.4
        elif analysis["language"] == "english":
            score += 0.1
        
        # Politeness score (20% weight)  
        if analysis["politeness"] == "formal":
            score += 0.2
        
        # Information request score (20% weight)
        if analysis["info_requests"] == "present":
            score += 0.2
        
        # Domain knowledge score (20% weight)
        if analysis["domain_knowledge"] == "good":
            score += 0.2
        
        return min(score, 1.0)

class PromptBuilder:
    """Centralized prompt building utilities"""
    
    @staticmethod
    def get_base_context() -> str:
        """Get base seat booking context"""
        return """=== SEAT BOOKING CONTEXT ===
You are testing a seat booking chatbot for FPT Software office employees.
Your role: PROJECT MANAGER (PM) or ADMIN booking seats for team members.
EMPLOYEE BOOKING DOMAIN:
- Goal: Book seats FOR OTHER EMPLOYEES in your team (not yourself)
- Required Info: employee account, seat code, start date, end date  
- Authority: PM/Admin can book seats for team members
- Team Members: EMP001, DEV003, QA002, BA001, TL001, etc.
- Seat Codes: A2-001, B1-025, C3-010, etc.
- Office Locations: Phạm Văn Bạch, Đà Nẵng, Cần Thơ

BOOKING WORKFLOW PHASES:
Greeting → Intent → Account → Seat → Dates → Confirmation → Execution → Completion

CONVERSATION PATTERNS:
- "Tôi cần đặt chỗ cho nhân viên EMP001"
- "Nhân viên DEV003 cần ghế A2-001" 
- "Từ ngày 25/10/2025 đến 30/10/2025"
- "Xác nhận đặt chỗ cho team member"

RESPONSE REQUIREMENTS:
- Professional business language
- Systematic information collection
- Clear guidance for next steps
- Understanding of seat booking workflow"""
    
    @staticmethod 
    def get_json_format_instructions() -> str:
        """Get standardized JSON format instructions"""
        return """You must respond with valid JSON containing exactly these fields:
- result: "pass", "fail", "partial", or "needs_followup"
- score: number between 0 and 1
- reasoning: detailed explanation
- missing_elements: array of missing elements
- good_elements: array of good aspects  
- next_action_suggestion: suggested next action"""
    
    @staticmethod
    def create_chat_messages(system_prompt: str, user_content: str, 
                           conversation_history: List = None) -> List[Dict]:
        """Create properly formatted OpenAI chat messages with appropriate roles"""
        messages = []
        
        # System message
        if system_prompt:
            messages.append({
                "role": "system", 
                "content": system_prompt
            })
        
        # Add conversation history if provided
        if conversation_history:
            for turn in conversation_history:
                if isinstance(turn, dict):
                    # User message
                    if "user_message" in turn or "user" in turn:
                        user_msg = turn.get("user_message", turn.get("user", ""))
                        if user_msg:
                            messages.append({
                                "role": "user",
                                "content": str(user_msg)
                            })
                    
                    # Assistant/chatbot response  
                    if "chatbot_response" in turn or "assistant" in turn or "chatbot" in turn:
                        assistant_msg = turn.get("chatbot_response", 
                                                turn.get("assistant", turn.get("chatbot", "")))
                        if assistant_msg:
                            messages.append({
                                "role": "assistant", 
                                "content": str(assistant_msg)
                            })
        
        # Current user message
        if user_content:
            messages.append({
                "role": "user",
                "content": user_content
            })
        
        return messages
    
    @staticmethod
    def create_validation_messages(system_prompt: str, context: str, 
                                 user_msg: str, chatbot_response: str, 
                                 expected_response: str = None) -> List[Dict]:
        """Create messages for validation with proper context structure"""
        messages = []
        
        # System message
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt  
            })
        
        # Build validation context
        validation_content = f"{context}\n\n"
        validation_content += f"=== INTERACTION TO EVALUATE ===\n"
        validation_content += f"User Message: {user_msg}\n"
        validation_content += f"Chatbot Response: {chatbot_response}\n"
        
        if expected_response:
            validation_content += f"Expected Response: {expected_response}\n"
        
        validation_content += "\n=== YOUR TASK ===\n"
        validation_content += "Evaluate the chatbot response quality for seat booking context."
        
        messages.append({
            "role": "user", 
            "content": validation_content
        })
        
        return messages