"""
Return Seats Workflow Test

Test the return seats workflow with both headless and visible modes.
"""

import sys
import os
import logging
from playwright.sync_api import sync_playwright

# Add parent directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Setup colored logging
from utils.logging import setup_colored_logging
setup_colored_logging()

from tests.base_tester import BaseTester

logger = logging.getLogger(__name__)

def test_return_workflow_visible():
    """Test return workflow with visible browser"""
    
    logger.info("=== Testing Return Seats Workflow (Visible) ===")
    
    with sync_playwright() as playwright:
        tester = BaseTester(headless=False)
        browser_config = tester.get_browser_config()
        
        browser = playwright.chromium.launch(**browser_config)
        
        try:
            context = browser.new_context(
                viewport={'width': 1400, 'height': 900}
            )
            page = context.new_page()
            
            result = tester.run_workflow_test(page, "return_seats_workflow")
            
            logger.info(f"Test Status: {result.get('test_status', 'unknown')}")
            logger.info(f"LLM Score: {result.get('overall_llm_validation_score', 0):.2f}")
            logger.info(f"Embedding Score: {result.get('overall_embedding_score', 0):.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"Test failed: {e}")
            return None
        finally:
            browser.close()

def test_return_workflow_headless():
    """Test return workflow with headless browser"""
    
    logger.info("=== Testing Return Seats Workflow (Headless) ===")
    
    with sync_playwright() as playwright:
        tester = BaseTester(headless=True)
        browser_config = tester.get_browser_config()
        
        browser = playwright.chromium.launch(**browser_config)
        
        try:
            context = browser.new_context(
                viewport={'width': 1280, 'height': 720}
            )
            page = context.new_page()
            
            result = tester.run_workflow_test(page, "return_seats_workflow")
            
            logger.info(f"Test Status: {result.get('test_status', 'unknown')}")
            logger.info(f"LLM Score: {result.get('overall_llm_validation_score', 0):.2f}")
            logger.info(f"Embedding Score: {result.get('overall_embedding_score', 0):.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"Test failed: {e}")
            return None
        finally:
            browser.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Return Seats Workflow Test")
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--visible', action='store_true', help='Run in visible mode')
    
    args = parser.parse_args()
    
    if args.headless:
        result = test_return_workflow_headless()
    elif args.visible:
        result = test_return_workflow_visible()
    else:
        # Default: run both
        logger.info("Running both visible and headless tests")
        
        logger.info("1. Running visible test...")
        visible_result = test_return_workflow_visible()
        
        logger.info("2. Running headless test...")
        headless_result = test_return_workflow_headless()
        
        # Compare results
        if visible_result and headless_result:
            logger.info("\n=== Comparison ===")
            logger.info(f"Visible - Status: {visible_result.get('test_status')}, LLM: {visible_result.get('overall_llm_validation_score', 0):.2f}")
            logger.info(f"Headless - Status: {headless_result.get('test_status')}, LLM: {headless_result.get('overall_llm_validation_score', 0):.2f}")
        
        result = headless_result or visible_result
    
    # Exit with appropriate code
    if result and result.get('test_status') == 'passed':
        sys.exit(0)
    else:
        sys.exit(1)