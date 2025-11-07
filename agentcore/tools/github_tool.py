"""GitHub tool for fetching PR information."""

import re
from typing import Dict, Any, List, Optional
from github import Github, GithubException
from ..config import config


class GitHubTool:
    """Tool for interacting with GitHub Pull Requests."""

    def __init__(self, token: Optional[str] = None):
        """Initialize GitHub client."""
        self.token = token or config.github.token
        self.client = Github(self.token)

    def fetch_pr_details(self, repo_name: str, pr_number: int) -> Dict[str, Any]:
        """
        Fetch comprehensive PR details.

        Args:
            repo_name: Repository name in format 'owner/repo'
            pr_number: Pull request number

        Returns:
            Dictionary containing PR details including diff, files, commits, etc.
        """
        try:
            repo = self.client.get_repo(repo_name)
            pr = repo.get_pull(pr_number)

            # Get PR metadata
            pr_data = {
                "number": pr.number,
                "title": pr.title,
                "description": pr.body or "",
                "state": pr.state,
                "author": pr.user.login,
                "created_at": pr.created_at.isoformat(),
                "updated_at": pr.updated_at.isoformat(),
                "base_branch": pr.base.ref,
                "head_branch": pr.head.ref,
                "mergeable": pr.mergeable,
                "additions": pr.additions,
                "deletions": pr.deletions,
                "changed_files": pr.changed_files,
            }

            # Extract Jira ticket IDs from PR title and description
            pr_data["jira_tickets"] = self._extract_jira_tickets(pr.title, pr.body)

            # Get files changed
            files = []
            for file in pr.get_files():
                files.append({
                    "filename": file.filename,
                    "status": file.status,
                    "additions": file.additions,
                    "deletions": file.deletions,
                    "changes": file.changes,
                    "patch": file.patch if hasattr(file, 'patch') else None,
                })
            pr_data["files"] = files

            # Get commits
            commits = []
            for commit in pr.get_commits():
                commits.append({
                    "sha": commit.sha,
                    "message": commit.commit.message,
                    "author": commit.commit.author.name,
                    "date": commit.commit.author.date.isoformat(),
                })
            pr_data["commits"] = commits

            # Get comments
            comments = []
            for comment in pr.get_issue_comments():
                comments.append({
                    "author": comment.user.login,
                    "body": comment.body,
                    "created_at": comment.created_at.isoformat(),
                })
            pr_data["comments"] = comments

            # Get review comments
            review_comments = []
            for comment in pr.get_review_comments():
                review_comments.append({
                    "author": comment.user.login,
                    "body": comment.body,
                    "path": comment.path,
                    "line": comment.line,
                    "created_at": comment.created_at.isoformat(),
                })
            pr_data["review_comments"] = review_comments

            return pr_data

        except GithubException as e:
            return {
                "error": f"GitHub API error: {str(e)}",
                "status_code": e.status,
            }
        except Exception as e:
            return {
                "error": f"Unexpected error: {str(e)}",
            }

    def get_full_diff(self, repo_name: str, pr_number: int) -> str:
        """
        Get the complete diff for a PR.

        Args:
            repo_name: Repository name in format 'owner/repo'
            pr_number: Pull request number

        Returns:
            Complete diff as a string
        """
        try:
            repo = self.client.get_repo(repo_name)
            pr = repo.get_pull(pr_number)

            diff_parts = []
            for file in pr.get_files():
                if hasattr(file, 'patch') and file.patch:
                    diff_parts.append(f"--- a/{file.filename}")
                    diff_parts.append(f"+++ b/{file.filename}")
                    diff_parts.append(file.patch)
                    diff_parts.append("")

            return "\n".join(diff_parts)

        except Exception as e:
            return f"Error fetching diff: {str(e)}"

    def get_file_content(self, repo_name: str, file_path: str, ref: str) -> Optional[str]:
        """
        Get content of a specific file at a specific ref.

        Args:
            repo_name: Repository name in format 'owner/repo'
            file_path: Path to file in repository
            ref: Git ref (branch, commit, tag)

        Returns:
            File content as string or None if not found
        """
        try:
            repo = self.client.get_repo(repo_name)
            content = repo.get_contents(file_path, ref=ref)
            if isinstance(content, list):
                return None
            return content.decoded_content.decode('utf-8')
        except Exception:
            return None

    def post_review_comment(
        self,
        repo_name: str,
        pr_number: int,
        body: str,
        event: str = "COMMENT"
    ) -> bool:
        """
        Post a review comment on the PR.

        Args:
            repo_name: Repository name in format 'owner/repo'
            pr_number: Pull request number
            body: Comment body in markdown
            event: Review event type (APPROVE, REQUEST_CHANGES, COMMENT)

        Returns:
            True if successful, False otherwise
        """
        try:
            repo = self.client.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            pr.create_review(body=body, event=event)
            return True
        except Exception as e:
            print(f"Error posting review: {str(e)}")
            return False

    def post_comment(self, repo_name: str, pr_number: int, body: str) -> bool:
        """
        Post a simple comment on the PR.

        Args:
            repo_name: Repository name in format 'owner/repo'
            pr_number: Pull request number
            body: Comment body in markdown

        Returns:
            True if successful, False otherwise
        """
        try:
            repo = self.client.get_repo(repo_name)
            pr = repo.get_pull(pr_number)
            pr.create_issue_comment(body)
            return True
        except Exception as e:
            print(f"Error posting comment: {str(e)}")
            return False

    def _extract_jira_tickets(self, title: str, body: Optional[str]) -> List[str]:
        """
        Extract Jira ticket IDs from PR title and description.

        Args:
            title: PR title
            body: PR description

        Returns:
            List of unique Jira ticket IDs
        """
        # Common Jira project key patterns (e.g., PROJ-123, ABC-456)
        jira_pattern = r'\b([A-Z]{2,10}-\d+)\b'

        tickets = set()

        # Search in title
        tickets.update(re.findall(jira_pattern, title))

        # Search in body
        if body:
            tickets.update(re.findall(jira_pattern, body))

        return sorted(list(tickets))

    def get_languages(self, repo_name: str) -> Dict[str, int]:
        """
        Get programming languages used in the repository.

        Args:
            repo_name: Repository name in format 'owner/repo'

        Returns:
            Dictionary of language names to bytes of code
        """
        try:
            repo = self.client.get_repo(repo_name)
            return repo.get_languages()
        except Exception:
            return {}


# Tool definition for Strands SDK
def create_github_tool_definition():
    """Create tool definition for Strands SDK."""
    return {
        "name": "fetch_pr_details",
        "description": "Fetches comprehensive details about a GitHub Pull Request including diff, files changed, commits, and comments. Also extracts linked Jira ticket IDs.",
        "parameters": {
            "type": "object",
            "properties": {
                "repo_name": {
                    "type": "string",
                    "description": "Repository name in format 'owner/repo'",
                },
                "pr_number": {
                    "type": "integer",
                    "description": "Pull request number",
                },
            },
            "required": ["repo_name", "pr_number"],
        },
    }
