"""Main Code Review Agent implementation using AWS Bedrock AgentCore."""

import json
import boto3
from datetime import datetime
from typing import Dict, Any, Optional, List
from .config import config
from .tools import GitHubTool, JiraTool, SecurityTool, QualityTool, RequirementsTool
from .prompts import SYSTEM_PROMPT
from .prompts.review_template import (
    REVIEW_TEMPLATE,
    format_security_section,
    format_quality_section,
    format_requirements_section,
    format_detailed_findings,
    format_recommendations,
    determine_verdict,
)


class CodeReviewAgent:
    """AWS Bedrock AgentCore-powered code review agent."""

    def __init__(self):
        """Initialize the agent and tools."""
        # Initialize AWS Bedrock client
        self.bedrock = boto3.client(
            'bedrock-runtime',
            region_name=config.aws.region,
            aws_access_key_id=config.aws.access_key_id,
            aws_secret_access_key=config.aws.secret_access_key,
        )

        # Initialize tools
        self.github_tool = GitHubTool()
        self.jira_tool = JiraTool()
        self.security_tool = SecurityTool()
        self.quality_tool = QualityTool()
        self.requirements_tool = RequirementsTool()

        self.model_id = config.aws.bedrock_model_id

    def review_pull_request(
        self,
        repo_name: str,
        pr_number: int
    ) -> Dict[str, Any]:
        """
        Perform comprehensive code review using AgentCore orchestration.

        Args:
            repo_name: Repository name in format 'owner/repo'
            pr_number: Pull request number

        Returns:
            Dictionary containing review results and formatted comment
        """
        print(f"Starting review for PR #{pr_number} in {repo_name}")

        try:
            # Step 1: Fetch PR details
            print("Fetching PR details...")
            pr_data = self.github_tool.fetch_pr_details(repo_name, pr_number)

            if "error" in pr_data:
                return {
                    "success": False,
                    "error": pr_data["error"],
                }

            # Step 2: Fetch Jira tickets if any
            jira_data = {}
            jira_tickets = pr_data.get("jira_tickets", [])

            if jira_tickets:
                print(f"Fetching Jira tickets: {jira_tickets}")
                for ticket_id in jira_tickets:
                    ticket_data = self.jira_tool.fetch_ticket(ticket_id)
                    if "error" not in ticket_data:
                        jira_data[ticket_id] = ticket_data

            # Step 3: Get full diff and file list
            full_diff = self.github_tool.get_full_diff(repo_name, pr_number)
            file_paths = [f["filename"] for f in pr_data.get("files", [])]

            # Step 4: Security analysis
            print("Running security analysis...")
            security_results = self.security_tool.analyze_code_security(
                full_diff,
                file_paths
            )

            # Step 5: Quality analysis
            print("Running quality analysis...")
            quality_results = self.quality_tool.analyze_code_quality(
                full_diff,
                file_paths
            )

            # Step 6: Requirements validation (if Jira data available)
            requirements_results = {}
            if jira_data:
                print("Validating requirements...")
                # Combine all Jira data
                combined_requirements = {
                    "requirements": [],
                    "acceptance_criteria": [],
                    "description": "",
                }

                for ticket_data in jira_data.values():
                    combined_requirements["requirements"].extend(
                        ticket_data.get("requirements", [])
                    )
                    combined_requirements["acceptance_criteria"].extend(
                        ticket_data.get("acceptance_criteria", [])
                    )
                    if ticket_data.get("description"):
                        combined_requirements["description"] += "\n" + ticket_data["description"]

                requirements_results = self.requirements_tool.validate_requirements(
                    full_diff,
                    file_paths,
                    combined_requirements
                )

            # Step 7: Use Claude to synthesize comprehensive review
            print("Synthesizing review with Claude Sonnet 4.5...")
            review_synthesis = self._synthesize_review_with_claude(
                pr_data,
                jira_data,
                security_results,
                quality_results,
                requirements_results
            )

            # Step 8: Format final review
            print("Formatting review...")
            formatted_review = self._format_review(
                pr_data,
                security_results,
                quality_results,
                requirements_results,
                review_synthesis
            )

            return {
                "success": True,
                "review_comment": formatted_review,
                "pr_data": pr_data,
                "security_results": security_results,
                "quality_results": quality_results,
                "requirements_results": requirements_results,
            }

        except Exception as e:
            print(f"Error during review: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e),
            }

    def _synthesize_review_with_claude(
        self,
        pr_data: Dict[str, Any],
        jira_data: Dict[str, Any],
        security_results: Dict[str, Any],
        quality_results: Dict[str, Any],
        requirements_results: Dict[str, Any]
    ) -> str:
        """Use Claude to synthesize the review with AI insights."""

        # Prepare context for Claude
        context = {
            "pr_title": pr_data.get("title", ""),
            "pr_description": pr_data.get("description", "")[:500],
            "files_changed": len(pr_data.get("files", [])),
            "additions": pr_data.get("additions", 0),
            "deletions": pr_data.get("deletions", 0),
            "security_score": security_results.get("security_score", 100),
            "security_issues": security_results.get("total_issues", 0),
            "critical_security": security_results.get("severity_counts", {}).get("CRITICAL", 0),
            "quality_score": quality_results.get("metrics", {}).get("maintainability_score", 100),
            "requirements_coverage": requirements_results.get("coverage_percentage", 100) if requirements_results else None,
            "jira_tickets": list(jira_data.keys()) if jira_data else [],
        }

        prompt = f"""Based on the code review analysis, provide a concise summary and key architectural insights.

PR Context:
- Title: {context['pr_title']}
- Files Changed: {context['files_changed']}
- Lines: +{context['additions']} -{context['deletions']}

Analysis Results:
- Security Score: {context['security_score']}/100 ({context['security_issues']} issues, {context['critical_security']} critical)
- Quality Score: {context['quality_score']}/100
- Requirements Coverage: {context['requirements_coverage']}%
- Linked Tickets: {', '.join(context['jira_tickets']) if context['jira_tickets'] else 'None'}

Provide:
1. A 2-3 sentence summary of the changes
2. Key architectural observations (if any)
3. Most important concerns (if any)

Keep it concise and actionable.
"""

        try:
            # Invoke Claude with Converse API
            response = self.bedrock.converse(
                modelId=self.model_id,
                messages=[
                    {
                        "role": "user",
                        "content": [{"text": prompt}]
                    }
                ],
                inferenceConfig={
                    "temperature": 0.1,
                    "maxTokens": 1000,
                }
            )

            # Extract response
            output = response['output']['message']['content'][0]['text']
            return output

        except Exception as e:
            print(f"Error calling Claude: {str(e)}")
            return "AI synthesis unavailable. Please review the detailed findings below."

    def _format_review(
        self,
        pr_data: Dict[str, Any],
        security_results: Dict[str, Any],
        quality_results: Dict[str, Any],
        requirements_results: Dict[str, Any],
        ai_synthesis: str
    ) -> str:
        """Format the final review comment."""

        # Collect all findings for detailed section
        all_findings = []
        if security_results and security_results.get("findings"):
            all_findings.extend(security_results["findings"])
        if quality_results and quality_results.get("findings"):
            all_findings.extend(quality_results["findings"])

        # Determine verdict
        verdict, verdict_explanation = determine_verdict(
            security_results,
            quality_results,
            requirements_results
        )

        # Format sections
        security_section = format_security_section(security_results)
        quality_section = format_quality_section(quality_results)
        requirements_section = format_requirements_section(requirements_results)
        detailed_section = format_detailed_findings(all_findings[:20])  # Top 20
        recommendations_section = format_recommendations(
            security_results,
            quality_results,
            requirements_results
        )

        # Generate review ID
        review_id = f"CR-{pr_data.get('number', 0)}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")

        # Fill template
        review = REVIEW_TEMPLATE.format(
            summary=ai_synthesis,
            security_analysis=security_section,
            code_quality=quality_section,
            requirements_coverage=requirements_section,
            detailed_findings=detailed_section,
            recommendations=recommendations_section,
            verdict=verdict,
            verdict_explanation=verdict_explanation,
            review_id=review_id,
            timestamp=timestamp,
        )

        return review

    def post_review_to_github(
        self,
        repo_name: str,
        pr_number: int,
        review_comment: str,
        verdict: str = "COMMENT"
    ) -> bool:
        """
        Post review comment to GitHub PR.

        Args:
            repo_name: Repository name
            pr_number: PR number
            review_comment: Formatted review comment
            verdict: Review event (APPROVE, REQUEST_CHANGES, COMMENT)

        Returns:
            True if successful
        """
        # Map our verdict format to GitHub's review events
        verdict_map = {
            "✅ APPROVE": "APPROVE",
            "❌ REQUEST CHANGES": "REQUEST_CHANGES",
            "💬 COMMENT": "COMMENT",
        }

        github_event = verdict_map.get(verdict, "COMMENT")

        # Post as regular comment (safer than review event)
        success = self.github_tool.post_comment(
            repo_name,
            pr_number,
            review_comment
        )

        return success
