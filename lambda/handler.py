"""AWS Lambda handler for GitHub webhooks."""

import json
import os
import sys
import hmac
import hashlib

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentcore import CodeReviewAgent, config


def verify_signature(payload_body: str, signature_header: str) -> bool:
    """
    Verify GitHub webhook signature.

    Args:
        payload_body: Raw request body
        signature_header: X-Hub-Signature-256 header value

    Returns:
        True if signature is valid
    """
    if not signature_header:
        return False

    webhook_secret = config.github.webhook_secret
    if not webhook_secret:
        # If no secret configured, skip verification (not recommended for production)
        print("WARNING: No webhook secret configured, skipping signature verification")
        return True

    # GitHub signature format: sha256=<signature>
    hash_algorithm, github_signature = signature_header.split('=')

    if hash_algorithm != 'sha256':
        return False

    # Calculate expected signature
    mac = hmac.new(
        webhook_secret.encode('utf-8'),
        msg=payload_body.encode('utf-8'),
        digestmod=hashlib.sha256
    )
    expected_signature = mac.hexdigest()

    # Compare signatures (constant-time comparison)
    return hmac.compare_digest(expected_signature, github_signature)


def should_trigger_review(event_type: str, payload: dict) -> tuple[bool, str]:
    """
    Determine if this webhook event should trigger a review.

    Args:
        event_type: GitHub event type (X-GitHub-Event header)
        payload: Webhook payload

    Returns:
        Tuple of (should_review, reason)
    """
    # Pull request opened, reopened, or synchronized
    if event_type == "pull_request":
        action = payload.get("action")
        if action in ["opened", "reopened", "synchronize"]:
            return True, f"PR {action}"

    # Issue comment with "agent review" trigger
    elif event_type == "issue_comment":
        action = payload.get("action")
        if action == "created":
            comment_body = payload.get("comment", {}).get("body", "").lower()
            if "agent review" in comment_body or "@agent review" in comment_body:
                # Check if this is a PR (not a regular issue)
                if payload.get("issue", {}).get("pull_request"):
                    return True, "Manual trigger via comment"

    return False, "Event not configured to trigger review"


def lambda_handler(event, context):
    """
    AWS Lambda handler for GitHub webhook events.

    Args:
        event: Lambda event object
        context: Lambda context object

    Returns:
        API Gateway response
    """
    print(f"Received event: {json.dumps(event)}")

    try:
        # Extract request details
        headers = event.get("headers", {})
        body = event.get("body", "")

        # GitHub sends JSON in body
        if not body:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Empty request body"}),
            }

        # Verify webhook signature
        signature = headers.get("X-Hub-Signature-256", headers.get("x-hub-signature-256"))
        if not verify_signature(body, signature):
            print("ERROR: Invalid webhook signature")
            return {
                "statusCode": 401,
                "body": json.dumps({"error": "Invalid signature"}),
            }

        # Parse payload
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Invalid JSON payload"}),
            }

        # Get event type
        event_type = headers.get("X-GitHub-Event", headers.get("x-github-event"))

        # Check if we should trigger review
        should_review, reason = should_trigger_review(event_type, payload)

        if not should_review:
            print(f"Skipping review: {reason}")
            return {
                "statusCode": 200,
                "body": json.dumps({"message": f"Event received but not triggering review: {reason}"}),
            }

        print(f"Triggering review: {reason}")

        # Extract PR information
        pr_number = None
        repo_name = None

        if event_type == "pull_request":
            pr_number = payload.get("pull_request", {}).get("number")
            repo_name = payload.get("repository", {}).get("full_name")
        elif event_type == "issue_comment":
            pr_url = payload.get("issue", {}).get("pull_request", {}).get("url", "")
            if pr_url:
                # Extract PR number from URL
                pr_number = int(pr_url.split('/')[-1])
            repo_name = payload.get("repository", {}).get("full_name")

        if not pr_number or not repo_name:
            return {
                "statusCode": 400,
                "body": json.dumps({"error": "Could not extract PR number or repository name"}),
            }

        print(f"Processing review for {repo_name} PR #{pr_number}")

        # Initialize agent and perform review
        agent = CodeReviewAgent()
        result = agent.review_pull_request(repo_name, pr_number)

        if not result.get("success"):
            print(f"Review failed: {result.get('error')}")
            return {
                "statusCode": 500,
                "body": json.dumps({
                    "error": "Review failed",
                    "details": result.get("error"),
                }),
            }

        # Post review to GitHub
        review_comment = result.get("review_comment", "")
        success = agent.post_review_to_github(
            repo_name,
            pr_number,
            review_comment
        )

        if success:
            print(f"Review posted successfully to PR #{pr_number}")
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "message": "Review completed and posted successfully",
                    "pr_number": pr_number,
                    "repository": repo_name,
                }),
            }
        else:
            print("Failed to post review to GitHub")
            return {
                "statusCode": 500,
                "body": json.dumps({
                    "error": "Review completed but failed to post to GitHub",
                }),
            }

    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        import traceback
        traceback.print_exc()

        return {
            "statusCode": 500,
            "body": json.dumps({
                "error": "Internal server error",
                "details": str(e),
            }),
        }


# For local testing
if __name__ == "__main__":
    # Test with sample event
    test_event = {
        "headers": {
            "X-GitHub-Event": "pull_request",
        },
        "body": json.dumps({
            "action": "opened",
            "pull_request": {
                "number": 1,
            },
            "repository": {
                "full_name": "owner/repo",
            },
        }),
    }

    response = lambda_handler(test_event, None)
    print(f"Response: {json.dumps(response, indent=2)}")
