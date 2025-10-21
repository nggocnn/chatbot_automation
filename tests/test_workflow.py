"""
All Workflows Test

Run all workflows in sequence with configurable browser mode.
"""

import sys
import os
import logging
import time
import argparse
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

def test_all_workflows(headless=False):
    """Run all workflows with configurable browser mode"""
    
    # Get available workflows first
    tester = BaseTester(headless=headless)
    workflows = tester.prompt_manager.get_available_workflows()
    
    mode = "headless" if headless else "visible"
    logger.info(f"Chatbot Testing - All Workflows ({mode} mode)")
    logger.info(f"Available Workflows ({len(workflows)}):")
    for i, workflow in enumerate(workflows, 1):
        logger.info(f"  {i}. {workflow}")
    
    # Run all workflows with separate browser instances
    results = {}
    workflow_results = []
    
    with sync_playwright() as playwright:
        for i, workflow_name in enumerate(workflows):
            logger.info(f"=== Running workflow {i+1}/{len(workflows)}: {workflow_name} ===")
            
            # Create tester for this workflow
            workflow_tester = BaseTester(headless=headless)
            browser_config = workflow_tester.get_browser_config()
            
            # Launch a new browser instance for each workflow
            logger.info(f"Launching browser for {workflow_name} ({mode})")
            browser = playwright.chromium.launch(**browser_config)
            
            try:
                # Set viewport based on mode
                viewport_config = {'width': 1280, 'height': 720}
                if not headless:
                    screen_width, screen_height = get_screen_size()
                    browser_width = min(1400, int(screen_width * 0.7))
                    browser_height = min(900, int(screen_height * 0.8))
                    viewport_config = {"width": browser_width - 50, "height": browser_height - 100}
                
                context = browser.new_context(viewport=viewport_config)
                page = context.new_page()
                
                try:
                    # Run the workflow test
                    result = workflow_tester.run_workflow_test(page, workflow_name)
                    results[workflow_name] = result
                    workflow_results.append(result)
                    
                    logger.info(f"Workflow {workflow_name} completed")
                    
                    # Extract scores from the nested result structure
                    if result.get('success') and 'workflow_result' in result:
                        workflow_result = result['workflow_result']
                        status = workflow_result.test_status
                        llm_score = workflow_result.overall_llm_validation_score
                        embedding_score = workflow_result.overall_embedding_score
                    else:
                        status = result.get('test_status', 'unknown')
                        llm_score = result.get('overall_llm_validation_score', 0)
                        embedding_score = result.get('overall_embedding_score', 0)
                    
                    logger.info(f"Status: {status}")
                    logger.info(f"LLM Score: {llm_score:.2f}")
                    logger.info(f"Embedding: {embedding_score:.2f}")
                    
                    # Keep browser open for a bit to see results (only in visible mode)
                    if not headless and status != 'passed':
                        logger.info("Keeping browser open for 10 seconds to review...")
                        countdown_message = ""
                        for remaining in range(10, 0, -1):
                            new_message = f"  Next workflow in {remaining} seconds"
                            if new_message != countdown_message:
                                logger.info(new_message)
                                countdown_message = new_message
                            time.sleep(1)
                        
                except Exception as e:
                    logger.error(f"Error running workflow {workflow_name}: {e}")
                    # Create error result
                    error_result = {
                        "workflow_name": workflow_name,
                        "test_status": "error",
                        "error_message": str(e),
                        "overall_llm_validation_score": 0.0,
                        "overall_embedding_score": 0.0
                    }
                    results[workflow_name] = error_result
                    workflow_results.append(error_result)
                
                finally:
                    context.close()
                
            except Exception as e:
                logger.error(f"Browser error for {workflow_name}: {e}")
                
            finally:
                browser.close()
                logger.info(f"Closed browser for {workflow_name}")
                
            # Brief pause between workflows 
            if i < len(workflows) - 1:
                pause_time = 1 if headless else 3
                logger.info(f"Pausing {pause_time} seconds before next workflow")
                time.sleep(pause_time)
    
    # Save test suite results
    try:
        from llm_framework.result_manager import ResultManager
        result_manager = ResultManager()
        suite_result = result_manager.save_test_suite_results(workflow_results, f"Test Suite ({mode})")
        logger.info(f"Results saved: {suite_result}")
    except Exception as e:
        logger.error(f"Error saving results: {e}")
    
    # Generate summary
    logger.info("\n" + "="*60)
    logger.info(f"TEST SUITE SUMMARY ({mode.upper()})")
    logger.info("="*60)
    
    total_workflows = len(workflow_results)
    passed_workflows = len([r for r in workflow_results if r.get('test_status') == 'passed'])
    failed_workflows = len([r for r in workflow_results if r.get('test_status') == 'failed'])
    error_workflows = len([r for r in workflow_results if r.get('test_status') == 'error'])
    
    logger.info(f"Total: {total_workflows}")
    logger.info(f"Passed: {passed_workflows}")
    logger.info(f"Failed: {failed_workflows}")
    logger.info(f"Errors: {error_workflows}")
    
    success_rate = (passed_workflows / total_workflows * 100) if total_workflows > 0 else 0
    logger.info(f"Success Rate: {success_rate:.1f}%")
    
    logger.info("All workflows completed!")
    
    return success_rate > 0

def run_single_workflow(workflow_name, headless=False):
    """Run a single workflow with configurable browser mode"""
    
    mode = "headless" if headless else "visible"
    logger.info(f"=== Running Single Workflow ({mode}): {workflow_name} ===")
    
    with sync_playwright() as playwright:
        tester = BaseTester(headless=headless)
        browser_config = tester.get_browser_config()
        
        browser = playwright.chromium.launch(**browser_config)
        
        try:
            viewport_config = {'width': 1280, 'height': 720}
            if not headless:
                screen_width, screen_height = get_screen_size()
                browser_width = min(1400, int(screen_width * 0.7))
                browser_height = min(900, int(screen_height * 0.8))
                viewport_config = {"width": browser_width, "height": browser_height}
            
            context = browser.new_context(viewport=viewport_config)
            page = context.new_page()
            
            result = tester.run_workflow_test(page, workflow_name)
            
            # Extract scores from the nested result structure
            if result.get('success') and 'workflow_result' in result:
                workflow_result = result['workflow_result']
                status = workflow_result.test_status
                llm_score = workflow_result.overall_llm_validation_score
                embedding_score = workflow_result.overall_embedding_score
            else:
                status = result.get('test_status', 'unknown')
                llm_score = result.get('overall_llm_validation_score', 0)
                embedding_score = result.get('overall_embedding_score', 0)
            
            logger.info(f"Workflow completed: {status}")
            logger.info(f"LLM Score: {llm_score:.2f}")
            logger.info(f"Embedding Score: {embedding_score:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error: {e}")
            return None
        finally:
            browser.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chatbot Workflow Test Suite")
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--workflow', help='Run specific workflow only')
    
    args = parser.parse_args()
    
    logger.info("Starting Chatbot Automation Test Suite")
    
    # Test configuration first
    if not test_configuration():
        logger.error("Configuration test failed. Please check your environment variables and API keys.")
        sys.exit(1)
    
    # Check if specific workflow requested
    if args.workflow:
        logger.info(f"Running single workflow: {args.workflow}")
        result = run_single_workflow(args.workflow, headless=args.headless)
        if result and result.get('test_status') == 'passed':
            logger.info("Single workflow test passed successfully")
            sys.exit(0)
        else:
            logger.error("Single workflow test failed")
            sys.exit(1)
    else:
        # Run all workflows
        success = test_all_workflows(headless=args.headless)
        
        if success:
            logger.info("Test suite completed with some successes")
            sys.exit(0)
        else:
            logger.warning("Test suite completed - check individual results")
            sys.exit(1)