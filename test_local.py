#!/usr/bin/env python3
"""Local testing script for the Code Review Agent."""

import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agentcore import CodeReviewAgent


def test_agent(repo_name: str, pr_number: int):
    """
    Test the agent locally without Lambda.

    Args:
        repo_name: Repository name (e.g., 'owner/repo')
        pr_number: Pull request number
    """
    print(f"🧪 Testing Code Review Agent")
    print(f"Repository: {repo_name}")
    print(f"PR Number: {pr_number}")
    print("=" * 50)
    print()

    # Initialize agent
    agent = CodeReviewAgent()

    # Perform review
    result = agent.review_pull_request(repo_name, pr_number)

    if result.get("success"):
        print("✅ Review completed successfully!")
        print()
        print("=" * 50)
        print("Review Comment:")
        print("=" * 50)
        print(result["review_comment"])
        print("=" * 50)
        print()

        # Ask if user wants to post to GitHub
        post = input("Do you want to post this review to GitHub? (y/n): ").lower()
        if post == 'y':
            success = agent.post_review_to_github(
                repo_name,
                pr_number,
                result["review_comment"]
            )
            if success:
                print("✅ Review posted to GitHub!")
            else:
                print("❌ Failed to post review to GitHub")
    else:
        print(f"❌ Review failed: {result.get('error')}")


if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) < 3:
        print("Usage: python test_local.py <repo_name> <pr_number>")
        print("Example: python test_local.py owner/repo 123")
        sys.exit(1)

    repo = sys.argv[1]
    pr = int(sys.argv[2])

    test_agent(repo, pr)
