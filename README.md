# 🤖 AWS Bedrock AgentCore Code Review Agent

An intelligent, automated code review agent powered by **AWS Bedrock AgentCore** with **Claude Sonnet 4.5** and the **Strands SDK**. This agent automatically reviews GitHub Pull Requests, validates security vulnerabilities, checks code quality, and verifies requirements against Jira tickets.

## ✨ Features

- **🔒 Security Analysis**: Detects SQL injection, XSS, hardcoded secrets, command injection, and OWASP Top 10 vulnerabilities
- **📈 Code Quality Review**: Analyzes complexity, best practices, maintainability, and code duplication
- **✅ Requirements Validation**: Validates code changes against Jira ticket requirements and acceptance criteria
- **🧠 AI-Powered Insights**: Uses Claude Sonnet 4.5 for intelligent code review synthesis
- **⚡ Automated Workflow**: Triggers automatically on PR creation or via "agent review" comment
- **📝 Comprehensive Reports**: Provides detailed, actionable feedback with line numbers and recommendations

## 🏗️ Architecture

```
GitHub PR Event → API Gateway → Lambda → AgentCore → Claude Sonnet 4.5
                                   ↓
                    Tools: GitHub | Jira | Security | Quality | Requirements
                                   ↓
                    Formatted Review → Posted to GitHub PR
```

## 📋 Prerequisites

1. **AWS Account** with access to Bedrock
2. **Claude Sonnet 4.5** model enabled in AWS Bedrock (region: us-east-1)
3. **GitHub Personal Access Token** with repo permissions
4. **Jira API Token** (optional, for requirements validation)
5. **Python 3.12+**
6. **AWS SAM CLI** for deployment

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Clone or download this repository
cd code-review-agent

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your credentials
nano .env
```

Required configuration in `.env`:

```bash
# AWS Credentials
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1

# GitHub Credentials
GITHUB_TOKEN=your_github_token
GITHUB_REPO=owner/repo-name

# JIRA Credentials (optional)
JIRA_URL=https://your-domain.atlassian.net/
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your_jira_token

# GitHub Webhook Secret (optional but recommended)
GITHUB_WEBHOOK_SECRET=your_webhook_secret
```

### 3. Test Locally

Before deploying, test the agent locally:

```bash
# Test on a specific PR
python test_local.py owner/repo 123

# Example with your repo
python test_local.py ibilonoshchenko-n-ix/genai-tools-suggester 5
```

This will:
1. Fetch the PR details
2. Run all analysis tools
3. Generate a review
4. Show you the review output
5. Optionally post to GitHub

### 4. Deploy to AWS

```bash
# Make sure AWS credentials are configured
aws configure

# Run deployment script
cd deployment
./deploy.sh
```

The deployment script will:
1. Build the Lambda package
2. Deploy via AWS SAM
3. Create API Gateway endpoint
4. Display the webhook URL

### 5. Configure GitHub Webhook

After deployment, configure your GitHub repository webhook:

1. Go to your GitHub repo → **Settings** → **Webhooks** → **Add webhook**

2. Configure webhook:
   - **Payload URL**: `https://<your-api-gateway-url>/prod/webhook` (from deployment output)
   - **Content type**: `application/json`
   - **Secret**: Your `GITHUB_WEBHOOK_SECRET` (if configured)
   - **Events**: Select individual events:
     - ✅ Pull requests
     - ✅ Issue comments
   - **Active**: ✅ Checked

3. Click **Add webhook**

## 📖 Usage

### Automatic Review

The agent automatically reviews PRs when:

1. **New PR is opened**
2. **PR is updated** (new commits)
3. **PR is reopened**

### Manual Trigger

Comment on any PR with:

```
agent review
```

or

```
@agent review
```

The agent will immediately start a review and post results.

## 📊 Review Output

The agent provides comprehensive reviews with:

### Summary
High-level overview of changes with AI-generated insights

### Security Analysis
- Security score (0-100)
- Vulnerability breakdown by severity
- Specific security issues with file paths and line numbers
- Remediation recommendations

### Code Quality
- Maintainability and complexity scores
- Best practices violations
- Code smells and refactoring opportunities
- Change statistics

### Requirements Coverage
- Percentage of requirements implemented
- Fully covered, partially covered, and missing requirements
- Evidence of implementation

### Detailed Findings
Line-by-line issues organized by file with:
- File path and line number
- Issue description
- Severity level
- Recommended fix

### Verdict
- ✅ **APPROVE**: Code looks good
- 💬 **COMMENT**: Improvements recommended
- ❌ **REQUEST CHANGES**: Issues must be fixed

## 🛠️ Configuration

### AWS Bedrock Model

The agent uses **Claude Sonnet 4.5** via AWS Bedrock inference profile:

```python
# In agentcore/config.py
bedrock_model_id: str = "us.anthropic.claude-sonnet-4-5-v2:0"
```

### Agent Parameters

```python
# In agentcore/config.py
temperature: float = 0.1  # Low temperature for consistent reviews
max_tokens: int = 4096
max_tool_iterations: int = 10
```

### Security Patterns

Customize security detection patterns in `agentcore/tools/security_tool.py`:

```python
SECURITY_PATTERNS = {
    "sql_injection": {...},
    "xss": {...},
    "hardcoded_secrets": {...},
    # Add your custom patterns
}
```

## 🧪 Testing

### Local Testing

```bash
# Test agent on a PR
python test_local.py owner/repo 123

# Test specific components
python -m pytest tests/
```

### Unit Tests

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v --cov=agentcore
```

### Lambda Testing

```bash
# Test Lambda handler locally
sam local invoke CodeReviewFunction \
  --event tests/fixtures/webhook_event.json
```

## 📁 Project Structure

```
code-review-agent/
├── agentcore/                  # Core agent logic
│   ├── agent.py               # Main agent orchestrator
│   ├── config.py              # Configuration
│   ├── tools/                 # Analysis tools
│   │   ├── github_tool.py     # GitHub API client
│   │   ├── jira_tool.py       # Jira API client
│   │   ├── security_tool.py   # Security scanner
│   │   ├── quality_tool.py    # Code quality analyzer
│   │   └── requirements_tool.py # Requirements validator
│   └── prompts/               # AI prompts
│       ├── system_prompt.py   # Agent instructions
│       └── review_template.py # Review formatting
├── lambda/                    # AWS Lambda function
│   ├── handler.py            # Webhook handler
│   └── requirements.txt      # Lambda dependencies
├── deployment/               # Infrastructure as Code
│   ├── template.yaml        # SAM template
│   ├── samconfig.toml       # SAM configuration
│   └── deploy.sh            # Deployment script
├── tests/                   # Test suite
├── .env.example            # Environment template
├── requirements.txt        # Python dependencies
├── test_local.py          # Local testing script
└── README.md              # This file
```

## 🔒 Security Best Practices

1. **Never commit credentials** - Use `.env` file (already in `.gitignore`)
2. **Use webhook secrets** - Verify GitHub webhook signatures
3. **Least privilege IAM** - Lambda only has Bedrock and CloudWatch access
4. **Secrets management** - Consider AWS Secrets Manager for production
5. **Rate limiting** - API Gateway has built-in rate limiting
6. **Input validation** - All inputs are validated before processing

## 💰 Cost Estimation

### Per Review Costs

- **AWS Bedrock (Claude Sonnet 4.5)**:
  - Input: ~$0.009 per review
  - Output: ~$0.021 per review
  - **Total**: ~$0.03 per review

- **AWS Lambda**:
  - ~$0.001 per review

- **API Gateway**:
  - ~$0.000035 per request

### Monthly Estimates

- **100 reviews/month**: ~$3.10
- **500 reviews/month**: ~$15.50
- **1000 reviews/month**: ~$31.00

## 🐛 Troubleshooting

### Agent not responding to PRs

1. Check webhook configuration in GitHub
2. Verify Lambda function logs:
   ```bash
   aws logs tail /aws/lambda/code-review-agent --follow
   ```
3. Ensure GitHub token has correct permissions

### Bedrock access denied

1. Verify Claude Sonnet 4.5 is enabled in your AWS account
2. Check IAM permissions for Lambda execution role
3. Confirm correct region (us-east-1)

### Review quality issues

1. Adjust temperature in `agentcore/config.py`
2. Modify system prompt in `agentcore/prompts/system_prompt.py`
3. Customize security patterns in `security_tool.py`

## 📝 Customization

### Add Custom Security Patterns

Edit `agentcore/tools/security_tool.py`:

```python
SECURITY_PATTERNS = {
    "your_pattern": {
        "patterns": [r'your_regex'],
        "severity": "HIGH",
        "description": "Your description",
        "recommendation": "Your fix",
    }
}
```

### Modify Review Template

Edit `agentcore/prompts/review_template.py` to change review format.

### Add New Tools

1. Create tool in `agentcore/tools/`
2. Implement tool definition
3. Add to agent orchestration in `agent.py`

## 🤝 Contributing

This is a standalone project ready for deployment. Feel free to:

1. Fork the repository
2. Make improvements
3. Test thoroughly
4. Submit pull requests

## 📄 License

This project is provided as-is for use with AWS Bedrock AgentCore.

## 🙋 Support

For issues and questions:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Review CloudWatch logs
3. Verify all prerequisites are met
4. Test locally before deploying

## 🎯 Next Steps

After successful deployment:

1. ✅ Create a test PR in your repository
2. ✅ Monitor Lambda logs for execution
3. ✅ Review the agent's feedback
4. ✅ Adjust configuration as needed
5. ✅ Share with your team!

---

**Built with AWS Bedrock AgentCore + Claude Sonnet 4.5 + Strands SDK**

*Automated Code Review at Scale* 🚀
