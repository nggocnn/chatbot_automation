"""
Base Chatbot Tester

Core testing framework for seat booking chatbot testing.
"""

import os
import logging
import time
from datetime import datetime
from playwright.sync_api import Page
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup colored logging
from utils.logging import setup_colored_logging
setup_colored_logging()

# Framework imports
from llm_framework.decision_engine import DecisionEngine
from llm_framework.prompt_manager import PromptManager
from llm_framework.conversation_manager import ConversationManager
from llm_framework.result_manager import ResultManager

# Setup logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)

# Constants
BOT_MSG_SELECTOR = "div.markdown-view, div[role='article'], [data-testid='assistant-message']"



class BaseTester:
    """Base seat booking chatbot tester"""
    
    def __init__(self, headless=False):
        # Configuration
        self.model_name = os.getenv("OPENAI_LLM_MODEL", "GPT-4o-mini")
        self.api_key = os.getenv("OPENAI_LLM_API_KEY")
        self.max_expected_length = int(os.getenv("EXPECTED_RESPONSE_MAX_LENGTH", "200"))
        self.max_turns = int(os.getenv("MAX_TURNS_PER_WORKFLOW", "5"))
        self.headless = headless
        
        # Initialize components
        self.prompt_manager = PromptManager()
        self.decision_engine = DecisionEngine(
            model_name=self.model_name,
            api_key=self.api_key,
            max_expected_length=self.max_expected_length
        )
        self.conversation_manager = ConversationManager(self.prompt_manager)
        self.result_manager = ResultManager(os.getenv("RESULT_PATH", "data/test_results.json"))
        
        # Test configuration
        self.test_config = {
            "model": self.model_name,
            "max_turns": self.max_turns,
            "language_support": True,
            "seat_booking_domain": True,
            "headless": self.headless
        }
        
        mode = "headless" if self.headless else "visible"
        logger.info(f"Tester initialized - Model: {self.model_name} ({mode} mode)")
    
    def get_browser_config(self):
        """Get browser configuration based on mode"""
        if self.headless:
            return {
                "headless": True,
                "args": [
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-web-security"
                ]
            }
        else:
            # Get screen dimensions for visible mode
            screen_width, screen_height = get_screen_size()
            browser_width = min(1400, int(screen_width * 0.7))
            browser_height = min(900, int(screen_height * 0.8))
            return {
                "headless": False,
                "slow_mo": 1000,
                "args": [f"--window-size={browser_width},{browser_height}"]
            }

    def open_chat(self, page: Page):
        """Open and initialize the chat interface"""
        chat_url = os.getenv("CHAT_URL")
        if not chat_url:
            raise RuntimeError("CHAT_URL not configured")
        
        mode = "headless" if self.headless else "visible"
        logger.info(f"Opening chat ({mode}): {chat_url}")
        try:
            page.goto(chat_url, wait_until="networkidle", timeout=60000)
        except Exception as e:
            logger.warning(f"Page load timeout, continuing anyway: {e}")
            page.goto(chat_url, wait_until="domcontentloaded", timeout=30000)
        
        # Wait for chat interface with more selectors
        selectors_to_try = [
            "textarea",
            "[role='textbox']", 
            "[contenteditable='true']",
            "input[type='text']",
            ".chat-input",
            "#message-input"
        ]
        
        interface_found = False
        for selector in selectors_to_try:
            try:
                page.wait_for_selector(selector, timeout=10000)
                logger.info(f"Found chat interface: {selector}")
                interface_found = True
                break
            except:
                continue
        
        if not interface_found:
            logger.warning("Could not find standard chat interface, proceeding anyway")
        
        # Debug page structure
        logger.info("Analyzing page structure...")
        self.debug_page_structure(page)
        
        try:
            self._wait_for_initial_greeting(page)
            logger.info("Chat interface ready")
        except Exception as e:
            logger.warning(f"Initial greeting timeout: {e}")
            logger.warning("Proceeding with test anyway")
    
    def debug_page_structure(self, page: Page):
        """Debug method to analyze page structure"""
        logger.info("=== PAGE STRUCTURE ANALYSIS ===")
        logger.info(f"Title: {page.title()}")
        logger.info(f"URL: {page.url}")
        
        try:
            # Look for any form elements
            forms = page.locator("form").all()
            logger.info(f"Found {len(forms)} form elements")
            
            # Look for any interactive elements
            inputs = page.locator("input, textarea, [contenteditable], [role='textbox']").all()
            logger.info(f"Found {len(inputs)} interactive elements")
            
            for i, element in enumerate(inputs[:10]):  # First 10
                try:
                    tag = element.evaluate("el => el.tagName.toLowerCase()")
                    attrs = {
                        'tag': tag,
                        'type': element.get_attribute('type'),
                        'placeholder': element.get_attribute('placeholder'),
                        'class': element.get_attribute('class'),
                        'id': element.get_attribute('id'),
                        'role': element.get_attribute('role'),
                        'visible': element.is_visible(),
                        'enabled': element.is_enabled()
                    }
                    logger.info(f"Element {i+1}: {attrs}")
                except Exception as e:
                    logger.debug(f"Error analyzing element {i+1}: {e}")
                    
        except Exception as e:
            logger.error(f"Error in page structure analysis: {e}")
        
        logger.info("=== END PAGE ANALYSIS ===")

    def _wait_for_initial_greeting(self, page: Page, timeout_ms: int = 45000):
        """Wait for chatbot's initial greeting"""
        page.wait_for_selector(BOT_MSG_SELECTOR, timeout=timeout_ms)
        first_reply = page.locator(BOT_MSG_SELECTOR).last
        
        # Wait for text to stabilize
        deadline = time.time() + timeout_ms / 1000
        last_text = ""
        
        while time.time() < deadline:
            time.sleep(0.5)
            current_text = first_reply.text_content() or ""
            if current_text == last_text and len(current_text) > 10:
                break
            last_text = current_text
        
        logger.debug("Initial greeting stabilized")
    
    def _send_message_and_get_reply(self, page: Page, message: str) -> tuple[str, int]:
        """Send a message and get the chatbot's reply with timing"""
        # Find chat input with comprehensive selectors
        input_selectors = [
            "textarea.box-enter-msg",
            "textarea[placeholder*='message' i]",
            "[role='textbox']",
            "[contenteditable='true']",
            "textarea",
            "input[type='text']",
            ".chat-input",
            "#message-input",
            ".message-input",
            "input[placeholder*='message' i]",
            ".input-field textarea",
            ".chat-container textarea",
            ".message-container input"
        ]
        
        input_box = None
        logger.debug("Searching for chat input element...")
        
        # Debug: Log page title and URL for context
        logger.debug(f"Page title: {page.title()}")
        logger.debug(f"Page URL: {page.url}")
        
        for i, selector in enumerate(input_selectors):
            try:
                elements = page.locator(selector)
                count = elements.count()
                logger.debug(f"Selector {i+1}/{len(input_selectors)} '{selector}': found {count} elements")
                
                if count > 0:
                    # Check if element is visible and enabled
                    first_element = elements.first
                    if first_element.is_visible() and first_element.is_enabled():
                        input_box = first_element
                        logger.info(f"Found chat input using selector: {selector}")
                        break
                    else:
                        logger.debug(f"Element found but not visible/enabled for selector: {selector}")
            except Exception as e:
                logger.debug(f"Error checking selector '{selector}': {e}")
                continue
        
        if not input_box:
            # Debug: Try to log page structure
            logger.error("Could not find chat input element. Page structure analysis:")
            try:
                # Check for common input patterns
                all_inputs = page.locator("input").all()
                logger.debug(f"Found {len(all_inputs)} input elements")
                for i, inp in enumerate(all_inputs[:10]):  # Limit to first 10
                    try:
                        attrs = {
                            'type': inp.get_attribute('type'),
                            'placeholder': inp.get_attribute('placeholder'),
                            'class': inp.get_attribute('class'),
                            'id': inp.get_attribute('id'),
                            'visible': inp.is_visible()
                        }
                        logger.debug(f"Input {i+1}: {attrs}")
                    except:
                        pass
                
                all_textareas = page.locator("textarea").all()
                logger.debug(f"Found {len(all_textareas)} textarea elements")
                for i, ta in enumerate(all_textareas[:5]):  # Limit to first 5
                    try:
                        attrs = {
                            'placeholder': ta.get_attribute('placeholder'),
                            'class': ta.get_attribute('class'),
                            'id': ta.get_attribute('id'),
                            'visible': ta.is_visible()
                        }
                        logger.debug(f"Textarea {i+1}: {attrs}")
                    except:
                        pass
            except Exception as debug_error:
                logger.debug(f"Error in page structure analysis: {debug_error}")
            
            raise RuntimeError("Could not find chat input element")
        
        # Count existing messages
        bot_msgs = page.locator(BOT_MSG_SELECTOR)
        before_count = bot_msgs.count()
        
        # Send message
        start_time = time.time()
        input_box.click()
        input_box.fill(message)
        page.keyboard.press("Enter")
        
        # Wait for new response
        try:
            page.wait_for_selector(BOT_MSG_SELECTOR, timeout=45000)  # Reduced from 60s
        except Exception as e:
            logger.warning(f"Timeout waiting for bot response: {e}")
            return "[TIMEOUT: No response received]", 45000
        
        # Wait for message count
        deadline = time.time() + 30  # Reduced from 60s
        while time.time() < deadline:
            if bot_msgs.count() > before_count:
                break
            time.sleep(0.2)
        else:
            logger.warning("Timeout waiting for message count to increase")
            return "[TIMEOUT: Message count didn't increase]", int((time.time() - start_time) * 1000)
        
        # Get latest message and wait for stabilization
        latest_msg = bot_msgs.last
        response_text = ""
        
        stabilization_attempts = 25  # Reduced from 50 (Max 5 seconds instead of 10)
        for attempt in range(stabilization_attempts):
            time.sleep(0.2)
            current_text = latest_msg.text_content() or ""
            if current_text == response_text and len(current_text) > 10:
                break
            response_text = current_text
            
            # Early exit if we have a reasonable response
            if len(current_text) > 20 and attempt > 10:
                response_text = current_text
                break
        
        response_time_ms = int((time.time() - start_time) * 1000)
        return response_text, response_time_ms
    
    def run_workflow_test(self, page: Page, workflow_name: str) -> dict:
        """Run a complete workflow test"""
        import uuid
        
        test_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        logger.info(f"Testing workflow: {workflow_name}")
        logger.info(f"Test ID: {test_id}")
        
        # Open chat interface first
        self.open_chat(page)
        
        # Start conversation session
        session_id = self.conversation_manager.start_workflow_test(workflow_name)
        conversation_turns = []
        
        try:
            conversation_state = self.conversation_manager.get_conversation_state(session_id)
            total_objectives = len(conversation_state.pending_objectives)
            
            logger.info(f"Objectives: {total_objectives}")
            
            # Main conversation loop with timeout protection
            loop_start_time = time.time()
            max_loop_duration = 300  # 5 minutes total timeout
            
            for turn in range(self.max_turns):
                # Check overall timeout
                if time.time() - loop_start_time > max_loop_duration:
                    logger.warning(f"Workflow timeout after {max_loop_duration} seconds, forcing completion")
                    break
                
                logger.info(f"Turn {turn + 1}/{self.max_turns}")
                
                try:
                    # Create context for LLM
                    context_prompt = self.prompt_manager.create_conversation_context_prompt(
                        workflow_name=workflow_name,
                        conversation_history=conversation_state.conversation_history,
                        current_state=f"Turn {turn + 1}, Phase: {conversation_state.booking_phase.value}"
                    )
                    
                    # Get LLM decision
                    decision, expected_response = self.decision_engine.decide_next_action_with_expected(
                        context_prompt, conversation_state
                    )
                    
                    logger.info(f"Decision: {decision.action_type}")
                    
                    if decision.action_type == "send_message":
                        user_message = decision.message
                        logger.info(f"User: {user_message}")
                        
                        # Send message and get response
                        try:
                            chatbot_response, response_time = self._send_message_and_get_reply(page, user_message)
                            logger.info(f"Bot: {chatbot_response}")  # Truncate long responses in log
                        except Exception as e:
                            logger.error(f"Failed to get chatbot response: {e}")
                            chatbot_response = "[ERROR: No response received]"
                            response_time = 60000  # Mark as timeout
                        
                        # Validate response
                        validation_criteria = self.prompt_manager.get_validation_criteria()
                        validation = self.decision_engine.validate_with_expected_comparison(
                            context_prompt, user_message, chatbot_response,
                            expected_response, validation_criteria
                        )
                        
                        logger.info(f"Validation: {validation.result} ({validation.score:.2f})")
                        
                        # Create conversation turn
                        turn_data = self.result_manager.create_conversation_turn(
                            turn_number=turn + 1,
                            user_request=user_message,
                            chatbot_response=chatbot_response,
                            expected_response=expected_response,
                            llm_validation={
                                "result": validation.result,
                                "score": validation.score,
                                "reasoning": validation.reasoning,
                                "confidence": decision.confidence
                            },
                            response_time_ms=response_time
                        )
                        
                        conversation_turns.append(turn_data)
                        
                        # Update conversation state
                        self.conversation_manager.add_conversation_turn(
                            session_id, user_message, chatbot_response,
                            validation_result={
                                "result": validation.result,
                                "score": validation.score,
                                "reasoning": validation.reasoning,
                                "embedding_score": turn_data.embedding_similarity_score
                            }
                        )
                        
                        # Handle completed objectives
                        if decision.completed_objective:
                            self.conversation_manager.complete_objective(session_id, decision.completed_objective)
                        
                        conversation_state = self.conversation_manager.get_conversation_state(session_id)
                        
                        # Show booking progress
                        booking_status = conversation_state.booking_request.get_completion_status()
                        logger.info(f"Progress: {booking_status['completion_percentage']:.1%}")
                    
                    elif decision.action_type == "complete_workflow":
                        logger.info(f"Workflow completed: {decision.reasoning}")
                        break
                    elif decision.action_type == "fail_test":
                        logger.error(f"Workflow failed: {decision.reasoning}")
                        break
                    else:
                        logger.warning(f"Unknown action type: {decision.action_type}, continuing...")
                    
                    # Check completion conditions
                    booking_status = conversation_state.booking_request.get_completion_status()
                    if booking_status["is_complete"] and not conversation_state.pending_objectives:
                        logger.info("Booking completed successfully!")
                        break
                    
                    # Force completion if we're on the last turn
                    if turn == self.max_turns - 1:
                        logger.warning(f"Reached max turns ({self.max_turns}), forcing workflow completion")
                        break
                        
                except Exception as e:
                    logger.error(f"Error in turn {turn + 1}: {e}")
                    # Continue to next turn instead of failing completely
                    continue
            
            # Create final result
            end_time = datetime.now()
            execution = self.conversation_manager.complete_session(session_id, "completed")
            
            workflow_result = self.result_manager.create_workflow_result(
                test_id=test_id,
                workflow_name=workflow_name,
                turns=conversation_turns,
                completed_objectives=execution.objectives_completed,
                failed_objectives=[obj["objective"] if isinstance(obj, dict) else obj for obj in execution.objectives_failed],
                total_objectives=total_objectives,
                start_time=start_time,
                end_time=end_time,
                test_config=self.test_config
            )
            
            # Save result
            self.result_manager.save_workflow_result(workflow_result)
            
            logger.info(f"Test completed!")
            logger.info(f"Status: {workflow_result.test_status}")
            logger.info(f"LLM Score: {workflow_result.overall_llm_validation_score:.2f}")
            logger.info(f"Embedding: {workflow_result.overall_embedding_score:.2f}")
            
            return {
                "success": True,
                "workflow_result": workflow_result,
                "summary": {
                    "status": workflow_result.test_status,
                    "turns": workflow_result.total_turns,
                    "embedding_score": workflow_result.overall_embedding_score,
                    "llm_score": workflow_result.overall_llm_validation_score,
                    "overall_pass": workflow_result.overall_pass
                }
            }
            
        except Exception as e:
            logger.error(f"Error in workflow test: {e}")
            
            # Take error screenshot
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            page.screenshot(path=f"data/error_{workflow_name}_{timestamp}.png", full_page=True)
            
            return {
                "success": False,
                "error": str(e),
                "workflow_name": workflow_name,
                "test_id": test_id
            }

def get_screen_size():
    """Get screen dimensions for browser sizing"""
    try:
        import tkinter as tk
        root = tk.Tk()
        width = root.winfo_screenwidth()
        height = root.winfo_screenheight()
        root.destroy()
        return width, height
    except:
        return 1920, 1080  # Default fallback