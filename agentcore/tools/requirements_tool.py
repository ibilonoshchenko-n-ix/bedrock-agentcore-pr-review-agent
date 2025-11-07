"""Requirements validation tool."""

import re
from typing import Dict, Any, List
from difflib import SequenceMatcher


class RequirementsTool:
    """Tool for validating code changes against requirements."""

    def validate_requirements(
        self,
        code_diff: str,
        file_paths: List[str],
        requirements: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate code changes against Jira requirements.

        Args:
            code_diff: The git diff of code changes
            file_paths: List of changed file paths
            requirements: Dictionary containing Jira ticket requirements

        Returns:
            Dictionary containing validation results
        """
        if not requirements or "error" in requirements:
            return {
                "validation_performed": False,
                "message": "No requirements found or unable to fetch Jira ticket",
                "coverage": 0,
            }

        # Extract requirements and acceptance criteria
        req_items = requirements.get("requirements", [])
        acceptance_criteria = requirements.get("acceptance_criteria", [])
        description = requirements.get("description", "")

        # Combine all requirement text
        all_requirements = req_items + acceptance_criteria
        if not all_requirements and description:
            all_requirements = [description]

        if not all_requirements:
            return {
                "validation_performed": False,
                "message": "No specific requirements found in Jira ticket",
                "coverage": 0,
            }

        # Extract added code lines
        added_code = self._extract_all_added_lines(code_diff)

        # Validate each requirement
        validation_results = []
        for i, requirement in enumerate(all_requirements, 1):
            result = self._validate_single_requirement(
                requirement,
                added_code,
                file_paths
            )
            result["requirement_id"] = f"REQ-{i:03d}"
            result["requirement_text"] = requirement
            validation_results.append(result)

        # Calculate coverage
        covered = sum(1 for r in validation_results if r["status"] == "covered")
        partial = sum(1 for r in validation_results if r["status"] == "partial")
        total = len(validation_results)

        coverage_percentage = int((covered + (partial * 0.5)) / total * 100) if total > 0 else 0

        # Generate summary
        summary = self._generate_validation_summary(
            validation_results,
            coverage_percentage
        )

        return {
            "validation_performed": True,
            "requirements_checked": total,
            "requirements_covered": covered,
            "requirements_partial": partial,
            "requirements_missing": total - covered - partial,
            "coverage_percentage": coverage_percentage,
            "validation_results": validation_results,
            "summary": summary,
            "recommendation": self._get_coverage_recommendation(coverage_percentage),
        }

    def _extract_all_added_lines(self, diff: str) -> str:
        """Extract all added lines from the entire diff."""
        added_lines = []
        for line in diff.split('\n'):
            if line.startswith('+') and not line.startswith('+++'):
                added_lines.append(line[1:])
        return '\n'.join(added_lines)

    def _validate_single_requirement(
        self,
        requirement: str,
        code: str,
        file_paths: List[str]
    ) -> Dict[str, Any]:
        """
        Validate a single requirement against code changes.

        Args:
            requirement: Requirement text
            code: Added code lines
            file_paths: Changed file paths

        Returns:
            Validation result for this requirement
        """
        # Extract keywords from requirement
        keywords = self._extract_keywords(requirement)

        # Check for keyword matches in code
        matches = []
        evidence = []

        for keyword in keywords:
            # Case-insensitive search
            pattern = re.compile(re.escape(keyword), re.IGNORECASE)
            findings = pattern.findall(code)
            if findings:
                matches.append(keyword)
                # Get context around matches
                for match_obj in pattern.finditer(code):
                    start = max(0, match_obj.start() - 50)
                    end = min(len(code), match_obj.end() + 50)
                    context = code[start:end].strip()
                    evidence.append({
                        "keyword": keyword,
                        "context": context[:100],
                    })

        # Determine coverage status
        match_percentage = (len(matches) / len(keywords) * 100) if keywords else 0

        if match_percentage >= 70:
            status = "covered"
            confidence = "high"
        elif match_percentage >= 30:
            status = "partial"
            confidence = "medium"
        else:
            status = "not_covered"
            confidence = "low"

        # Check file paths for relevant modules
        relevant_files = self._find_relevant_files(requirement, file_paths)

        return {
            "status": status,
            "confidence": confidence,
            "keywords_found": matches,
            "keywords_total": len(keywords),
            "match_percentage": int(match_percentage),
            "evidence": evidence[:3],  # Top 3 evidence items
            "relevant_files": relevant_files,
        }

    def _extract_keywords(self, text: str) -> List[str]:
        """
        Extract meaningful keywords from requirement text.

        Args:
            text: Requirement text

        Returns:
            List of keywords
        """
        # Remove common words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "of", "as", "by", "with", "from", "is", "are", "was", "were", "be",
            "been", "have", "has", "had", "do", "does", "did", "will", "would",
            "should", "could", "can", "may", "might", "must", "shall", "it",
            "this", "that", "these", "those", "i", "you", "he", "she", "we", "they"
        }

        # Extract words (3+ characters)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

        # Filter out stop words
        keywords = [w for w in words if w not in stop_words]

        # Remove duplicates while preserving order
        seen = set()
        unique_keywords = []
        for keyword in keywords:
            if keyword not in seen:
                seen.add(keyword)
                unique_keywords.append(keyword)

        return unique_keywords[:15]  # Limit to top 15 keywords

    def _find_relevant_files(self, requirement: str, file_paths: List[str]) -> List[str]:
        """
        Find files that are likely relevant to the requirement.

        Args:
            requirement: Requirement text
            file_paths: List of changed file paths

        Returns:
            List of relevant file paths
        """
        keywords = self._extract_keywords(requirement)
        relevant = []

        for file_path in file_paths:
            # Extract file name and path components
            path_lower = file_path.lower()
            path_parts = re.split(r'[/._-]', path_lower)

            # Check if any keywords match file path components
            for keyword in keywords:
                if keyword in path_parts or keyword in path_lower:
                    relevant.append(file_path)
                    break

        return relevant

    def _generate_validation_summary(
        self,
        validation_results: List[Dict[str, Any]],
        coverage_percentage: int
    ) -> str:
        """Generate human-readable validation summary."""
        total = len(validation_results)
        covered = sum(1 for r in validation_results if r["status"] == "covered")
        partial = sum(1 for r in validation_results if r["status"] == "partial")
        missing = total - covered - partial

        summary_lines = [
            f"Requirements Coverage: {coverage_percentage}%",
            f"  ✅ Fully Covered: {covered}/{total}",
            f"  ⚠️  Partially Covered: {partial}/{total}",
            f"  ❌ Not Covered: {missing}/{total}",
        ]

        if missing > 0:
            summary_lines.append("\nMissing implementations:")
            for result in validation_results:
                if result["status"] == "not_covered":
                    req_id = result["requirement_id"]
                    req_text = result["requirement_text"][:80]
                    summary_lines.append(f"  - {req_id}: {req_text}...")

        return "\n".join(summary_lines)

    def _get_coverage_recommendation(self, coverage: int) -> str:
        """Get recommendation based on coverage percentage."""
        if coverage >= 90:
            return "APPROVE: Excellent requirements coverage"
        elif coverage >= 70:
            return "APPROVE: Good requirements coverage"
        elif coverage >= 50:
            return "REQUEST CHANGES: Some requirements not fully implemented"
        else:
            return "REQUEST CHANGES: Significant requirements missing"

    def check_test_coverage(self, file_paths: List[str], code_diff: str) -> Dict[str, Any]:
        """
        Check if code changes include corresponding tests.

        Args:
            file_paths: List of changed file paths
            code_diff: Code diff

        Returns:
            Test coverage analysis
        """
        source_files = []
        test_files = []

        test_patterns = [
            r'test[_/]',
            r'_test\.py$',
            r'\.test\.[jt]s$',
            r'\.spec\.[jt]s$',
            r'Test\.java$',
        ]

        for file_path in file_paths:
            is_test = any(re.search(pattern, file_path, re.IGNORECASE) for pattern in test_patterns)
            if is_test:
                test_files.append(file_path)
            else:
                source_files.append(file_path)

        has_tests = len(test_files) > 0
        test_ratio = len(test_files) / len(file_paths) if file_paths else 0

        return {
            "has_tests": has_tests,
            "source_files": len(source_files),
            "test_files": len(test_files),
            "test_ratio": round(test_ratio, 2),
            "source_file_list": source_files,
            "test_file_list": test_files,
            "recommendation": "Tests included" if has_tests else "Consider adding tests for new code",
        }


# Tool definition for Strands SDK
def create_requirements_tool_definition():
    """Create tool definition for Strands SDK."""
    return {
        "name": "validate_requirements",
        "description": "Validates code changes against Jira ticket requirements and acceptance criteria. Checks if all requirements are implemented.",
        "parameters": {
            "type": "object",
            "properties": {
                "code_diff": {
                    "type": "string",
                    "description": "The git diff of code changes",
                },
                "file_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of changed file paths",
                },
                "requirements": {
                    "type": "object",
                    "description": "Jira ticket data containing requirements and acceptance criteria",
                },
            },
            "required": ["code_diff", "file_paths", "requirements"],
        },
    }
