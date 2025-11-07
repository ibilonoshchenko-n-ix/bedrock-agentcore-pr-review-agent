"""Security analysis tool for code review."""

import re
import json
from typing import Dict, Any, List
from pathlib import Path


class SecurityTool:
    """Tool for analyzing code for security vulnerabilities."""

    # OWASP Top 10 and common vulnerability patterns
    SECURITY_PATTERNS = {
        "sql_injection": {
            "patterns": [
                r'execute\s*\(\s*["\'].*\+.*["\']',  # String concatenation in SQL
                r'execute\s*\(\s*f["\']',  # f-strings in SQL
                r'cursor\.execute\s*\([^,]*%',  # Old-style string formatting
                r'\.format\s*\(.*\).*execute',  # .format() in SQL
                r'SELECT.*FROM.*WHERE.*\+',  # SQL with concatenation
            ],
            "severity": "CRITICAL",
            "description": "Potential SQL Injection vulnerability",
            "recommendation": "Use parameterized queries or ORM methods. Never concatenate user input into SQL queries.",
        },
        "xss": {
            "patterns": [
                r'innerHTML\s*=',  # Direct innerHTML assignment
                r'dangerouslySetInnerHTML',  # React dangerouslySetInnerHTML
                r'document\.write\s*\(',  # document.write
                r'eval\s*\(',  # eval() usage
                r'\.html\s*\(',  # jQuery .html()
            ],
            "severity": "HIGH",
            "description": "Potential Cross-Site Scripting (XSS) vulnerability",
            "recommendation": "Sanitize user input before rendering. Use textContent instead of innerHTML, avoid eval().",
        },
        "hardcoded_secrets": {
            "patterns": [
                r'password\s*=\s*["\'][^"\']{8,}["\']',  # Hardcoded passwords
                r'api[_-]?key\s*=\s*["\'][^"\']{20,}["\']',  # API keys
                r'secret\s*=\s*["\'][^"\']{20,}["\']',  # Secrets
                r'token\s*=\s*["\'][^"\']{20,}["\']',  # Tokens
                r'AWS_SECRET_ACCESS_KEY\s*=',  # AWS credentials
                r'PRIVATE[_-]KEY\s*=',  # Private keys
            ],
            "severity": "CRITICAL",
            "description": "Hardcoded credentials or secrets detected",
            "recommendation": "Use environment variables or secret management services (AWS Secrets Manager, HashiCorp Vault).",
        },
        "command_injection": {
            "patterns": [
                r'os\.system\s*\(',  # os.system
                r'subprocess\.call\s*\([^,]*shell\s*=\s*True',  # subprocess with shell=True
                r'exec\s*\(',  # exec()
                r'eval\s*\(',  # eval()
                r'__import__\s*\(',  # Dynamic imports
            ],
            "severity": "CRITICAL",
            "description": "Potential Command Injection vulnerability",
            "recommendation": "Avoid shell=True, use subprocess with list arguments, validate and sanitize all inputs.",
        },
        "path_traversal": {
            "patterns": [
                r'open\s*\([^)]*\+',  # File operations with concatenation
                r'os\.path\.join\s*\([^)]*input',  # Path joining with user input
                r'\.\./',  # Directory traversal attempts
                r'readFile\s*\([^)]*\+',  # File reading with concatenation
            ],
            "severity": "HIGH",
            "description": "Potential Path Traversal vulnerability",
            "recommendation": "Validate file paths, use os.path.abspath() and check if path is within allowed directory.",
        },
        "insecure_deserialization": {
            "patterns": [
                r'pickle\.loads?\s*\(',  # Pickle deserialization
                r'yaml\.load\s*\([^,)]*\)',  # Unsafe YAML loading (without SafeLoader)
                r'jsonpickle\.decode',  # JSONPickle
                r'marshal\.loads',  # Marshal
            ],
            "severity": "CRITICAL",
            "description": "Insecure deserialization detected",
            "recommendation": "Use safe deserialization methods (json.loads, yaml.safe_load), validate data structure.",
        },
        "weak_crypto": {
            "patterns": [
                r'hashlib\.md5\s*\(',  # MD5
                r'hashlib\.sha1\s*\(',  # SHA1
                r'random\.random\s*\(',  # Weak random for security
                r'DES|RC4',  # Weak encryption algorithms
            ],
            "severity": "MEDIUM",
            "description": "Weak cryptographic algorithm detected",
            "recommendation": "Use strong algorithms: SHA256+, AES-256, secrets module for random values.",
        },
        "missing_authentication": {
            "patterns": [
                r'@app\.route\s*\([^)]*\)[\s\n]*def\s+(?!login|public)',  # Flask routes without auth
                r'@route\s*\([^)]*\)(?!.*@login_required)',  # Routes without auth decorator
            ],
            "severity": "MEDIUM",
            "description": "Endpoint may be missing authentication",
            "recommendation": "Ensure all sensitive endpoints require authentication.",
        },
        "insecure_random": {
            "patterns": [
                r'random\.(random|randint|choice)\s*\(',  # Using random instead of secrets
            ],
            "severity": "LOW",
            "description": "Using insecure random number generator for security-sensitive operations",
            "recommendation": "Use secrets module for cryptographic randomness.",
        },
        "xxe": {
            "patterns": [
                r'etree\.parse\s*\(',  # lxml parse without protection
                r'ElementTree\.parse\s*\(',  # XML parsing
                r'parseString\s*\(',  # XML parsing
            ],
            "severity": "HIGH",
            "description": "Potential XML External Entity (XXE) vulnerability",
            "recommendation": "Disable external entity processing in XML parsers.",
        },
        "csrf": {
            "patterns": [
                r'@app\.route\s*\([^)]*methods\s*=\s*\[[^]]*["\']POST["\']',  # POST without CSRF
            ],
            "severity": "MEDIUM",
            "description": "POST endpoint may be missing CSRF protection",
            "recommendation": "Implement CSRF tokens for state-changing operations.",
        },
        "debug_enabled": {
            "patterns": [
                r'DEBUG\s*=\s*True',  # Debug mode enabled
                r'app\.run\s*\([^)]*debug\s*=\s*True',  # Flask debug mode
                r'app\.debug\s*=\s*True',  # Debug flag
            ],
            "severity": "MEDIUM",
            "description": "Debug mode enabled in production code",
            "recommendation": "Disable debug mode in production environments.",
        },
    }

    def analyze_code_security(self, code_diff: str, file_paths: List[str]) -> Dict[str, Any]:
        """
        Analyze code for security vulnerabilities.

        Args:
            code_diff: The git diff of code changes
            file_paths: List of changed file paths

        Returns:
            Dictionary containing security analysis results
        """
        findings = []
        severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}

        # Analyze each file in the diff
        for file_path in file_paths:
            # Extract added lines from diff for this file
            added_lines = self._extract_added_lines(code_diff, file_path)

            # Check each security pattern
            for vuln_type, config in self.SECURITY_PATTERNS.items():
                for pattern in config["patterns"]:
                    matches = re.finditer(pattern, added_lines, re.IGNORECASE)
                    for match in matches:
                        line_num = added_lines[:match.start()].count('\n') + 1
                        findings.append({
                            "type": vuln_type,
                            "severity": config["severity"],
                            "file": file_path,
                            "line": line_num,
                            "description": config["description"],
                            "recommendation": config["recommendation"],
                            "code_snippet": match.group(0),
                        })
                        severity_counts[config["severity"]] += 1

        # Check for sensitive file changes
        sensitive_files = self._check_sensitive_files(file_paths)
        if sensitive_files:
            findings.extend(sensitive_files)

        # Overall security score (0-100)
        security_score = self._calculate_security_score(severity_counts, len(findings))

        return {
            "findings": findings,
            "severity_counts": severity_counts,
            "total_issues": len(findings),
            "security_score": security_score,
            "has_critical": severity_counts["CRITICAL"] > 0,
            "recommendation": self._get_overall_recommendation(severity_counts),
        }

    def _extract_added_lines(self, diff: str, file_path: str) -> str:
        """Extract only the added lines from diff for a specific file."""
        added_lines = []
        in_file = False
        for line in diff.split('\n'):
            if line.startswith('--- a/') or line.startswith('+++ b/'):
                in_file = file_path in line
            elif in_file and line.startswith('+') and not line.startswith('+++'):
                added_lines.append(line[1:])  # Remove the '+' prefix
        return '\n'.join(added_lines)

    def _check_sensitive_files(self, file_paths: List[str]) -> List[Dict[str, Any]]:
        """Check if sensitive files are being modified."""
        findings = []
        sensitive_patterns = {
            r'\.env$': "Environment file containing secrets",
            r'secrets?\.ya?ml$': "Secrets configuration file",
            r'credentials?\.json$': "Credentials file",
            r'\.aws/credentials$': "AWS credentials file",
            r'\.ssh/': "SSH keys directory",
            r'private.*\.pem$': "Private key file",
            r'\.key$': "Key file",
        }

        for file_path in file_paths:
            for pattern, description in sensitive_patterns.items():
                if re.search(pattern, file_path, re.IGNORECASE):
                    findings.append({
                        "type": "sensitive_file_change",
                        "severity": "HIGH",
                        "file": file_path,
                        "line": 0,
                        "description": f"Modification to sensitive file: {description}",
                        "recommendation": "Ensure no secrets are committed. Use .gitignore.",
                        "code_snippet": file_path,
                    })
                    break

        return findings

    def _calculate_security_score(self, severity_counts: Dict[str, int], total_issues: int) -> int:
        """Calculate overall security score (0-100)."""
        if total_issues == 0:
            return 100

        # Weight by severity
        deductions = (
            severity_counts["CRITICAL"] * 30 +
            severity_counts["HIGH"] * 15 +
            severity_counts["MEDIUM"] * 5 +
            severity_counts["LOW"] * 2
        )

        score = max(0, 100 - deductions)
        return score

    def _get_overall_recommendation(self, severity_counts: Dict[str, int]) -> str:
        """Get overall security recommendation."""
        if severity_counts["CRITICAL"] > 0:
            return "BLOCK: Critical security vulnerabilities must be fixed before merge."
        elif severity_counts["HIGH"] > 2:
            return "REQUEST CHANGES: Multiple high-severity security issues found."
        elif severity_counts["HIGH"] > 0 or severity_counts["MEDIUM"] > 5:
            return "REQUEST CHANGES: Security issues should be addressed."
        elif severity_counts["MEDIUM"] > 0 or severity_counts["LOW"] > 0:
            return "APPROVE WITH COMMENTS: Minor security improvements recommended."
        else:
            return "APPROVE: No security issues detected."


# Tool definition for Strands SDK
def create_security_tool_definition():
    """Create tool definition for Strands SDK."""
    return {
        "name": "analyze_code_security",
        "description": "Analyzes code changes for security vulnerabilities including SQL injection, XSS, hardcoded secrets, command injection, and other OWASP Top 10 issues.",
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
            },
            "required": ["code_diff", "file_paths"],
        },
    }
