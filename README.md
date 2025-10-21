# LLM Chatbot Testing Framework

## Overview

This is a modern chatbot testing framework powered by LLM intelligence. It has been completely redesigned to eliminate Excel dependencies and provide comprehensive conversation validation using your custom OpenAI configuration.

## Key Features

- **Structured Results**: Machine-readable test outputs
- **LLM-Driven Testing**: Intelligent conversation generation and validation
- **Embedding Scoring**: Semantic similarity analysis between expected and actual responses
- **Multi-Dimensional Validation**: Content accuracy, conversation flow, and objective completion
- **Custom OpenAI Support**: Works with your custom API base URL and separate keys

## Project Structure

```
chatbot-automation/
├── prompts/                           # LLM test scenarios
│   ├── root_context/
│   │   └── chatbot_description.txt    # Describe your chatbot
│   ├── workflows/
│   │   ├── booking_workflow.txt       # Test scenarios
│   │   ├── support_workflow.txt
│   │   └── cancellation_workflow.txt
│   └── validation/
│       └── response_criteria.txt      # Validation standards
├── llm_framework/                     # Core framework
│   ├── decision_engine.py             # LLM decision engine
│   ├── prompt_manager.py              # Prompt handling
│   ├── conversation_manager.py        # State tracking
│   └── result_manager.py              # Test results
├── utils/
│   └── similarity_utils.py            # Embedding similarity
├── tests/
│   └── test_chatbot.py               # Main test file
└── data/                              # Test results and screenshots
```

## Configuration

### Dependencies Installation
```bash
# Install Python packages
pip install -r requirements.txt

# Install Playwright browsers (REQUIRED for UI automation)
python -m playwright install chromium

# Or run automated setup
python setup.py
```

### Environment Configuration
Your `.env` file should contain:

```bash
# Chatbot UI Configuration
CHATBOT_NAME=SMS
CHAT_URL=https://your-chatbot-url.com

# Custom OpenAI Configuration
OPENAI_BASE_URL=https://aiportalapi.stu-platform.live/jpe
OPENAI_LLM_API_KEY=your_llm_api_key
OPENAI_LLM_MODEL=GPT-4o-mini
OPENAI_EMBEDDING_API_KEY=your_embedding_api_key
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Test Configuration
RESULT_PATH=data/test_results.json
EXPECTED_RESPONSE_MAX_LENGTH=200
INCLUDE_EMBEDDING_SCORE=true
MAX_TURNS_PER_WORKFLOW=15
LLM_TEMPERATURE=0.7
VALIDATION_THRESHOLD=0.7
LOG_LEVEL=INFO
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Test Configuration
```bash
python test_config.py
```

### 3. Run Tests
```bash
# Run all workflows
pytest tests/test_chatbot.py::test_chatbot -v

# Test single workflow
pytest tests/test_chatbot.py::test_single_workflow -v
```

## Result Structure

Each test produces detailed results:

```json
{
  "test_id": "uuid-here",
  "workflow_name": "booking_workflow",
  "test_status": "passed",
  "conversation_turns": [
    {
      "turn_number": 1,
      "user_request": "I want to book an appointment",
      "chatbot_response": "I'd be happy to help you book an appointment",
      "expected_response": "A helpful booking assistance response",
      "embedding_similarity_score": 0.85,
      "llm_validation_score": 0.90,
      "llm_validation_reasoning": "Response appropriately addresses",
      "response_time_ms": 1200,
      "timestamp": "2025-10-13T10:30:00"
    }
  ],
  "overall_embedding_score": 0.82,
  "overall_llm_validation_score": 0.88,
  "conversation_coherence_score": 0.91,
  "workflow_completion_score": 1.0,
  "completed_objectives": ["Initiate booking", "Collect details"],
  "failed_objectives": [],
  "overall_pass": true,
  "duration_seconds": 45.2
}
```

## How It Works

### 1. **Workflow Initialization**
- Loads workflow scenario from `prompts/workflows/`
- Identifies objectives to complete during conversation
- Initializes conversation state tracking

### 2. **Intelligent Conversation**
- LLM decides what user should say next based on context
- Generates expected ideal response for comparison
- Sends message to chatbot via Playwright automation
- Measures response time and captures actual response

### 3. **Multi-Level Validation**
- **Embedding Similarity**: Semantic comparison (actual vs expected)
- **LLM Validation**: Contextual quality assessment
- **Conversation Coherence**: Flow and progression analysis
- **Objective Completion**: Goal achievement tracking

### 4. **JSON Results**
- Structured conversation turn data
- Multiple scoring dimensions
- Detailed reasoning and feedback
- Machine-readable for analysis and CI/CD

## Validation Metrics

### **Embedding Similarity Score (0.0-1.0)**
- Measures semantic similarity between actual and expected responses
- Uses OpenAI embeddings or sentence-transformers as fallback
- Robust to paraphrasing - rewards meaning over exact wording

### **LLM Validation Score (0.0-1.0)**
- Contextual quality assessment by LLM
- Considers relevance, accuracy, tone, completeness
- Provides detailed reasoning for scores

### **Conversation Coherence Score (0.0-1.0)**
- Measures how well conversation flows over multiple turns
- Tracks improvement or degradation in response quality
- Rewards consistent high-quality interactions

### **Workflow Completion Score (0.0-1.0)**
- Percentage of workflow objectives successfully completed
- Based on LLM assessment of conversation progress
- Key indicator of chatbot's ability to guide users

## Customization

### **Add New Workflows**
Create `prompts/workflows/your_workflow.txt`:
```
YOUR WORKFLOW TEST SCENARIO

OBJECTIVE: Test specific chatbot functionality

WORKFLOW STEPS:
1. User initiates interaction
2. Chatbot responds appropriately
3. Conversation progresses toward goal
4. Workflow completes successfully

EXPECTED BRANCHING SCENARIOS:
- Alternative conversation paths
- Edge cases and error handling

SUCCESS CRITERIA:
- Clear completion indicators

FAILURE INDICATORS:
- What constitutes test failure
```

### **Customize Validation**
Edit `prompts/validation/response_criteria.txt` to define your specific quality standards.

### **Adjust Scoring Thresholds**
Modify `VALIDATION_THRESHOLD` in `.env` to change pass/fail sensitivity.

## Troubleshooting

### **Common Issues**

1. **"Configuration test failed"**
   - Check `.env` file has all required variables
   - Verify API keys are correct
   - Test with `python test_config.py`

2. **"No workflows found"**
   - Ensure `.txt` files exist in `prompts/workflows/`
   - Check file permissions and encoding

3. **Low embedding scores**
   - Review expected response generation
   - Adjust `EXPECTED_RESPONSE_MAX_LENGTH`
   - Check embedding model configuration

4. **Chat interface issues**
   - Verify `CHAT_URL` is accessible
   - Update CSS selectors for chat elements if needed
   - Check browser automation permissions

### **Debug Mode**
Set `LOG_LEVEL=DEBUG` for detailed execution logs.

## Benefits Over Excel-Based Testing

- **Dynamic Adaptation**: Tests adapt based on actual chatbot behavior
- **Natural Conversations**: Multi-turn, context-aware interactions
- **Intelligent Validation**: Beyond simple string matching
- **Rich Analytics**: Multiple scoring dimensions and detailed feedback
- **Modern Format**: JSON for easy integration with CI/CD and analysis tools
- **Scalable**: Easy to add new scenarios without manual test case creation

## Next Steps

1. **Run your first test**: `pytest tests/test_chatbot.py -v`
2. **Review results**: Check `data/test_results.json`
3. **Customize workflows**: Add scenarios specific to your chatbot
4. **Integrate with CI/CD**: Use structured results for automated quality gates
5. **Analyze patterns**: Use conversation data to improve chatbot training

---

**Framework Version**: 4.0.0 - Clean LLM Testing Framework**  
**No Excel Dependencies** | **Structured Results** | **LLM Intelligence** | **Custom OpenAI Support**