"""Jira tool for fetching ticket information."""

from typing import Dict, Any, Optional, List
from jira import JIRA, JIRAError
from ..config import config


class JiraTool:
    """Tool for interacting with Jira tickets."""

    def __init__(
        self,
        url: Optional[str] = None,
        email: Optional[str] = None,
        api_token: Optional[str] = None
    ):
        """Initialize Jira client."""
        self.url = url or config.jira.url
        self.email = email or config.jira.email
        self.api_token = api_token or config.jira.api_token

        if self.url and self.email and self.api_token:
            self.client = JIRA(
                server=self.url,
                basic_auth=(self.email, self.api_token)
            )
        else:
            self.client = None

    def fetch_ticket(self, ticket_id: str) -> Dict[str, Any]:
        """
        Fetch Jira ticket details.

        Args:
            ticket_id: Jira ticket ID (e.g., 'PROJ-123')

        Returns:
            Dictionary containing ticket details
        """
        if not self.client:
            return {
                "error": "Jira client not configured. Check JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN environment variables."
            }

        try:
            issue = self.client.issue(ticket_id)

            ticket_data = {
                "key": issue.key,
                "summary": issue.fields.summary,
                "description": issue.fields.description or "",
                "status": issue.fields.status.name,
                "priority": issue.fields.priority.name if issue.fields.priority else "None",
                "issue_type": issue.fields.issuetype.name,
                "created": issue.fields.created,
                "updated": issue.fields.updated,
                "reporter": issue.fields.reporter.displayName if issue.fields.reporter else "Unknown",
                "assignee": issue.fields.assignee.displayName if issue.fields.assignee else "Unassigned",
            }

            # Extract acceptance criteria
            ticket_data["acceptance_criteria"] = self._extract_acceptance_criteria(issue)

            # Extract requirements
            ticket_data["requirements"] = self._extract_requirements(issue)

            # Get labels
            ticket_data["labels"] = issue.fields.labels if hasattr(issue.fields, 'labels') else []

            # Get components
            ticket_data["components"] = [
                comp.name for comp in issue.fields.components
            ] if hasattr(issue.fields, 'components') else []

            # Get comments
            comments = []
            if hasattr(issue.fields, 'comment') and issue.fields.comment:
                for comment in issue.fields.comment.comments:
                    comments.append({
                        "author": comment.author.displayName,
                        "body": comment.body,
                        "created": comment.created,
                    })
            ticket_data["comments"] = comments

            # Get subtasks if any
            subtasks = []
            if hasattr(issue.fields, 'subtasks') and issue.fields.subtasks:
                for subtask in issue.fields.subtasks:
                    subtasks.append({
                        "key": subtask.key,
                        "summary": subtask.fields.summary,
                        "status": subtask.fields.status.name,
                    })
            ticket_data["subtasks"] = subtasks

            return ticket_data

        except JIRAError as e:
            return {
                "error": f"Jira API error: {e.text}",
                "status_code": e.status_code,
            }
        except Exception as e:
            return {
                "error": f"Unexpected error: {str(e)}",
            }

    def fetch_multiple_tickets(self, ticket_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Fetch multiple Jira tickets.

        Args:
            ticket_ids: List of Jira ticket IDs

        Returns:
            Dictionary mapping ticket IDs to their details
        """
        results = {}
        for ticket_id in ticket_ids:
            results[ticket_id] = self.fetch_ticket(ticket_id)
        return results

    def _extract_acceptance_criteria(self, issue) -> List[str]:
        """
        Extract acceptance criteria from ticket description.

        Args:
            issue: Jira issue object

        Returns:
            List of acceptance criteria items
        """
        criteria = []
        description = issue.fields.description or ""

        # Look for common patterns
        patterns = [
            r'Acceptance Criteria:?\n(.*?)(?:\n\n|\Z)',
            r'AC:?\n(.*?)(?:\n\n|\Z)',
            r'Criteria:?\n(.*?)(?:\n\n|\Z)',
        ]

        import re
        for pattern in patterns:
            matches = re.findall(pattern, description, re.IGNORECASE | re.DOTALL)
            if matches:
                # Split by bullet points or numbered lists
                text = matches[0]
                criteria_items = re.split(r'\n[\*\-\d]+[\.\)]\s*', text)
                criteria.extend([item.strip() for item in criteria_items if item.strip()])
                break

        # Check custom field for acceptance criteria (if configured)
        if hasattr(issue.fields, 'customfield_10000'):  # Adjust field ID as needed
            custom_criteria = getattr(issue.fields, 'customfield_10000', None)
            if custom_criteria:
                if isinstance(custom_criteria, str):
                    criteria.append(custom_criteria)
                elif isinstance(custom_criteria, list):
                    criteria.extend(custom_criteria)

        return criteria

    def _extract_requirements(self, issue) -> List[str]:
        """
        Extract requirements from ticket description.

        Args:
            issue: Jira issue object

        Returns:
            List of requirement items
        """
        requirements = []
        description = issue.fields.description or ""

        # Look for requirements section
        patterns = [
            r'Requirements?:?\n(.*?)(?:\n\n|\Z)',
            r'Functional Requirements?:?\n(.*?)(?:\n\n|\Z)',
            r'Technical Requirements?:?\n(.*?)(?:\n\n|\Z)',
        ]

        import re
        for pattern in patterns:
            matches = re.findall(pattern, description, re.IGNORECASE | re.DOTALL)
            if matches:
                text = matches[0]
                req_items = re.split(r'\n[\*\-\d]+[\.\)]\s*', text)
                requirements.extend([item.strip() for item in req_items if item.strip()])
                break

        return requirements

    def search_tickets(self, jql: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """
        Search for tickets using JQL.

        Args:
            jql: Jira Query Language string
            max_results: Maximum number of results to return

        Returns:
            List of ticket summaries
        """
        if not self.client:
            return []

        try:
            issues = self.client.search_issues(jql, maxResults=max_results)
            return [
                {
                    "key": issue.key,
                    "summary": issue.fields.summary,
                    "status": issue.fields.status.name,
                    "priority": issue.fields.priority.name if issue.fields.priority else "None",
                }
                for issue in issues
            ]
        except Exception:
            return []


# Tool definition for Strands SDK
def create_jira_tool_definition():
    """Create tool definition for Strands SDK."""
    return {
        "name": "fetch_jira_ticket",
        "description": "Fetches detailed information about a Jira ticket including summary, description, acceptance criteria, requirements, status, and comments.",
        "parameters": {
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "string",
                    "description": "Jira ticket ID (e.g., 'PROJ-123')",
                },
            },
            "required": ["ticket_id"],
        },
    }
