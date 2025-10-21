"""
JSON Test Result Models for LLM-Driven Chatbot Testing

Defines the structure for JSON-based test results with embedding scores
and conversation-level validation.
"""

import json
import os
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from utils.similarity import semantic_similarity

@dataclass
class ConversationTurn:
    """Represents a single turn in the conversation"""
    turn_number: int
    user_request: str
    chatbot_response: str
    expected_response: str
    timestamp: str
    
    # Scoring metrics
    embedding_similarity_score: float  # 0.0 - 1.0
    llm_validation_score: float       # 0.0 - 1.0
    llm_validation_reasoning: str
    
    # Additional metrics
    response_length: int
    expected_length: int
    response_time_ms: Optional[int] = None

@dataclass
class WorkflowTestResult:
    """Complete test result for a workflow"""
    test_id: str
    workflow_name: str
    test_status: str  # "passed", "failed", "partial", "error"
    
    # Timing
    start_time: str
    end_time: str
    duration_seconds: float
    
    # Conversation data
    conversation_turns: List[ConversationTurn]
    total_turns: int
    
    # Overall scores
    overall_embedding_score: float     # Average embedding similarity
    overall_llm_validation_score: float # Average LLM validation
    conversation_coherence_score: float # How well conversation flows
    workflow_completion_score: float   # How well objectives were met
    
    # Objectives tracking
    completed_objectives: List[str]
    failed_objectives: List[str]
    
    # Metadata
    llm_model_used: str
    test_configuration: Dict[str, Any]
    
    # Final assessment
    pass_threshold: float = 0.7
    overall_pass: bool = False
    failure_reasons: List[str] = None
    
    def __post_init__(self):
        if self.failure_reasons is None:
            self.failure_reasons = []
        
        # Calculate overall pass based on multiple criteria
        self.overall_pass = (
            self.overall_embedding_score >= self.pass_threshold and
            self.overall_llm_validation_score >= self.pass_threshold and
            self.workflow_completion_score >= self.pass_threshold and
            len(self.failed_objectives) == 0
        )

@dataclass 
class TestSuiteResult:
    """Results for multiple workflow tests"""
    suite_id: str
    suite_name: str
    start_time: str
    end_time: str
    
    # Workflow results
    workflow_results: List[WorkflowTestResult]
    
    # Summary statistics
    total_workflows: int
    passed_workflows: int
    failed_workflows: int
    overall_pass_rate: float
    
    # Aggregate scores
    avg_embedding_score: float
    avg_llm_validation_score: float
    avg_workflow_completion_score: float
    
    # Configuration
    test_configuration: Dict[str, Any]

class ResultManager:
    """Manages test results with embedding scoring"""
    
    def __init__(self, result_path: str = "data/test_results.json"):
        self.result_path = Path(result_path)
        self.result_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Configuration from environment
        self.max_expected_length = int(os.getenv("EXPECTED_RESPONSE_MAX_LENGTH", "200"))
        self.include_embedding = os.getenv("INCLUDE_EMBEDDING_SCORE", "true").lower() == "true"
        self.pass_threshold = float(os.getenv("VALIDATION_THRESHOLD", "0.7"))
    
    def create_conversation_turn(self, turn_number: int, user_request: str, 
                               chatbot_response: str, expected_response: str,
                               llm_validation: Dict, response_time_ms: Optional[int] = None) -> ConversationTurn:
        """Create a conversation turn with all scoring metrics"""
        
        # Calculate embedding similarity if enabled
        embedding_score = 0.0
        if self.include_embedding and expected_response.strip():
            embedding_score = semantic_similarity(chatbot_response, expected_response)
        
        # Extract LLM validation metrics
        llm_score = llm_validation.get("score", 0.0)
        llm_reasoning = llm_validation.get("reasoning", "No validation provided")
        
        # Truncate expected response if too long
        if len(expected_response) > self.max_expected_length:
            expected_response = expected_response[:self.max_expected_length] 
        
        return ConversationTurn(
            turn_number=turn_number,
            user_request=user_request,
            chatbot_response=chatbot_response,
            expected_response=expected_response,
            timestamp=datetime.now().isoformat(),
            embedding_similarity_score=embedding_score,
            llm_validation_score=llm_score,
            llm_validation_reasoning=llm_reasoning,
            response_length=len(chatbot_response),
            expected_length=len(expected_response),
            response_time_ms=response_time_ms
        )
    
    def calculate_workflow_scores(self, turns: List[ConversationTurn], 
                                completed_objectives: List[str],
                                total_objectives: int) -> Dict[str, float]:
        """Calculate overall scores for the workflow"""
        
        if not turns:
            return {
                "embedding_score": 0.0,
                "llm_validation_score": 0.0,
                "coherence_score": 0.0,
                "completion_score": 0.0
            }
        
        # Average embedding similarity
        embedding_scores = [t.embedding_similarity_score for t in turns if t.embedding_similarity_score > 0]
        avg_embedding = sum(embedding_scores) / len(embedding_scores) if embedding_scores else 0.0
        
        # Average LLM validation
        llm_scores = [t.llm_validation_score for t in turns]
        avg_llm_validation = sum(llm_scores) / len(llm_scores)
        
        # Conversation coherence (improving scores over time indicates good flow)
        coherence_score = self._calculate_coherence_score(turns)
        
        # Workflow completion score
        completion_score = len(completed_objectives) / max(1, total_objectives)
        
        return {
            "embedding_score": avg_embedding,
            "llm_validation_score": avg_llm_validation,
            "coherence_score": coherence_score,
            "completion_score": completion_score
        }
    
    def _calculate_coherence_score(self, turns: List[ConversationTurn]) -> float:
        """Calculate how well the conversation flows (coherence score)"""
        if len(turns) < 2:
            return 1.0  # Single turn is perfectly coherent
        
        # Look at progression of validation scores
        scores = [t.llm_validation_score for t in turns]
        
        # Calculate trend - good conversations should maintain or improve quality
        improvements = 0
        for i in range(1, len(scores)):
            if scores[i] >= scores[i-1]:
                improvements += 1
        
        # Coherence is percentage of non-degrading turns
        coherence = improvements / (len(scores) - 1) if len(scores) > 1 else 1.0
        
        # Bonus for consistently high scores
        high_score_ratio = sum(1 for s in scores if s >= 0.7) / len(scores)
        
        # Weighted combination
        return (coherence * 0.6) + (high_score_ratio * 0.4)
    
    def create_workflow_result(self, test_id: str, workflow_name: str, 
                             turns: List[ConversationTurn], completed_objectives: List[str],
                             failed_objectives: List[str], total_objectives: int,
                             start_time: datetime, end_time: datetime,
                             test_config: Dict[str, Any]) -> WorkflowTestResult:
        """Create complete workflow test result"""
        
        # Calculate scores
        scores = self.calculate_workflow_scores(turns, completed_objectives, total_objectives)
        
        # Determine test status
        if len(failed_objectives) > 0:
            status = "failed"
        elif len(completed_objectives) == total_objectives:
            status = "passed"
        elif len(completed_objectives) > 0:
            status = "partial"
        else:
            status = "failed"
        
        # Create failure reasons
        failure_reasons = []
        if scores["embedding_score"] < self.pass_threshold:
            failure_reasons.append(f"Low embedding similarity: {scores['embedding_score']:.2f}")
        if scores["llm_validation_score"] < self.pass_threshold:
            failure_reasons.append(f"Low LLM validation: {scores['llm_validation_score']:.2f}")
        if scores["completion_score"] < self.pass_threshold:
            failure_reasons.append(f"Incomplete objectives: {scores['completion_score']:.2f}")
        
        return WorkflowTestResult(
            test_id=test_id,
            workflow_name=workflow_name,
            test_status=status,
            start_time=start_time.isoformat(),
            end_time=end_time.isoformat(),
            duration_seconds=(end_time - start_time).total_seconds(),
            conversation_turns=turns,
            total_turns=len(turns),
            overall_embedding_score=scores["embedding_score"],
            overall_llm_validation_score=scores["llm_validation_score"],
            conversation_coherence_score=scores["coherence_score"],
            workflow_completion_score=scores["completion_score"],
            completed_objectives=completed_objectives,
            failed_objectives=failed_objectives,
            llm_model_used=test_config.get("model", "unknown"),
            test_configuration=test_config,
            pass_threshold=self.pass_threshold,
            failure_reasons=failure_reasons
        )
    
    def save_workflow_result(self, result: WorkflowTestResult) -> None:
        """Save a single workflow result to JSON file"""
        
        # Load existing results if file exists
        results = []
        if self.result_path.exists():
            try:
                with open(self.result_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        results = data
                    elif isinstance(data, dict) and 'workflow_results' in data:
                        results = data['workflow_results']
            except Exception as e:
                print(f"Warning: Could not load existing results: {e}")
        
        # Add new result
        results.append(asdict(result))
        
        # Save updated results
        with open(self.result_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"Saved workflow result to {self.result_path}")
    
    def create_test_suite_result(self, workflow_results: List[WorkflowTestResult],
                               suite_name: str = "Chatbot Test Suite") -> TestSuiteResult:
        """Create comprehensive test suite results"""
        
        if not workflow_results:
            return TestSuiteResult(
                suite_id=str(uuid.uuid4()),
                suite_name=suite_name,
                start_time=datetime.now().isoformat(),
                end_time=datetime.now().isoformat(),
                workflow_results=[],
                total_workflows=0,
                passed_workflows=0,
                failed_workflows=0,
                overall_pass_rate=0.0,
                avg_embedding_score=0.0,
                avg_llm_validation_score=0.0,
                avg_workflow_completion_score=0.0,
                test_configuration={}
            )
        
        # Calculate suite statistics
        passed = sum(1 for r in workflow_results if r.overall_pass)
        failed = len(workflow_results) - passed
        pass_rate = passed / len(workflow_results)
        
        # Average scores
        avg_embedding = sum(r.overall_embedding_score for r in workflow_results) / len(workflow_results)
        avg_llm = sum(r.overall_llm_validation_score for r in workflow_results) / len(workflow_results)
        avg_completion = sum(r.workflow_completion_score for r in workflow_results) / len(workflow_results)
        
        # Time range
        start_times = [datetime.fromisoformat(r.start_time) for r in workflow_results]
        end_times = [datetime.fromisoformat(r.end_time) for r in workflow_results]
        
        return TestSuiteResult(
            suite_id=str(uuid.uuid4()),
            suite_name=suite_name,
            start_time=min(start_times).isoformat(),
            end_time=max(end_times).isoformat(),
            workflow_results=workflow_results,
            total_workflows=len(workflow_results),
            passed_workflows=passed,
            failed_workflows=failed,
            overall_pass_rate=pass_rate,
            avg_embedding_score=avg_embedding,
            avg_llm_validation_score=avg_llm,
            avg_workflow_completion_score=avg_completion,
            test_configuration=workflow_results[0].test_configuration if workflow_results else {}
        )
    
    def save_test_suite_result(self, suite_result: TestSuiteResult) -> None:
        """Save complete test suite results"""
        suite_path = self.result_path.parent / f"test_suite_{suite_result.suite_id[:8]}.json"
        
        with open(suite_path, 'w', encoding='utf-8') as f:
            json.dump(asdict(suite_result), f, indent=2, ensure_ascii=False)
        
        print(f"Saved test suite results to {suite_path}")
        return str(suite_path)