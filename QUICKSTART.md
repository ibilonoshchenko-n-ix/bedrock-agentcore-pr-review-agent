# Quick Start Guide

Get your code review agent running in under 30 minutes!

## Prerequisites Checklist

- [ ] AWS account with Bedrock access
- [ ] Claude Sonnet 4.5 enabled in Bedrock (us-east-1)
- [ ] GitHub personal access token
- [ ] Python 3.12+
- [ ] AWS CLI configured
- [ ] AWS SAM CLI installed

## 5-Minute Setup

### 1. Configure Environment (2 minutes)

```bash
# Copy and edit .env file
cp .env.example .env
nano .env
```

Add your credentials:
```bash
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
GITHUB_TOKEN=your_github_token
```

### 2. Install Dependencies (2 minutes)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Test Locally (1 minute)

```bash
# Replace with your repo and PR number
python test_local.py owner/repo 1
```

## 10-Minute Deployment

### 1. Deploy to AWS (5 minutes)

```bash
cd deployment
./deploy.sh
```

### 2. Configure GitHub Webhook (3 minutes)

1. Go to your repo → Settings → Webhooks → Add webhook
2. Paste the Webhook URL from deployment output
3. Content type: `application/json`
4. Select events: Pull requests, Issue comments
5. Save

### 3. Test (2 minutes)

Create a test PR or comment "agent review" on existing PR.

## Expected Results

Within 1-2 minutes, you should see:

✅ Bot comment on PR with:
- Security analysis
- Code quality metrics
- Requirements validation (if Jira configured)
- Actionable recommendations
- Verdict (Approve/Comment/Request Changes)

## Troubleshooting

**No comment appears?**
```bash
# Check Lambda logs
aws logs tail /aws/lambda/code-review-agent --follow
```

**Authentication error?**
- Verify GitHub token has `repo` scope
- Check token hasn't expired

**Bedrock error?**
- Confirm Claude Sonnet 4.5 is enabled
- Verify region is us-east-1

## Next Steps

1. ✅ Review the [full documentation](README.md)
2. ✅ Customize [security patterns](docs/configuration.md#security-patterns)
3. ✅ Adjust [review behavior](docs/configuration.md#agent-configuration)
4. ✅ Set up [monitoring](docs/setup.md#monitoring-and-maintenance)

## Common Customizations

### Make reviews stricter
```python
# In agentcore/config.py
temperature: float = 0.05
```

### Add custom security pattern
```python
# In agentcore/tools/security_tool.py
"your_pattern": {
    "patterns": [r'regex_here'],
    "severity": "HIGH",
    "description": "Your description",
    "recommendation": "How to fix",
}
```

### Change review template
```python
# In agentcore/prompts/review_template.py
REVIEW_TEMPLATE = """Your custom format"""
```

## Cost Estimate

- **~$0.03 per review** (Bedrock + Lambda)
- **100 reviews/month ≈ $3**
- **500 reviews/month ≈ $15**

## Support

- 📖 [Full README](README.md)
- 🔧 [Troubleshooting](docs/troubleshooting.md)
- ⚙️ [Configuration](docs/configuration.md)
- 📋 [Setup Guide](docs/setup.md)

---

**Ready to improve your code quality?** 🚀 Start with `python test_local.py owner/repo PR_NUMBER`
