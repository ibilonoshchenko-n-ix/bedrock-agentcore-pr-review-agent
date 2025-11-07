# Detailed Setup Guide

This guide provides step-by-step instructions for setting up the Code Review Agent.

## Prerequisites Checklist

- [ ] AWS Account with Bedrock access
- [ ] Claude Sonnet 4.5 model access in AWS Bedrock
- [ ] GitHub account with repository admin access
- [ ] Python 3.12 or higher
- [ ] Git installed
- [ ] AWS CLI installed and configured
- [ ] AWS SAM CLI installed

## Step 1: AWS Bedrock Setup

### Enable Claude Sonnet 4.5

1. Log in to AWS Console
2. Navigate to **Amazon Bedrock** service
3. Go to **Model access** in the left sidebar
4. Click **Modify model access**
5. Find **Anthropic** section
6. Enable **Claude Sonnet 4.5** (model ID: `us.anthropic.claude-sonnet-4-5-v2:0`)
7. Click **Save changes**
8. Wait for access to be granted (usually instant)

### Create IAM User (if needed)

1. Go to **IAM** → **Users** → **Create user**
2. User name: `code-review-agent`
3. Enable **Programmatic access**
4. Attach policy: **AmazonBedrockFullAccess** (or create custom policy)
5. Create user and save credentials

## Step 2: GitHub Setup

### Create Personal Access Token

1. Go to GitHub → **Settings** → **Developer settings** → **Personal access tokens** → **Tokens (classic)**
2. Click **Generate new token (classic)**
3. Name: `code-review-agent`
4. Expiration: Choose appropriate duration
5. Select scopes:
   - ✅ `repo` (all repository permissions)
   - ✅ `write:discussion` (for PR comments)
6. Click **Generate token**
7. **Copy and save the token** (you won't see it again!)

### Generate Webhook Secret (Optional but Recommended)

```bash
# Generate a random secret
openssl rand -hex 20
```

Save this for later use.

## Step 3: Jira Setup (Optional)

If you want requirements validation:

### Create API Token

1. Log in to Jira
2. Go to **Account settings** → **Security** → **API tokens**
3. Click **Create API token**
4. Label: `code-review-agent`
5. Click **Create**
6. **Copy and save the token**

## Step 4: Project Setup

### Clone and Install

```bash
# Navigate to project directory
cd /path/to/code-review-agent

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Install dev dependencies (for testing)
pip install -e ".[dev]"
```

### Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit with your favorite editor
nano .env
```

Fill in your credentials:

```bash
# AWS Credentials
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
AWS_REGION=us-east-1

# GitHub Credentials
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GITHUB_REPO=yourusername/your-repo

# JIRA Credentials (optional)
JIRA_URL=https://your-domain.atlassian.net/
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# GitHub Webhook Secret (optional)
GITHUB_WEBHOOK_SECRET=your_generated_secret_here
```

## Step 5: AWS CLI Configuration

### Configure AWS Credentials

```bash
aws configure
```

Enter:
- AWS Access Key ID
- AWS Secret Access Key
- Default region: `us-east-1`
- Default output format: `json`

### Verify Configuration

```bash
# Test AWS credentials
aws sts get-caller-identity

# Test Bedrock access
aws bedrock list-foundation-models --region us-east-1
```

## Step 6: Install SAM CLI

### macOS

```bash
brew tap aws/tap
brew install aws-sam-cli
```

### Linux

```bash
# Download and install
wget https://github.com/aws/aws-sam-cli/releases/latest/download/aws-sam-cli-linux-x86_64.zip
unzip aws-sam-cli-linux-x86_64.zip -d sam-installation
sudo ./sam-installation/install
```

### Windows

Download installer from: https://aws.amazon.com/serverless/sam/

### Verify Installation

```bash
sam --version
```

## Step 7: Local Testing

### Test Individual Components

```bash
# Test GitHub tool
python -c "
from agentcore.tools import GitHubTool
tool = GitHubTool()
result = tool.fetch_pr_details('owner/repo', 1)
print('GitHub tool OK' if 'number' in result else 'GitHub tool ERROR')
"

# Test Jira tool (if configured)
python -c "
from agentcore.tools import JiraTool
tool = JiraTool()
result = tool.fetch_ticket('PROJ-123')
print('Jira tool OK' if 'key' in result else 'Jira tool ERROR')
"
```

### Test Full Agent

```bash
# Test on a real PR (won't post to GitHub by default)
python test_local.py owner/repo 123
```

Expected output:
- ✅ Fetching PR details
- ✅ Running security analysis
- ✅ Running quality analysis
- ✅ Review completed
- 📋 Review preview

## Step 8: Deploy to AWS

### Build and Deploy

```bash
cd deployment
./deploy.sh
```

This will:
1. Validate template
2. Build Lambda package
3. Create S3 bucket (if needed)
4. Upload artifacts
5. Create CloudFormation stack
6. Deploy all resources

### Expected Output

```
✅ Deployment complete!

📋 Stack Outputs:
┌─────────────┬───────────────────────────────────────┐
│ OutputKey   │ OutputValue                           │
├─────────────┼───────────────────────────────────────┤
│ WebhookUrl  │ https://xxxxx.execute-api.us-east-1...│
│ FunctionArn │ arn:aws:lambda:us-east-1:123456...   │
│ ApiId       │ xxxxxxxxxx                            │
└─────────────┴───────────────────────────────────────┘
```

**Save the WebhookUrl** - you'll need it for GitHub.

## Step 9: Configure GitHub Webhook

### Add Webhook to Repository

1. Go to your GitHub repository
2. Navigate to **Settings** → **Webhooks** → **Add webhook**

3. Fill in details:
   - **Payload URL**: `https://xxxxx.execute-api.us-east-1.amazonaws.com/prod/webhook`
   - **Content type**: `application/json`
   - **Secret**: Your `GITHUB_WEBHOOK_SECRET` (from .env)

4. Select events:
   - ☐ Just the push event (uncheck)
   - ☑ Let me select individual events:
     - ✅ Pull requests
     - ✅ Issue comments

5. Ensure **Active** is checked

6. Click **Add webhook**

### Verify Webhook

1. GitHub will send a ping event
2. Check webhook page shows ✅ green checkmark
3. If ❌ red X, click on delivery to see error

## Step 10: Test End-to-End

### Create Test PR

```bash
# In your repository
git checkout -b test-code-review
echo "# Test PR for code review agent" > test.md
git add test.md
git commit -m "Test: Trigger code review agent"
git push origin test-code-review
```

### Create PR on GitHub

1. Go to your repository
2. Click **Pull requests** → **New pull request**
3. Base: `main`, Compare: `test-code-review`
4. Click **Create pull request**

### Monitor Execution

```bash
# Watch Lambda logs
aws logs tail /aws/lambda/code-review-agent --follow
```

Expected:
1. PR creation triggers webhook
2. Lambda function invoked
3. Agent performs review
4. Comment posted to PR

### Verify Review Comment

1. Go to PR on GitHub
2. Check for bot comment with review
3. Verify all sections present:
   - Summary
   - Security Analysis
   - Code Quality
   - Verdict

## Troubleshooting

### Common Issues

#### 1. "Invalid GitHub token"

- Verify token has correct permissions
- Check token hasn't expired
- Ensure token is in `.env` file

#### 2. "Bedrock access denied"

- Verify Claude Sonnet 4.5 is enabled
- Check IAM permissions
- Confirm region is `us-east-1`

#### 3. "Webhook not triggering"

- Check webhook configuration
- Verify webhook secret matches
- Review webhook delivery logs on GitHub

#### 4. "Lambda timeout"

- Increase timeout in `template.yaml`
- Check for stuck API calls
- Review CloudWatch logs

### Getting Help

1. Check CloudWatch logs:
   ```bash
   aws logs tail /aws/lambda/code-review-agent --follow
   ```

2. Test locally:
   ```bash
   python test_local.py owner/repo PR_NUMBER
   ```

3. Verify all environment variables are set

4. Check AWS service quotas and limits

## Next Steps

Once setup is complete:

1. ✅ Test with multiple PRs
2. ✅ Customize security patterns
3. ✅ Adjust review templates
4. ✅ Set up monitoring alerts
5. ✅ Share with team!

## Monitoring and Maintenance

### CloudWatch Dashboards

Create dashboard to monitor:
- Lambda invocations
- Error rates
- Duration
- Bedrock token usage

### Alerts

Set up CloudWatch alarms for:
- Lambda errors > 5%
- Lambda duration > 4 minutes
- API Gateway 5xx errors

### Regular Maintenance

- Rotate credentials quarterly
- Update dependencies monthly
- Review costs weekly
- Monitor for AWS service updates

---

Setup complete! Your code review agent is now ready to improve code quality across your team. 🚀
