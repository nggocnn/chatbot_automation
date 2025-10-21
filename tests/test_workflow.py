"""
All Workflows Test

Run all workflows in sequence with visible browser.
"""

import sys
import os
import logging
import time
from playwright.sync_api import sync_playwright

# Add parent directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Setup colored logging
from utils.logging import setup_colored_logging
setup_colored_logging()

from tests.base_tester import BaseTester, get_screen_size

logger = logging.getLogger(__name__)

def test_configuration():
    """Test all required configuration is working"""
    logger.info("=== Testing Configuration ===")
    
    required_vars = [
        "OPENAI_BASE_URL", "OPENAI_LLM_API_KEY", "OPENAI_LLM_MODEL",
        "OPENAI_EMBEDDING_API_KEY", "OPENAI_EMBEDDING_MODEL", "CHAT_URL"
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing: {', '.join(missing_vars)}")
        return False
    
    # Test connections
    try:
        from utils.similarity import test_embedding_setup
        from llm_framework.decision_engine import DecisionEngine
        
        embedding_ok = test_embedding_setup()
        llm_ok = False
        try:
            engine = DecisionEngine()
            llm_ok = engine.test_connection()
        except Exception as e:
            logger.error(f"LLM test failed: {e}")
        
        if embedding_ok and llm_ok:
            logger.info("All configurations working!")
            return True
        else:
            logger.error("Configuration issues detected")
            return False
            
    except Exception as e:
        logger.error(f"Configuration test failed: {e}")
        return False

def test_all_workflows_visible():
    """Run all workflows with visible browser"""
    # Configuration will be handled by BaseTester initialization
    
    # Get screen dimensions
    screen_width, screen_height = get_screen_size()
    browser_width = min(1400, int(screen_width * 0.7))
    browser_height = min(900, int(screen_height * 0.8))
    
    logger.info(f"Chatbot Testing - All Workflows")
    logger.info(f"Browser Size: {browser_width}x{browser_height}")
    
    # Get available workflows first
    tester = BaseTester()
    workflows = tester.prompt_manager.get_available_workflows()
    logger.info(f"Available Workflows ({len(workflows)}):")
    for i, workflow in enumerate(workflows, 1):
        logger.info(f"  {i}. {workflow}")
    
    # Run all workflows with separate browser instances
    results = {}
    workflow_results = []
    
    with sync_playwright() as playwright:
        for i, workflow_name in enumerate(workflows):
            logger.info(f"=== Running workflow {i+1}/{len(workflows)}: {workflow_name} ===")
            
            # Launch a new browser instance for each workflow
            logger.info(f"Launching new browser for {workflow_name}")
            browser = playwright.chromium.launch(
                headless=False,
                slow_mo=1000,
                args=[f"--window-size={browser_width},{browser_height}"]
            )
            
            try:
                context = browser.new_context(
                    viewport={"width": browser_width - 50, "height": browser_height - 100}
                )
                context.set_default_timeout(120000)
                page = context.new_page()
                
                # Initialize fresh tester for each workflow
                tester = BaseTester()
                tester.open_chat(page)
                
                result = tester.run_workflow_test(page, workflow_name)
                results[workflow_name] = result
                
                if result.get("success") and "workflow_result" in result:
                    workflow_results.append(result["workflow_result"])
                
                logger.info(f"Workflow {workflow_name} completed")
                
                # Keep browser open briefly for inspection
                if len(workflows) > 1:
                    logger.info(f"Keeping browser open for 10 seconds before next workflow")
                    for j in range(10, 0, -1):
                        print(f"  Next workflow in {j} seconds", end="\r")
                        time.sleep(1)
                    print()  # New line after countdown
                
            except Exception as e:
                logger.error(f"Error in workflow {workflow_name}: {e}")
                results[workflow_name] = {"success": False, "error": str(e)}
            
            finally:
                # Always close the browser instance
                browser.close()
                logger.info(f"Closed browser for {workflow_name}")
            
    # Create test suite summary after all workflows complete
    if workflow_results:
        suite_result = tester.result_manager.create_test_suite_result(workflow_results, "Seat Booking Tests")
        suite_path = tester.result_manager.save_test_suite_result(suite_result)
        
        logger.info(f"\n=== TEST SUITE COMPLETED ===")
        logger.info(f"Total: {suite_result.total_workflows}")
        logger.info(f"Passed: {suite_result.passed_workflows}")
        logger.info(f"Failed: {suite_result.failed_workflows}")
        logger.info(f"Success Rate: {suite_result.overall_pass_rate:.1%}")
        logger.info(f"Results: {suite_path}")
    
    logger.info(f"\nAll workflows completed! Each ran in its own browser instance.")

def run_single_workflow(workflow_name):
    """Run a single workflow with visible browser in its own dedicated browser instance"""
    # Get screen dimensions
    screen_width, screen_height = get_screen_size()
    browser_width = min(1200, int(screen_width * 0.6))
    browser_height = min(800, int(screen_height * 0.7))
    
    logger.info(f"=== {workflow_name.replace('_', ' ').title()} Test ===")
    logger.info(f"Browser Size: {browser_width}x{browser_height}")
    
    success = False
    
    with sync_playwright() as playwright:
        # Launch dedicated browser instance for this workflow
        logger.info(f"Launching new browser for {workflow_name}")
        browser = playwright.chromium.launch(
            headless=False,
            slow_mo=1200,
            args=[f"--window-size={browser_width},{browser_height}"]
        )
        
        try:
            context = browser.new_context(
                viewport={"width": browser_width - 50, "height": browser_height - 100}
            )
            context.set_default_timeout(120000)
            page = context.new_page()
            
            # Initialize fresh tester for this workflow
            tester = BaseTester()
            tester.open_chat(page)
            
            result = tester.run_workflow_test(page, workflow_name)
            
            if result.get("success"):
                summary = result["summary"]
                logger.info(f"\n=== {workflow_name.replace('_', ' ').title()} Results ===")
                logger.info(f"Status: {summary['status']}")
                logger.info(f"Turns: {summary['turns']}")
                logger.info(f"LLM Score: {summary['llm_score']:.2f}")
                logger.info(f"Embedding Score: {summary['embedding_score']:.2f}")
                logger.info(f"Overall Pass: {summary['overall_pass']}")
                logger.info(f"TEST COMPLETED SUCCESSFULLY")
                success = True
            else:
                logger.error(f"{workflow_name} test failed: {result.get('error')}")
                success = False
            
            # Keep browser open for inspection
            logger.info(f"Keeping browser open for 20 seconds for inspection")
            for i in range(20, 0, -1):
                print(f"  Closing browser in {i} seconds", end="\r")
                time.sleep(1)
            print()  # New line after countdown
            
        except Exception as e:
            logger.error(f"Error in {workflow_name}: {e}")
            success = False
            
        finally:
            # Always close the browser instance
            browser.close()
            logger.info(f"Browser closed for {workflow_name}. Success: {success}")
    
    return success

if __name__ == "__main__":
    import sys
    
    # Test configuration first
    logger.info("Starting Vietnamese Chatbot Automation Test Suite")
    
    if not test_configuration():
        logger.error("Configuration test failed. Please check your environment variables and API keys.")
        sys.exit(1)
    
    # Check if specific workflow is requested
    if len(sys.argv) >= 3 and sys.argv[1] == '--workflow':
        workflow_name = sys.argv[2]
        success = run_single_workflow(workflow_name)
        sys.exit(0 if success else 1)
    else:
        test_all_workflows_visible()
