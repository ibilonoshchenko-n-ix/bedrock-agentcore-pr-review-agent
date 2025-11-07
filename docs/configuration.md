# Configuration Guide

Comprehensive guide for customizing the Code Review Agent.

## Table of Contents

1. [Environment Variables](#environment-variables)
2. [Agent Configuration](#agent-configuration)
3. [Security Patterns](#security-patterns)
4. [Quality Patterns](#quality-patterns)
5. [Review Templates](#review-templates)
6. [AWS Resources](#aws-resources)

---

## Environment Variables

### Required Variables

```bash
# AWS Configuration
AWS_ACCESS_KEY_ID=your_access_key          # AWS access key
AWS_SECRET_ACCESS_KEY=your_secret_key      # AWS secret key
AWS_REGION=us-east-1                       # AWS region (must support Bedrock)

# GitHub Configuration
GITHUB_TOKEN=ghp_xxxxx                     # GitHub personal access token
GITHUB_REPO=owner/repo                     # Default repository (optional)
```

### Optional Variables

```bash
# GitHub Webhook (Recommended for Production)
GITHUB_WEBHOOK_SECRET=your_secret          # Webhook signature secret

# Jira Integration (For Requirements Validation)
JIRA_URL=https://domain.atlassian.net/    # Jira instance URL
JIRA_EMAIL=user@example.com               # Jira account email
JIRA_API_TOKEN=xxxxx                      # Jira API token
```

### Lambda Environment Variables

Set via SAM template or AWS Console:

```yaml
# In deployment/template.yaml
Environment:
  Variables:
    GITHUB_TOKEN: !Ref GitHubToken
    GITHUB_WEBHOOK_SECRET: !Ref GitHubWebhookSecret
    JIRA_URL: !Ref JiraUrl
    JIRA_EMAIL: !Ref JiraEmail
    JIRA_API_TOKEN: !Ref JiraApiToken
```

---

## Agent Configuration

### Core Settings

Edit `agentcore/config.py`:

```python
class AWSConfig(BaseModel):
    """AWS configuration."""
    access_key_id: str = Field(default_factory=lambda: os.getenv("AWS_ACCESS_KEY_ID", ""))
    secret_access_key: str = Field(default_factory=lambda: os.getenv("AWS_SECRET_ACCESS_KEY", ""))
    region: str = Field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))

    # Bedrock Model Configuration
    bedrock_model_id: str = Field(default="us.anthropic.claude-sonnet-4-5-v2:0")


class AgentConfig(BaseModel):
    """Agent behavior configuration."""
    temperature: float = 0.1          # Lower = more consistent, Higher = more creative
    max_tokens: int = 4096            # Maximum response length
    max_tool_iterations: int = 10     # Max tool calls per review
```

### Adjusting Review Behavior

**For more consistent reviews** (recommended):
```python
temperature: float = 0.05
```

**For more creative/varied reviews**:
```python
temperature: float = 0.3
```

**For shorter reviews**:
```python
max_tokens: int = 2048
```

**For longer, more detailed reviews**:
```python
max_tokens: int = 8192
```

---

## Security Patterns

### Customizing Security Detection

Edit `agentcore/tools/security_tool.py`:

```python
SECURITY_PATTERNS = {
    "your_pattern_name": {
        "patterns": [
            r'your_regex_pattern_here',
            r'another_pattern',
        ],
        "severity": "CRITICAL",  # CRITICAL, HIGH, MEDIUM, LOW
        "description": "Brief description of the vulnerability",
        "recommendation": "How to fix it",
    },
}
```

### Example: Adding Custom Pattern

```python
# Detect hardcoded IP addresses
"hardcoded_ip": {
    "patterns": [
        r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
    ],
    "severity": "LOW",
    "description": "Hardcoded IP address detected",
    "recommendation": "Use environment variables or configuration files for IP addresses",
},

# Detect missing authentication decorators (Flask)
"missing_auth_decorator": {
    "patterns": [
        r'@app\.route\([^)]*\)[\s\n]+def\s+(?!login|register|public)',
    ],
    "severity": "HIGH",
    "description": "Endpoint may be missing authentication",
    "recommendation": "Add @login_required or similar auth decorator",
},
```

### Language-Specific Patterns

Add patterns for specific languages:

```python
# Python-specific
"python_eval": {
    "patterns": [r'\beval\s*\(', r'\bexec\s*\('],
    "severity": "CRITICAL",
    "description": "Use of eval() or exec() is dangerous",
    "recommendation": "Use ast.literal_eval() or remove dynamic code execution",
},

# JavaScript-specific
"js_prototype_pollution": {
    "patterns": [r'__proto__\s*=', r'constructor\s*\[\s*["\']prototype'],
    "severity": "HIGH",
    "description": "Potential prototype pollution vulnerability",
    "recommendation": "Avoid modifying object prototypes with user input",
},

# Go-specific
"go_unsafe_reflect": {
    "patterns": [r'reflect\.\w+\s*\('],
    "severity": "MEDIUM",
    "description": "Use of reflection may bypass type safety",
    "recommendation": "Avoid reflection with untrusted input",
},
```

### Adjusting Severity Thresholds

Modify scoring in `security_tool.py`:

```python
def _calculate_security_score(self, severity_counts: Dict[str, int], total_issues: int) -> int:
    """Calculate overall security score (0-100)."""
    if total_issues == 0:
        return 100

    # Adjust these weights to change severity impact
    deductions = (
        severity_counts["CRITICAL"] * 40 +  # Changed from 30
        severity_counts["HIGH"] * 20 +       # Changed from 15
        severity_counts["MEDIUM"] * 10 +     # Changed from 5
        severity_counts["LOW"] * 3           # Changed from 2
    )

    score = max(0, 100 - deductions)
    return score
```

---

## Quality Patterns

### Customizing Code Quality Checks

Edit `agentcore/tools/quality_tool.py`:

```python
QUALITY_PATTERNS = {
    "python": {
        "your_pattern": {
            "pattern": r'your_regex',
            "severity": "MEDIUM",
            "description": "Description of the issue",
        },
    },
}
```

### Example: Adding Custom Quality Checks

```python
# Python: Detect missing type hints
"missing_type_hints": {
    "pattern": r'^\s*def\s+\w+\s*\([^)]*\)\s*:(?!\s*\->)',
    "severity": "LOW",
    "description": "Function missing return type hint",
},

# Python: Detect TODO comments in production
"todo_comments": {
    "pattern": r'#\s*TODO\s*:',
    "severity": "LOW",
    "description": "TODO comment should be resolved",
},

# JavaScript: Detect console.error in production
"console_error": {
    "pattern": r'\bconsole\.error\s*\(',
    "severity": "LOW",
    "description": "console.error in production code",
},
```

### Adjusting Complexity Thresholds

```python
def _check_complexity(self, code: str, file_path: str) -> List[Dict[str, Any]]:
    """Check code complexity."""
    # Adjust this threshold (default: 10)
    complexity_threshold = 15  # Allow more complexity

    if current_function and function_complexity > complexity_threshold:
        findings.append({...})
```

### Customizing Maintainability Score

```python
def _calculate_maintainability_score(
    self,
    findings: List[Dict[str, Any]],
    metrics: Dict[str, Any]
) -> int:
    """Calculate maintainability score (0-100)."""
    # Adjust deduction weights
    deductions = sum(
        15 if f["severity"] == "HIGH" else      # Changed from 10
        8 if f["severity"] == "MEDIUM" else     # Changed from 5
        3                                        # Changed from 2
        for f in findings
    )

    # Adjust large PR penalty
    if metrics["total_lines_added"] > 1000:     # Changed from 500
        deductions += 15                         # Changed from 10
    elif metrics["total_lines_added"] > 500:    # Changed from 200
        deductions += 8                          # Changed from 5

    return max(0, 100 - deductions)
```

---

## Review Templates

### Customizing Review Format

Edit `agentcore/prompts/review_template.py`:

```python
REVIEW_TEMPLATE = """## 🤖 Your Custom Title

### Your Custom Section
{your_custom_content}

{summary}
{security_analysis}
{code_quality}
{requirements_coverage}
{detailed_findings}
{recommendations}
{verdict}

---
*Your custom footer*
"""
```

### Modifying Section Formatting

#### Security Section

```python
def format_security_section(security_results: dict) -> str:
    """Customize security section format."""
    # Add your custom formatting logic
    if not security_results:
        return "⚠️ Your custom message"

    # Change emojis
    emoji_map = {
        "CRITICAL": "🚨",  # Changed from 🔴
        "HIGH": "⚠️",      # Changed from 🟠
        "MEDIUM": "ℹ️",    # Changed from 🟡
        "LOW": "✓",        # Changed from 🟢
    }

    # Add custom content
    lines = [
        f"**Your Custom Header**",
        f"Score: {security_results.get('security_score', 0)}/100",
        # ... rest of your custom formatting
    ]

    return "\n".join(lines)
```

### Changing Verdict Logic

Edit `determine_verdict()` in `review_template.py`:

```python
def determine_verdict(
    security_results: dict,
    quality_results: dict,
    requirements_results: dict
) -> tuple[str, str]:
    """Customize verdict logic."""

    # Adjust thresholds
    security_threshold = 70    # Changed from 60
    quality_threshold = 60     # Changed from 50
    coverage_threshold = 80    # Changed from 70

    # Add custom logic
    if has_critical_security or security_score < security_threshold:
        verdict = "❌ REQUEST CHANGES"
        explanation = "Your custom message for required changes."
    elif security_score > 90 and maintainability > 85:
        verdict = "✅ APPROVE"
        explanation = "Your custom approval message."
    else:
        verdict = "💬 COMMENT"
        explanation = "Your custom comment message."

    return verdict, explanation
```

---

## AWS Resources

### Lambda Configuration

Edit `deployment/template.yaml`:

```yaml
CodeReviewFunction:
  Type: AWS::Serverless::Function
  Properties:
    FunctionName: code-review-agent
    Timeout: 300                    # Adjust timeout (60-900 seconds)
    MemorySize: 1024               # Adjust memory (128-10240 MB)
    Runtime: python3.12            # Python version
    ReservedConcurrentExecutions: 5 # Limit concurrent executions
```

### API Gateway Configuration

```yaml
CodeReviewApi:
  Type: AWS::Serverless::Api
  Properties:
    Name: code-review-webhook-api
    StageName: prod
    # Add throttling
    MethodSettings:
      - ResourcePath: "/*"
        HttpMethod: "*"
        ThrottlingBurstLimit: 10
        ThrottlingRateLimit: 5
    # Add custom domain
    Domain:
      DomainName: api.yourdomain.com
      CertificateArn: arn:aws:acm:...
```

### CloudWatch Logs

```yaml
CodeReviewLogGroup:
  Type: AWS::Logs::LogGroup
  Properties:
    LogGroupName: !Sub '/aws/lambda/${CodeReviewFunction}'
    RetentionInDays: 30            # Adjust retention (1-3653 days)
```

### Adding CloudWatch Alarms

```yaml
HighErrorRateAlarm:
  Type: AWS::CloudWatch::Alarm
  Properties:
    AlarmName: code-review-agent-high-errors
    AlarmDescription: Alert when error rate is high
    MetricName: Errors
    Namespace: AWS/Lambda
    Statistic: Sum
    Period: 300
    EvaluationPeriods: 1
    Threshold: 5
    ComparisonOperator: GreaterThanThreshold
    Dimensions:
      - Name: FunctionName
        Value: !Ref CodeReviewFunction
    AlarmActions:
      - !Ref AlertTopic  # SNS topic for notifications
```

---

## System Prompt Customization

### Modifying Agent Behavior

Edit `agentcore/prompts/system_prompt.py`:

```python
SYSTEM_PROMPT = """You are an expert code review agent.

# Your Custom Instructions

Add your specific guidelines here:
- Focus on specific patterns
- Ignore certain file types
- Emphasize particular aspects
- Use specific terminology

# Review Process

Modify the review process:
1. Your custom step 1
2. Your custom step 2
...

# Review Tone

Customize the tone:
- Be more/less strict
- Focus on education vs enforcement
- Add humor (or not)
- Use specific language style

"""
```

### Adding Custom Review Criteria

```python
SYSTEM_PROMPT = """
...

# Custom Criteria

## Performance
- Check for O(n²) algorithms in loops
- Identify expensive operations in hot paths
- Verify caching is used appropriately

## Accessibility
- Check for alt text on images
- Verify keyboard navigation
- Ensure color contrast ratios

## Documentation
- All public APIs must have docstrings
- Complex algorithms need inline comments
- README updated for new features

"""
```

---

## Advanced Configuration

### Multiple Review Profiles

Create different configurations for different repositories:

```python
# config.py
REVIEW_PROFILES = {
    "strict": {
        "security_threshold": 90,
        "quality_threshold": 80,
        "temperature": 0.05,
    },
    "balanced": {
        "security_threshold": 70,
        "quality_threshold": 60,
        "temperature": 0.1,
    },
    "lenient": {
        "security_threshold": 50,
        "quality_threshold": 40,
        "temperature": 0.2,
    },
}

# Select profile based on repository or PR labels
profile = REVIEW_PROFILES.get(repo_config, "balanced")
```

### Conditional Rules

Apply different rules based on file types:

```python
# In tools
def should_check_pattern(file_path: str, pattern_name: str) -> bool:
    """Determine if pattern should be checked for this file."""

    # Skip test files for certain patterns
    if "test" in file_path and pattern_name == "print_statement":
        return False

    # Only check security patterns in production code
    if "vendor/" in file_path or "node_modules/" in file_path:
        return False

    return True
```

### Custom Notification Format

Send notifications to Slack, Teams, or email:

```python
# In lambda/handler.py
def send_notification(pr_data, review_summary):
    """Send custom notification after review."""

    # Slack webhook
    slack_webhook = os.getenv("SLACK_WEBHOOK_URL")
    if slack_webhook:
        payload = {
            "text": f"Code review completed for PR #{pr_data['number']}",
            "blocks": [...]
        }
        requests.post(slack_webhook, json=payload)
```

---

## Configuration Best Practices

1. **Start with defaults** - Use default settings initially
2. **Adjust gradually** - Make small changes and observe impact
3. **Test locally** - Always test with `test_local.py` before deploying
4. **Document changes** - Keep track of what you've customized
5. **Version control** - Commit configuration changes
6. **Monitor impact** - Watch metrics after configuration changes
7. **Get team feedback** - Involve developers in tuning

---

## Configuration Examples

### For Open Source Projects

```python
# More lenient, focus on security
AgentConfig(
    temperature=0.15,
    max_tokens=2048,
)

SECURITY_PATTERNS = {
    # Keep all security patterns
    ...
}

# Reduce quality strictness
quality_threshold = 40
```

### For Enterprise Production

```python
# Strict, comprehensive reviews
AgentConfig(
    temperature=0.05,
    max_tokens=8192,
)

# Additional enterprise patterns
"pii_exposure": {...},
"compliance_check": {...},
"license_validation": {...},
```

### For Rapid Prototyping

```python
# Fast, focused on critical issues only
AgentConfig(
    temperature=0.1,
    max_tokens=1024,
)

# Only CRITICAL and HIGH severity
severity_filter = ["CRITICAL", "HIGH"]
```

---

**Need help with configuration?** Check the [troubleshooting guide](troubleshooting.md) or test locally with `test_local.py`.
