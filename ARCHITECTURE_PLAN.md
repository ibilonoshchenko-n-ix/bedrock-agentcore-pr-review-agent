# AWS Bedrock AgentCore Code Review Agent - Architecture Plan

## Executive Summary

This document outlines the architecture for an intelligent code review agent using AWS Bedrock AgentCore with Claude Sonnet 4.5 and Strands SDK. The system will automatically review GitHub Pull Requests, validate against Jira requirements, and provide comprehensive feedback.

## System Architecture

### Core Components

1. **GitHub Webhook Handler (AWS Lambda)**
   - Receives PR events and "agent review" comments
   - Validates webhook signatures
   - Triggers AgentCore orchestration
   - Posts review results back to GitHub

2. **AWS Bedrock AgentCore Orchestrator**
   - Uses Claude Sonnet 4.5 via Inference Profile
   - Implements Strands SDK for tool orchestration
   - Manages multi-step reasoning and tool execution
   - Coordinates between GitHub, Jira, and analysis tools

3. **Custom Tools**
   - **GitHub Tool**: Fetch PR content, files changed, commits, comments
   - **Jira Tool**: Retrieve ticket details, requirements, acceptance criteria
   - **Code Analysis Tool**: Security scanning, best practices validation
   - **Review Generator Tool**: Creates structured review comments

### Architecture Decision: Lambda + AgentCore Hybrid

**Decision**: Keep Lambda as webhook handler, AgentCore handles all intelligence

**Rationale**:
- Lambda provides stable webhook endpoint for GitHub
- AgentCore focuses on intelligent orchestration and decision-making
- Separation of concerns: Lambda = infrastructure, AgentCore = intelligence
- Easier to test and debug
- Lambda handles GitHub authentication and response posting
- AgentCore uses tools to gather data and make decisions

## Data Flow

```
GitHub PR Event/Comment
        ↓
GitHub Webhook (POST)
        ↓
API Gateway
        ↓
Lambda Function (Webhook Handler)
        ↓
Extract PR info (number, repo, action)
        ↓
Invoke AgentCore with context
        ↓
╔═══════════════════════════════════════════╗
║     AWS Bedrock AgentCore                 ║
║     (Claude Sonnet 4.5)                   ║
║                                           ║
║  Tool 1: fetch_pr_details()              ║
║    → Get PR diff, files, metadata         ║
║                                           ║
║  Tool 2: fetch_jira_ticket()             ║
║    → Get requirements if ticket linked    ║
║                                           ║
║  Tool 3: analyze_code_security()         ║
║    → Check for vulnerabilities            ║
║                                           ║
║  Tool 4: analyze_code_quality()          ║
║    → Validate best practices              ║
║                                           ║
║  Tool 5: validate_requirements()         ║
║    → Match code against Jira requirements ║
║                                           ║
║  Reasoning: Synthesize comprehensive     ║
║             review with recommendations   ║
╚═══════════════════════════════════════════╝
        ↓
Return review result to Lambda
        ↓
Lambda posts review comment to GitHub PR
        ↓
Complete
```

## Technical Stack

### AWS Services
- **AWS Bedrock**: Claude Sonnet 4.5 with Inference Profile
- **AWS Lambda**: Python 3.12 runtime
- **API Gateway**: REST API for webhook endpoint
- **IAM**: Roles and policies for secure access
- **CloudWatch**: Logging and monitoring
- **Systems Manager Parameter Store**: Secure credential storage (optional)

### Python Dependencies
- `boto3`: AWS SDK
- `strands-sdk`: AgentCore orchestration framework
- `requests`: HTTP client for GitHub/Jira APIs
- `PyGithub`: GitHub API client
- `jira`: Jira API client
- `python-dotenv`: Environment variable management
- `bandit`: Security vulnerability scanning
- `pylint`: Code quality analysis

### Development Tools
- `pytest`: Testing framework
- `moto`: AWS mocking for tests
- `black`: Code formatting
- `mypy`: Type checking

## Component Design

### 1. Lambda Function Structure

```
lambda_function/
├── handler.py              # Main Lambda handler
├── github_client.py        # GitHub API wrapper
├── agentcore_client.py     # AgentCore invocation
├── requirements.txt        # Dependencies
└── utils.py                # Helper functions
```

**Key Responsibilities**:
- Verify GitHub webhook signatures (HMAC-SHA256)
- Parse PR events (opened, synchronize, reopened, issue_comment)
- Filter for "agent review" trigger comments
- Invoke AgentCore with PR context
- Post formatted review comments to GitHub
- Handle errors and retry logic

### 2. AgentCore Agent Structure

```
agentcore/
├── agent.py                # Main agent orchestrator
├── tools/
│   ├── __init__.py
│   ├── github_tool.py      # PR data retrieval
│   ├── jira_tool.py        # Ticket information
│   ├── security_tool.py    # Security analysis
│   ├── quality_tool.py     # Code quality checks
│   └── requirements_tool.py # Requirement validation
├── prompts/
│   ├── system_prompt.py    # Agent system instructions
│   └── review_template.py  # Review output format
├── config.py               # Configuration management
└── requirements.txt        # Python dependencies
```

**Agent Configuration**:
```python
{
    "model_id": "us.anthropic.claude-sonnet-4-5-v2:0",
    "inference_profile": "us.anthropic.claude-sonnet-4-5-v2:0",
    "temperature": 0.1,  # Low temperature for consistent reviews
    "max_tokens": 4096,
    "tools": [
        "fetch_pr_details",
        "fetch_jira_ticket",
        "analyze_code_security",
        "analyze_code_quality",
        "validate_requirements"
    ]
}
```

### 3. Tools Implementation

#### Tool 1: GitHub PR Tool
```python
def fetch_pr_details(pr_number: int, repo: str) -> dict:
    """
    Fetches PR information including:
    - Diff of all changed files
    - Commit messages
    - PR description
    - Linked issues/tickets
    - File list with additions/deletions
    """
```

#### Tool 2: Jira Ticket Tool
```python
def fetch_jira_ticket(ticket_id: str) -> dict:
    """
    Retrieves Jira ticket information:
    - Summary and description
    - Acceptance criteria
    - Requirements
    - Status and priority
    """
```

#### Tool 3: Security Analysis Tool
```python
def analyze_code_security(code_diff: str, file_paths: list) -> dict:
    """
    Performs security analysis:
    - SQL injection vulnerabilities
    - XSS vulnerabilities
    - Hardcoded secrets/credentials
    - Insecure dependencies
    - OWASP Top 10 checks
    - Unsafe deserialization
    - Command injection
    """
```

#### Tool 4: Code Quality Tool
```python
def analyze_code_quality(code_diff: str, language: str) -> dict:
    """
    Analyzes code quality:
    - Code complexity
    - Best practices adherence
    - Design patterns
    - Code duplication
    - Documentation completeness
    - Test coverage indicators
    """
```

#### Tool 5: Requirements Validation Tool
```python
def validate_requirements(code_diff: str, requirements: dict) -> dict:
    """
    Validates code against requirements:
    - Maps code changes to requirements
    - Identifies missing implementations
    - Checks acceptance criteria coverage
    """
```

## Security Considerations

### Credential Management
1. **Never hardcode credentials** in code
2. Store in `.env` for local development
3. Use AWS Systems Manager Parameter Store for production
4. Lambda environment variables encrypted with KMS

### GitHub Webhook Security
1. Verify webhook signatures using HMAC-SHA256
2. Validate payload structure
3. Rate limiting on API Gateway
4. IP allowlisting (optional)

### IAM Permissions (Least Privilege)
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": "arn:aws:bedrock:*::foundation-model/anthropic.claude-sonnet-4-5-v2:0"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:*:*:*"
    }
  ]
}
```

## Review Output Format

The agent will generate structured reviews:

```markdown
## 🤖 AI Code Review

### Summary
[High-level summary of changes]

### Security Analysis
- ✅ No security vulnerabilities detected
- ⚠️ Warning: Potential SQL injection in `file.py:123`
- ❌ Critical: Hardcoded API key in `config.py:45`

### Code Quality
- **Complexity**: Medium (3 functions with cyclomatic complexity > 10)
- **Best Practices**: 85% adherence
- **Documentation**: Missing docstrings in 4 functions

### Requirements Coverage
- ✅ Requirement REQ-001: Implemented
- ✅ Requirement REQ-002: Implemented
- ⚠️ Requirement REQ-003: Partially implemented

### Architectural Decisions
- Good: Separation of concerns in service layer
- Concern: Direct database access in controller layer
- Suggestion: Consider implementing repository pattern

### Recommendations
**Verdict**: REQUEST CHANGES

**Priority Issues**:
1. Fix SQL injection vulnerability in user_service.py:156
2. Remove hardcoded credentials
3. Add input validation for user endpoints

**Improvements**:
1. Add unit tests for new authentication logic
2. Extract magic numbers to constants
3. Improve error handling in API layer

### Detailed Findings
[Line-by-line comments with file paths and line numbers]
```

## Deployment Architecture

### Infrastructure as Code (AWS SAM/CloudFormation)

```yaml
# template.yaml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Resources:
  CodeReviewFunction:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: python3.12
      Handler: handler.lambda_handler
      Timeout: 300
      MemorySize: 1024
      Environment:
        Variables:
          BEDROCK_MODEL_ID: "us.anthropic.claude-sonnet-4-5-v2:0"
      Policies:
        - Version: '2012-10-17'
          Statement:
            - Effect: Allow
              Action: bedrock:InvokeModel
              Resource: '*'
      Events:
        WebhookApi:
          Type: Api
          Properties:
            Path: /webhook
            Method: POST
```

### Deployment Steps

1. **Setup AWS Credentials**
   ```bash
   aws configure
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Deploy Lambda Function**
   ```bash
   sam build
   sam deploy --guided
   ```

4. **Configure GitHub Webhook**
   - URL: `https://{api-gateway-url}/webhook`
   - Content type: `application/json`
   - Events: `Pull request`, `Issue comment`
   - Secret: Generate secure webhook secret

5. **Test Deployment**
   ```bash
   python test_deployment.py
   ```

## Monitoring and Logging

### CloudWatch Metrics
- Lambda invocation count
- Lambda duration
- Lambda errors
- Bedrock token usage
- GitHub API rate limits

### Logging Strategy
- Structured JSON logs
- Log levels: DEBUG, INFO, WARNING, ERROR
- Include correlation IDs for request tracing
- Sensitive data redaction

### Alerting
- Lambda error rate > 5%
- Lambda timeout rate > 2%
- Bedrock throttling errors
- GitHub API rate limit approaching

## Cost Estimation

### AWS Bedrock (Claude Sonnet 4.5)
- Input: $3.00 per million tokens
- Output: $15.00 per million tokens
- Estimated: ~5,000 tokens per review
- Cost per review: ~$0.03

### AWS Lambda
- 1024 MB memory, 60 second average duration
- $0.0000166667 per GB-second
- Cost per review: ~$0.001

### Total Estimated Cost
- **Per review**: ~$0.031
- **100 reviews/day**: ~$3.10/day (~$93/month)
- **500 reviews/day**: ~$15.50/day (~$465/month)

## Testing Strategy

### Unit Tests
- Test each tool independently
- Mock GitHub/Jira APIs
- Test security detection patterns
- Test review generation

### Integration Tests
- Test Lambda + AgentCore flow
- Test with real GitHub webhooks (test repo)
- Validate review quality

### Test Coverage Target
- Minimum 80% code coverage
- 100% coverage for security-critical paths

## Error Handling

### Retry Strategy
- GitHub API failures: 3 retries with exponential backoff
- Jira API failures: 3 retries with exponential backoff
- Bedrock throttling: Exponential backoff with jitter

### Fallback Behavior
- If Jira ticket not found: Review without requirements validation
- If code too large: Chunk analysis with summary aggregation
- If Bedrock unavailable: Queue for later processing

## Future Enhancements

### Phase 2
- Support for GitLab and Bitbucket
- Custom rule configuration per repository
- Review history and trend analysis
- Multi-language support improvements

### Phase 3
- Auto-fix suggestions with code patches
- Integration with CI/CD pipelines
- Team performance analytics
- Custom security rule engine

### Phase 4
- Fine-tuned model for specific codebase patterns
- Real-time code suggestions during development
- Predictive bug detection
- Technical debt tracking

## Project Structure

```
code-review-agent/
├── .env.example                # Example environment variables
├── .gitignore                  # Git ignore patterns
├── README.md                   # Setup and usage guide
├── ARCHITECTURE_PLAN.md        # This document
├── requirements.txt            # Python dependencies
├── setup.py                    # Package setup
├── lambda/
│   ├── handler.py              # Lambda entry point
│   ├── github_client.py        # GitHub API wrapper
│   ├── agentcore_client.py     # AgentCore invocation
│   ├── requirements.txt        # Lambda dependencies
│   └── utils.py                # Helper functions
├── agentcore/
│   ├── __init__.py
│   ├── agent.py                # Main agent logic
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── github_tool.py
│   │   ├── jira_tool.py
│   │   ├── security_tool.py
│   │   ├── quality_tool.py
│   │   └── requirements_tool.py
│   ├── prompts/
│   │   ├── system_prompt.py
│   │   └── review_template.py
│   └── config.py
├── tests/
│   ├── __init__.py
│   ├── test_lambda.py
│   ├── test_agent.py
│   ├── test_tools.py
│   └── fixtures/
├── deployment/
│   ├── template.yaml           # SAM/CloudFormation template
│   ├── samconfig.toml          # SAM configuration
│   └── deploy.sh               # Deployment script
└── docs/
    ├── setup.md                # Detailed setup guide
    ├── configuration.md        # Configuration options
    └── troubleshooting.md      # Common issues
```

## Implementation Phases

### Phase 1: Core Infrastructure (Day 1-2)
- ✅ Create project structure
- ✅ Implement Lambda webhook handler
- ✅ Set up GitHub client
- ✅ Basic AgentCore integration
- ✅ Deploy to AWS

### Phase 2: AgentCore Tools (Day 3-4)
- ✅ Implement GitHub PR tool
- ✅ Implement Jira tool
- ✅ Implement security analysis tool
- ✅ Implement code quality tool
- ✅ Implement requirements validation tool

### Phase 3: Agent Orchestration (Day 5-6)
- ✅ Configure Strands SDK
- ✅ Implement agent reasoning loop
- ✅ Create review generation logic
- ✅ Format output for GitHub

### Phase 4: Testing & Refinement (Day 7-8)
- ✅ Write comprehensive tests
- ✅ Test with real PRs
- ✅ Refine prompts and review quality
- ✅ Add error handling and logging

### Phase 5: Documentation & Deployment (Day 9-10)
- ✅ Write README and setup guide
- ✅ Create deployment automation
- ✅ Add configuration examples
- ✅ Final testing and validation

## Success Criteria

1. ✅ Agent successfully triggers on PR events
2. ✅ Reviews posted within 2 minutes of trigger
3. ✅ Security vulnerabilities detected with >90% accuracy
4. ✅ Zero false positives on common patterns
5. ✅ Clear, actionable feedback in reviews
6. ✅ Successful Jira requirement validation
7. ✅ Easy deployment for new users (< 30 minutes)
8. ✅ Comprehensive documentation
9. ✅ Cost per review < $0.05
10. ✅ Zero credential leaks or security issues

## References

- AWS Bedrock AgentCore: https://github.com/awslabs/amazon-bedrock-agentcore-samples
- Strands SDK Documentation
- GitHub Webhooks: https://docs.github.com/webhooks
- Jira REST API: https://developer.atlassian.com/cloud/jira/platform/rest/v3/
- OWASP Top 10: https://owasp.org/www-project-top-ten/
- AWS SAM: https://aws.amazon.com/serverless/sam/

---

**Document Version**: 1.0
**Last Updated**: 2025-11-07
**Author**: AWS Architect & Python Specialist
**Status**: Ready for Implementation
