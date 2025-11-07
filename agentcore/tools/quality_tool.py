"""Code quality analysis tool."""

import re
from typing import Dict, Any, List
from collections import defaultdict


class QualityTool:
    """Tool for analyzing code quality and best practices."""

    # Best practices patterns for different languages
    QUALITY_PATTERNS = {
        "python": {
            "missing_docstring": {
                "pattern": r'^\s*def\s+\w+\s*\([^)]*\):\s*$',
                "severity": "LOW",
                "description": "Function missing docstring",
            },
            "long_function": {
                "lines_threshold": 50,
                "severity": "MEDIUM",
                "description": "Function exceeds recommended length",
            },
            "deep_nesting": {
                "nesting_threshold": 4,
                "severity": "MEDIUM",
                "description": "Excessive nesting depth",
            },
            "magic_numbers": {
                "pattern": r'(?<![a-zA-Z_])\d{2,}(?![a-zA-Z_])',
                "severity": "LOW",
                "description": "Magic number should be a named constant",
            },
            "bare_except": {
                "pattern": r'except\s*:',
                "severity": "MEDIUM",
                "description": "Bare except clause catches all exceptions",
            },
            "print_statement": {
                "pattern": r'\bprint\s*\(',
                "severity": "LOW",
                "description": "Print statement in production code (use logging)",
            },
        },
        "javascript": {
            "var_usage": {
                "pattern": r'\bvar\s+',
                "severity": "LOW",
                "description": "Use 'let' or 'const' instead of 'var'",
            },
            "console_log": {
                "pattern": r'\bconsole\.log\s*\(',
                "severity": "LOW",
                "description": "Console.log in production code",
            },
            "loose_equality": {
                "pattern": r'[!=]=(?!=)',
                "severity": "LOW",
                "description": "Use strict equality (=== or !==)",
            },
            "missing_semicolon": {
                "pattern": r'[^;\s]\s*$',
                "severity": "LOW",
                "description": "Missing semicolon",
            },
        },
        "typescript": {
            "any_type": {
                "pattern": r':\s*any\b',
                "severity": "MEDIUM",
                "description": "Avoid using 'any' type",
            },
            "non_null_assertion": {
                "pattern": r'!\.|\!\s*(?=;|,|\))',
                "severity": "LOW",
                "description": "Non-null assertion operator may hide bugs",
            },
        },
        "java": {
            "system_out": {
                "pattern": r'System\.out\.print',
                "severity": "LOW",
                "description": "Use logging framework instead of System.out",
            },
            "empty_catch": {
                "pattern": r'catch\s*\([^)]+\)\s*\{\s*\}',
                "severity": "HIGH",
                "description": "Empty catch block swallows exceptions",
            },
        },
    }

    def analyze_code_quality(
        self,
        code_diff: str,
        file_paths: List[str],
        language: str = None
    ) -> Dict[str, Any]:
        """
        Analyze code quality and best practices.

        Args:
            code_diff: The git diff of code changes
            file_paths: List of changed file paths
            language: Primary language (auto-detected if not provided)

        Returns:
            Dictionary containing quality analysis results
        """
        if not language:
            language = self._detect_language(file_paths)

        findings = []
        metrics = {
            "total_lines_added": 0,
            "total_lines_removed": 0,
            "files_changed": len(file_paths),
            "complexity_score": 0,
            "maintainability_score": 0,
        }

        # Analyze each file
        for file_path in file_paths:
            file_ext = self._get_file_extension(file_path)
            lang = self._map_extension_to_language(file_ext)

            # Extract added lines
            added_lines = self._extract_added_lines(code_diff, file_path)
            removed_lines = self._extract_removed_lines(code_diff, file_path)

            metrics["total_lines_added"] += len(added_lines.split('\n'))
            metrics["total_lines_removed"] += len(removed_lines.split('\n'))

            # Check language-specific patterns
            if lang in self.QUALITY_PATTERNS:
                lang_findings = self._check_patterns(
                    added_lines,
                    file_path,
                    self.QUALITY_PATTERNS[lang]
                )
                findings.extend(lang_findings)

            # Check complexity
            complexity_issues = self._check_complexity(added_lines, file_path)
            findings.extend(complexity_issues)

            # Check code duplication
            duplication = self._check_duplication(added_lines, file_path)
            if duplication:
                findings.extend(duplication)

        # Calculate scores
        metrics["complexity_score"] = self._calculate_complexity_score(findings)
        metrics["maintainability_score"] = self._calculate_maintainability_score(
            findings, metrics
        )

        # Generate recommendations
        recommendations = self._generate_recommendations(findings, metrics)

        return {
            "findings": findings,
            "metrics": metrics,
            "recommendations": recommendations,
            "overall_quality": self._get_quality_rating(metrics["maintainability_score"]),
            "language": language,
        }

    def _detect_language(self, file_paths: List[str]) -> str:
        """Detect primary language from file extensions."""
        extensions = defaultdict(int)
        for path in file_paths:
            ext = self._get_file_extension(path)
            extensions[ext] += 1

        if not extensions:
            return "unknown"

        # Get most common extension
        most_common = max(extensions.items(), key=lambda x: x[1])[0]
        return self._map_extension_to_language(most_common)

    def _get_file_extension(self, file_path: str) -> str:
        """Extract file extension."""
        parts = file_path.rsplit('.', 1)
        return parts[1] if len(parts) > 1 else ""

    def _map_extension_to_language(self, ext: str) -> str:
        """Map file extension to language."""
        mapping = {
            "py": "python",
            "js": "javascript",
            "jsx": "javascript",
            "ts": "typescript",
            "tsx": "typescript",
            "java": "java",
            "rb": "ruby",
            "go": "go",
            "rs": "rust",
            "cpp": "cpp",
            "c": "c",
            "cs": "csharp",
            "php": "php",
        }
        return mapping.get(ext.lower(), "unknown")

    def _extract_added_lines(self, diff: str, file_path: str) -> str:
        """Extract only the added lines from diff."""
        added_lines = []
        in_file = False
        for line in diff.split('\n'):
            if line.startswith('--- a/') or line.startswith('+++ b/'):
                in_file = file_path in line
            elif in_file and line.startswith('+') and not line.startswith('+++'):
                added_lines.append(line[1:])
        return '\n'.join(added_lines)

    def _extract_removed_lines(self, diff: str, file_path: str) -> str:
        """Extract only the removed lines from diff."""
        removed_lines = []
        in_file = False
        for line in diff.split('\n'):
            if line.startswith('--- a/') or line.startswith('+++ b/'):
                in_file = file_path in line
            elif in_file and line.startswith('-') and not line.startswith('---'):
                removed_lines.append(line[1:])
        return '\n'.join(removed_lines)

    def _check_patterns(
        self,
        code: str,
        file_path: str,
        patterns: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Check code against quality patterns."""
        findings = []
        for issue_type, config in patterns.items():
            if "pattern" in config:
                matches = re.finditer(config["pattern"], code, re.MULTILINE)
                for match in matches:
                    line_num = code[:match.start()].count('\n') + 1
                    findings.append({
                        "type": issue_type,
                        "severity": config["severity"],
                        "file": file_path,
                        "line": line_num,
                        "description": config["description"],
                        "code_snippet": match.group(0)[:100],
                    })
        return findings

    def _check_complexity(self, code: str, file_path: str) -> List[Dict[str, Any]]:
        """Check code complexity (simplified cyclomatic complexity)."""
        findings = []
        lines = code.split('\n')

        # Count decision points (if, while, for, case, etc.)
        decision_keywords = r'\b(if|elif|else|for|while|case|catch|&&|\|\|)\b'

        current_function = None
        function_complexity = 0
        function_start_line = 0

        for i, line in enumerate(lines, 1):
            # Detect function start (simplified)
            func_match = re.search(r'\b(def|function|func|fn)\s+(\w+)', line)
            if func_match:
                if current_function and function_complexity > 10:
                    findings.append({
                        "type": "high_complexity",
                        "severity": "MEDIUM",
                        "file": file_path,
                        "line": function_start_line,
                        "description": f"Function '{current_function}' has cyclomatic complexity of {function_complexity}",
                        "code_snippet": f"Function: {current_function}",
                    })
                current_function = func_match.group(2)
                function_start_line = i
                function_complexity = 1

            # Count decision points
            if current_function:
                function_complexity += len(re.findall(decision_keywords, line))

        # Check last function
        if current_function and function_complexity > 10:
            findings.append({
                "type": "high_complexity",
                "severity": "MEDIUM",
                "file": file_path,
                "line": function_start_line,
                "description": f"Function '{current_function}' has cyclomatic complexity of {function_complexity}",
                "code_snippet": f"Function: {current_function}",
            })

        return findings

    def _check_duplication(self, code: str, file_path: str) -> List[Dict[str, Any]]:
        """Check for code duplication (simplified)."""
        findings = []
        lines = [line.strip() for line in code.split('\n') if line.strip()]

        # Look for repeated blocks of 5+ lines
        min_duplicate_lines = 5
        for i in range(len(lines) - min_duplicate_lines):
            block = tuple(lines[i:i + min_duplicate_lines])
            rest = lines[i + min_duplicate_lines:]

            # Check if this block appears later
            for j in range(len(rest) - min_duplicate_lines + 1):
                if tuple(rest[j:j + min_duplicate_lines]) == block:
                    findings.append({
                        "type": "code_duplication",
                        "severity": "LOW",
                        "file": file_path,
                        "line": i + 1,
                        "description": f"Duplicate code block found ({min_duplicate_lines} lines)",
                        "code_snippet": '\n'.join(block)[:100],
                    })
                    break

        return findings

    def _calculate_complexity_score(self, findings: List[Dict[str, Any]]) -> int:
        """Calculate complexity score (0-100, higher is better)."""
        complexity_issues = sum(
            1 for f in findings if f["type"] in ["high_complexity", "deep_nesting"]
        )
        return max(0, 100 - (complexity_issues * 10))

    def _calculate_maintainability_score(
        self,
        findings: List[Dict[str, Any]],
        metrics: Dict[str, Any]
    ) -> int:
        """Calculate maintainability score (0-100, higher is better)."""
        # Weight by severity
        deductions = sum(
            10 if f["severity"] == "HIGH" else
            5 if f["severity"] == "MEDIUM" else
            2
            for f in findings
        )

        # Penalize large changes
        if metrics["total_lines_added"] > 500:
            deductions += 10
        elif metrics["total_lines_added"] > 200:
            deductions += 5

        return max(0, 100 - deductions)

    def _generate_recommendations(
        self,
        findings: List[Dict[str, Any]],
        metrics: Dict[str, Any]
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []

        # Group findings by type
        by_type = defaultdict(list)
        for finding in findings:
            by_type[finding["type"]].append(finding)

        # Generate recommendations based on findings
        if "high_complexity" in by_type:
            recommendations.append(
                f"Refactor {len(by_type['high_complexity'])} complex functions to improve maintainability"
            )

        if "missing_docstring" in by_type:
            recommendations.append(
                f"Add docstrings to {len(by_type['missing_docstring'])} functions"
            )

        if "code_duplication" in by_type:
            recommendations.append(
                "Extract duplicated code into reusable functions"
            )

        if metrics["total_lines_added"] > 500:
            recommendations.append(
                "Consider breaking this large PR into smaller, focused changes"
            )

        return recommendations

    def _get_quality_rating(self, score: int) -> str:
        """Get quality rating from score."""
        if score >= 90:
            return "Excellent"
        elif score >= 75:
            return "Good"
        elif score >= 60:
            return "Fair"
        else:
            return "Needs Improvement"


# Tool definition for Strands SDK
def create_quality_tool_definition():
    """Create tool definition for Strands SDK."""
    return {
        "name": "analyze_code_quality",
        "description": "Analyzes code quality including complexity, best practices, code duplication, and maintainability metrics.",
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
                "language": {
                    "type": "string",
                    "description": "Primary programming language (optional, auto-detected if not provided)",
                },
            },
            "required": ["code_diff", "file_paths"],
        },
    }
