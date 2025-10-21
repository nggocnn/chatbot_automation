# Chatbot Automation Testing Framework

## Overview

An intelligent, LLM-powered chatbot testing framework specifically designed for Vietnamese seat booking chatbots. The framework uses OpenAI GPT models for intelligent conversation generation and validation, with Playwright for browser automation.

## Key Features

- **LLM-Driven Testing**: Intelligent conversation generation using OpenAI GPT-4o-mini
- **Workflow-Based Testing**: Structured test scenarios for seat booking, search, and return workflows
- **Browser Automation**: Playwright integration for real chatbot interface testing
- **Multi-Dimensional Scoring**: LLM validation + semantic embedding similarity
- **Vietnamese Language Support**: Optimized for Vietnamese seat booking chatbots
- **Comprehensive Results**: Detailed JSON reports with conversation analytics
- **Headless & Visible Modes**: Support for both automated and manual testing
- **Real-time Analysis**: Live conversation state tracking and progress monitoring

## Project Structure

```
chatbot_automation/
├── llm_framework/                     # Core LLM framework
│   ├── __init__.py
│   ├── conversation_manager.py        # Conversation state & session management
│   ├── decision_engine.py             # LLM decision making & validation
│   ├── language_utils.py              # Vietnamese language processing
│   ├── prompt_manager.py              # Prompt template management
│   ├── result_manager.py              # Test result processing & scoring
│   └── seat_booking_models.py         # Domain-specific models
├── prompts/                           # LLM prompt templates
│   ├── root_context/
│   │   └── chatbot_description.txt    # Chatbot system description
│   ├── templates/                     # Reusable prompt templates
│   │   ├── chatbot_description_template.txt
│   │   ├── response_criteria_template.txt
│   │   └── workflow_template.txt
│   ├── validation/
│   │   └── response_criteria.txt      # Response validation criteria
│   └── workflows/                     # Test workflow scenarios
│       ├── booking_workflow.txt       # Seat booking workflow
│       ├── return_seats_workflow.txt  # Seat return workflow
│       └── search_available_seats_workflow.txt
├── tests/                             # Test framework
│   ├── base_tester.py                 # Core testing framework
│   ├── test_booking_workflow.py       # Individual workflow tests
│   ├── test_return_workflow.py
│   ├── test_search_workflow.py
│   ├── test_workflow.py               # Main test runner
│   └── test_headless_runner.py        # Headless test wrapper
├── utils/                             # Utility modules
│   ├── logging.py                     # Colored logging setup
│   └── similarity.py                  # Embedding similarity calculations
├── data/                              # Test results & output
│   └── test_results.json              # Test execution results
├── requirements.txt                   # Python dependencies
├── setup.py                           # Project setup script
└── README.md                          # This file
```

## Installation & Setup

### 1. Prerequisites

```bash
# Python 3.10+ required
python --version

# Clone or download the project
cd chatbot_automation
```

### 2. Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Install Playwright browsers for UI automation
playwright install chromium

# Or use the automated setup
python setup.py
```

### 3. Environment Configuration

Create a `.env` file with your configuration:

```bash
# Chatbot Configuration
CHAT_URL=https://agents.fpt.ai/live-chat/chat?tenant_id=YOUR_TENANT&bot_code=YOUR_BOT

# OpenAI Configuration (Custom Base URL)
OPENAI_BASE_URL=https://your-openai-api.com
OPENAI_LLM_API_KEY=your_llm_api_key
OPENAI_LLM_MODEL=GPT-4o-mini
OPENAI_EMBEDDING_API_KEY=your_embedding_api_key  
OPENAI_EMBEDDING_MODEL=text-embedding-3-small

# Test Configuration
RESULT_PATH=data/test_results.json
EXPECTED_RESPONSE_MAX_LENGTH=200
MAX_TURNS_PER_WORKFLOW=5
LOG_LEVEL=INFO
```

## Quick Start

### 1. Test Configuration

```bash
# Verify all configurations are working
python tests/test_workflow.py --config-test
```

### 2. Run Individual Workflow Tests

```bash
# Test booking workflow (visible browser)
python tests/test_booking_workflow.py

# Test search workflow (headless)
python tests/test_search_workflow.py --headless

# Test return workflow
python tests/test_return_workflow.py
```

### 3. Run All Workflows

```bash
# Run all workflows (headless mode)
python tests/test_workflow.py --headless

# Run all workflows (visible browser for debugging)
python tests/test_workflow.py

# Run specific workflow
python tests/test_workflow.py --workflow booking_workflow --headless
```

### 4. Simplified Headless Testing

```bash
# Run all tests in headless mode
python tests/test_headless_runner.py
```

## Test Results Structure

Each test execution produces detailed JSON results:

```json
{
  "test_id": "ad612de5-ba7d-400a-8251-9a94be092930",
  "workflow_name": "booking_workflow", 
  "test_status": "failed",
  "start_time": "2025-10-21T10:30:00",
  "end_time": "2025-10-21T10:32:45",
  "duration_seconds": 165.2,
  "conversation_turns": [
    {
      "turn_number": 1,
      "user_request": "Xin chào, tôi cần đặt chỗ cho nhân viên EMP001",
      "chatbot_response": "Để đặt chỗ cho nhân viên EMP001, bạn cần cung cấp thông tin về người yêu cầu đặt chỗ",
      "expected_response": "Chào mừng bạn! Tôi sẽ hỗ trợ đặt chỗ cho nhân viên EMP001",
      "embedding_similarity_score": 0.82,
      "llm_validation_score": 0.60,
      "llm_validation_reasoning": "Response requests additional info but lacks welcoming tone",
      "response_time_ms": 1200,
      "timestamp": "2025-10-21T10:30:15"
    }
  ],
  "total_turns": 5,
  "overall_embedding_score": 0.65,
  "overall_llm_validation_score": 0.50,
  "conversation_coherence_score": 0.72,
  "workflow_completion_score": 0.50,
  "completed_objectives": ["Thu thập thông tin account", "Thu thập thông tin ghế"],
  "failed_objectives": ["Xác nhận đặt chỗ thành công", "Cung cấp mã xác nhận"],
  "overall_pass": false
}
```

## Framework Architecture

### 1. **Workflow Initialization**

- Loads workflow scenario from `prompts/workflows/`
- Extracts objectives and conversation phases
- Initializes LLM decision engine and conversation manager
- Opens chat interface using Playwright browser automation

### 2. **Intelligent Conversation**

- LLM analyzes conversation context and decides next user action
- Generates expected ideal response for comparison
- Sends message to chatbot via browser automation
- Captures actual response with timing measurements

### 3. **Multi-Dimensional Validation**

- **Embedding Similarity**: Semantic comparison using OpenAI embeddings
- **LLM Validation**: Contextual quality assessment with detailed reasoning
- **Conversation Coherence**: Flow and progression analysis across turns
- **Objective Completion**: Workflow goal achievement tracking

### 4. **Comprehensive Results**

- Structured conversation turn data with multiple metrics
- Real-time progress monitoring and phase tracking
- Detailed failure analysis and improvement suggestions
- Machine-readable JSON format for integration and analysis

## Scoring Metrics

### **Embedding Similarity Score (0.0-1.0)**

- Measures semantic similarity between actual and expected responses
- Uses OpenAI text-embedding-3-small model
- Robust to paraphrasing - rewards meaning over exact wording

### **LLM Validation Score (0.0-1.0)**

- Contextual quality assessment by GPT-4o-mini
- Considers relevance, accuracy, tone, and completeness
- Provides detailed reasoning for scores and improvement suggestions

### **Conversation Coherence Score (0.0-1.0)**

- Measures conversation flow quality over multiple turns
- Tracks improvement or degradation in response quality
- Rewards consistent high-quality interactions

### **Workflow Completion Score (0.0-1.0)**

- Percentage of workflow objectives successfully completed
- Based on LLM assessment of conversation progress
- Key indicator of chatbot's ability to guide users through processes

## Customization

### **Add New Workflows**

Create `prompts/workflows/your_workflow.txt`:

```text
QUY TRÌNH: [WORKFLOW NAME]

MÔ TẢ CHUNG: 
[Describe the workflow purpose and context]

CÁC GIAI ĐOẠN CHÍNH:

GIAI ĐOẠN 1: [PHASE NAME]
Mô tả: [Phase description]
- [Action 1]
- [Action 2]

GIAI ĐOẠN 2: [PHASE NAME]
Mô tả: [Phase description]
- [Action 1]
- [Action 2]

Tiêu chí hoàn thành:
- [Success criteria]
```

### **Customize Response Validation**

Edit `prompts/validation/response_criteria.txt` to define your quality standards.

### **Adjust Configuration**

Modify `.env` file settings:

- `MAX_TURNS_PER_WORKFLOW`: Conversation length limit
- `EXPECTED_RESPONSE_MAX_LENGTH`: Expected response size
- `LOG_LEVEL`: DEBUG for detailed logs, INFO for normal operation

## Troubleshooting

### **Common Issues**

1. **"CHAT_URL not configured"**
   - Ensure `.env` file contains valid `CHAT_URL`
   - Verify chatbot URL is accessible

2. **"Could not find chat input element"**

   - Chat interface selectors may have changed
   - Check if chatbot page loads correctly
   - Verify textarea elements are present and visible

3. **"OpenAI API connection failed"**
   - Check `OPENAI_BASE_URL` and API keys in `.env`
   - Verify custom OpenAI endpoint is accessible
   - Test with configuration validation

4. **Low embedding scores**
   - Review expected response generation in prompts
   - Adjust `EXPECTED_RESPONSE_MAX_LENGTH` setting
   - Check if embedding model is working correctly

5. **Playwright browser issues**
   - Ensure `playwright install chromium` was run
   - Check if browser automation is blocked
   - Try visible mode first for debugging

### **Debug Mode**

```bash
# Enable detailed logging
export LOG_LEVEL=DEBUG
python tests/test_workflow.py --workflow booking_workflow
```

### **Configuration Testing**

```bash
# Test all configurations
python tests/test_workflow.py --config-test

# Test specific components
python -c "from utils.similarity import test_embedding_setup; test_embedding_setup()"
```

## Advanced Usage

### **Continuous Integration**

```bash
# Headless testing for CI/CD
python tests/test_headless_runner.py

# Generate test reports
python tests/test_workflow.py --headless --workflow all > test_report.log
```

### **Custom Prompt Engineering**

The framework uses structured prompts for different components:

- **Workflow Prompts**: Define test scenarios and objectives
- **Response Criteria**: Set validation standards
- **Context Templates**: Provide conversation context to LLM
- **Validation Templates**: Structure LLM evaluation prompts

### **Result Analysis**

```bash
# View latest results
cat data/test_results.json | jq '.conversation_turns[] | {turn: .turn_number, score: .llm_validation_score}'

# Extract specific metrics
python -c "
import json
with open('data/test_results.json') as f:
    data = json.load(f)
    print(f'Overall Score: {data.get(\"overall_llm_validation_score\", 0):.2f}')
"
```

## Framework Benefits

- **Domain-Specific**: Optimized for Vietnamese seat booking chatbots
- **AI-Powered**: Uses latest OpenAI models for intelligent testing
- **Adaptive**: Tests adapt based on actual chatbot behavior
- **Comprehensive**: Multiple scoring dimensions and detailed analytics
- **Scalable**: Easy to add new workflows and scenarios
- **Transparent**: Detailed reasoning and feedback for every interaction
- **Efficient**: Automated browser testing with configurable modes

## Technical Specifications

- **Python**: 3.10+
- **Browser Automation**: Playwright (Chromium)
- **LLM Provider**: OpenAI GPT-4o-mini
- **Embeddings**: OpenAI text-embedding-3-small
- **Output Format**: JSON
- **Language Support**: Vietnamese + English
- **Testing Modes**: Headless & Visible browser
- **Concurrent Testing**: Session-based isolation

---

**Framework Version**: 2.0.0  
**Vietnamese Seat Booking Specialist** | **LLM-Powered** | **Workflow-Based** | **Multi-Dimensional Scoring**
