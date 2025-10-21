"""
Simple Headless Test Runner

Just imports the main test workflow and runs it in headless mode.
Uses the unified BaseTester approach.
"""

import sys
import os

# Add parent directory to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

# Import the main test workflow
from tests.test_workflow import test_all_workflows, run_single_workflow, test_configuration

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Headless Chatbot Test Runner")
    parser.add_argument('--workflow', help='Run specific workflow only')
    
    args = parser.parse_args()
    
    print("Starting Headless Chatbot Test Runner")
    
    # Test configuration first
    if not test_configuration():
        print("Configuration test failed. Please check your environment variables and API keys.")
        return 1
    
    # Run tests in headless mode
    try:
        if args.workflow:
            # Single workflow
            result = run_single_workflow(args.workflow, headless=True)
            if result and result.get('test_status') == 'passed':
                print("Single workflow test passed successfully")
                return 0
            else:
                print("Single workflow test failed")
                return 1
        else:
            # All workflows
            success = test_all_workflows(headless=True)
            
            if success:
                print("Test suite completed with some successes")
                return 0
            else:
                print("Test suite completed - check individual results")
                return 1
            
    except Exception as e:
        print(f"Test execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())