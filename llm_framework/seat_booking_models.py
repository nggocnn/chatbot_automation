"""
Seat Booking Domain Models for Office Seat Management

This module defines domain-specific data structures for tracking seat booking
conversations, validating completeness, and understanding the
office seat booking context.
"""

import re
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Dict, List, Optional, Set
from .language_utils import LanguageProcessor


class BookingPhase(Enum):
    """Specific phases in seat booking workflow"""
    GREETING = "greeting"                    # Chào hỏi ban đầu
    INTENT_IDENTIFICATION = "intent_id"      # Xác định ý định (book/search/return)
    ACCOUNT_COLLECTION = "account_collection" # Thu thập thông tin tài khoản
    SEAT_SELECTION = "seat_selection"        # Chọn chỗ ngồi/khu vực
    DATE_COLLECTION = "date_collection"      # Thu thập thời gian đặt chỗ
    INFORMATION_CONFIRMATION = "confirmation" # Xác nhận thông tin
    BOOKING_EXECUTION = "execution"          # Thực hiện đặt chỗ
    COMPLETION = "completion"                # Hoàn thành và cung cấp xác nhận

class OfficeLocation(Enum):
    """FPT Software office locations"""
    PHAM_VAN_BACH = "Phạm Văn Bạch"
    DA_NANG = "Đà Nẵng" 
    UNKNOWN = "Chưa xác định"

class WorkflowType(Enum):
    """Types of seat booking workflows"""
    BOOK_SEAT = "book_seat"          # Đặt chỗ ngồi
    SEARCH_AVAILABLE = "search"       # Tìm kiếm chỗ trống
    RETURN_SEAT = "return_seat"      # Trả chỗ ngồi

@dataclass
class BookingRequest:
    """Tracks all information for a seat booking request"""
    # Required information
    account_name: Optional[str] = None        # Tài khoản nhân viên (VD: EMP001)
    seat_code: Optional[str] = None           # Mã ghế (VD: A2-001, B1-025)
    start_date: Optional[date] = None         # Ngày bắt đầu
    end_date: Optional[date] = None           # Ngày kết thúc
    
    # Additional context
    office_location: OfficeLocation = OfficeLocation.UNKNOWN
    
    # Status tracking
    is_complete: bool = False
    missing_fields: List[str] = field(default_factory=list)
    collected_fields: List[str] = field(default_factory=list)
    
    def update_field(self, field_name: str, value: str) -> bool:
        """Update a booking field with text parsing"""
        
        original_value = getattr(self, field_name, None)
        
        if field_name == "account_name":
            extracted = LanguageProcessor.extract_account(value)
            if extracted:
                self.account_name = extracted
        
        elif field_name == "seat_code":
            extracted = LanguageProcessor.extract_seat_code(value)
            if extracted:
                self.seat_code = extracted
        
        elif field_name == "start_date":
            self.start_date = LanguageProcessor.parse_date(value)
        
        elif field_name == "end_date":
            self.end_date = LanguageProcessor.parse_date(value)
            
        elif field_name == "office_location":
            self.office_location = self._parse_office_location(value)
        
        # Check if field was successfully updated
        updated_value = getattr(self, field_name, None)
        if updated_value != original_value and updated_value is not None:
            if field_name not in self.collected_fields:
                self.collected_fields.append(field_name)
            return True
        
        return False
    

    
    def _parse_office_location(self, text: str) -> OfficeLocation:
        """Parse office location names"""
        text_lower = text.lower()
        
        if any(name in text_lower for name in ['phạm văn bạch', 'pham van bach', 'pvb']):
            return OfficeLocation.PHAM_VAN_BACH
        elif any(name in text_lower for name in ['đà nẵng', 'da nang', 'danang']):
            return OfficeLocation.DA_NANG
        
        return OfficeLocation.UNKNOWN
    
    def get_completion_status(self) -> Dict[str, any]:
        """Get detailed completion status for the booking request"""
        required_fields = ["account_name", "seat_code", "start_date", "end_date"]
        
        missing = []
        for field in required_fields:
            if getattr(self, field) is None:
                missing.append(field)
        
        self.missing_fields = missing
        self.is_complete = len(missing) == 0
        
        return {
            "is_complete": self.is_complete,
            "completion_percentage": (len(required_fields) - len(missing)) / len(required_fields),
            "missing_fields": missing,
            "collected_fields": self.collected_fields,
            "required_count": len(required_fields),
            "collected_count": len(required_fields) - len(missing)
        }
    
    def get_summary(self) -> str:
        """Get a summary of the current booking request"""
        summary_parts = []
        
        if self.account_name:
            summary_parts.append(f"Tài khoản: {self.account_name}")
        if self.seat_code:
            summary_parts.append(f"Mã ghế: {self.seat_code}")
        if self.start_date:
            summary_parts.append(f"Từ ngày: {self.start_date.strftime('%d/%m/%Y')}")
        if self.end_date:
            summary_parts.append(f"Đến ngày: {self.end_date.strftime('%d/%m/%Y')}")
        if self.office_location != OfficeLocation.UNKNOWN:
            summary_parts.append(f"Địa điểm: {self.office_location.value}")
        
        if not summary_parts:
            return "Chưa thu thập được thông tin nào"
        
        return " | ".join(summary_parts)

@dataclass 
class ConversationContext:
    """Enhanced conversation context for seat booking"""
    # Workflow tracking
    workflow_type: WorkflowType = WorkflowType.BOOK_SEAT
    current_phase: BookingPhase = BookingPhase.GREETING
    booking_request: BookingRequest = field(default_factory=BookingRequest)
    
    # Language patterns detected
    detected_intents: Set[str] = field(default_factory=set)
    language_patterns_used: List[str] = field(default_factory=list)
    politeness_level: str = "formal"  # formal, casual, respectful
    
    # Conversation flow
    consecutive_clarifications: int = 0
    
    def detect_intent(self, user_message: str) -> Set[str]:
        """Detect booking intents in user message"""
        intents = LanguageProcessor.detect_intents(user_message)
        self.detected_intents.update(intents)
        return intents
    
    def detect_language_patterns(self, message: str) -> List[str]:
        """Detect specific language patterns"""
        patterns = LanguageProcessor.detect_patterns(message)
        self.language_patterns_used.extend(patterns)
        return patterns
    
    def should_advance_phase(self) -> bool:
        """Determine if conversation should advance to next phase"""
        if self.current_phase == BookingPhase.GREETING:
            return len(self.detected_intents) > 0
        
        elif self.current_phase == BookingPhase.INTENT_IDENTIFICATION:
            return 'book_seat' in self.detected_intents
        
        elif self.current_phase == BookingPhase.ACCOUNT_COLLECTION:
            return self.booking_request.account_name is not None
        
        elif self.current_phase == BookingPhase.SEAT_SELECTION:
            return self.booking_request.seat_code is not None
        
        elif self.current_phase == BookingPhase.DATE_COLLECTION:
            return (self.booking_request.start_date is not None and 
                   self.booking_request.end_date is not None)
        
        elif self.current_phase == BookingPhase.INFORMATION_CONFIRMATION:
            return self.booking_request.is_complete
        
        return False
    
    def get_next_phase(self) -> BookingPhase:
        """Get the next phase in the booking workflow"""
        phase_order = [
            BookingPhase.GREETING,
            BookingPhase.INTENT_IDENTIFICATION,
            BookingPhase.ACCOUNT_COLLECTION,
            BookingPhase.SEAT_SELECTION,
            BookingPhase.DATE_COLLECTION,
            BookingPhase.INFORMATION_CONFIRMATION,
            BookingPhase.BOOKING_EXECUTION,
            BookingPhase.COMPLETION
        ]
        
        try:
            current_index = phase_order.index(self.current_phase)
            if current_index < len(phase_order) - 1:
                return phase_order[current_index + 1]
        except ValueError:
            pass
        
        return self.current_phase
