# Troubleshooting Guide

Common issues and solutions for the Code Review Agent.

## Table of Contents

1. [Deployment Issues](#deployment-issues)
2. [Webhook Issues](#webhook-issues)
3. [Authentication Issues](#authentication-issues)
4. [Review Quality Issues](#review-quality-issues)
5. [Performance Issues](#performance-issues)
6. [Cost Issues](#cost-issues)

---

## Deployment Issues

### SAM Build Fails

**Symptom**: `sam build` command fails

**Possible Causes**:
- Missing dependencies
- Python version mismatch
- Template syntax errors

**Solutions**:

```bash
# Check Python version
python --version  # Should be 3.12+

# Reinstall dependencies
pip install -r requirements.txt --upgrade

# Validate SAM template
sam validate -t deployment/template.yaml

# Build with verbose output
sam build -t deployment/template.yaml --debug
```

### SAM Deploy Fails

**Symptom**: Deployment fails with CloudFormation errors

**Possible Causes**:
- Insufficient IAM permissions
- Region not supporting Bedrock
- Resource limits exceeded

**Solutions**:

```bash
# Check AWS credentials
aws sts get-caller-identity

# Verify Bedrock is available in region
aws bedrock list-foundation-models --region us-east-1

# Check CloudFormation events
aws cloudformation describe-stack-events \
    --stack-name code-review-agent \
    --max-items 10

# Delete failed stack and retry
aws cloudformation delete-stack --stack-name code-review-agent
# Wait for deletion, then redeploy
```

### Lambda Package Too Large

**Symptom**: Deployment fails with "Unzipped size must be smaller than..."

**Solution**:

```bash
# Use Lambda layers for large dependencies
# Or reduce dependencies in lambda/requirements.txt

# Check package size
du -sh .aws-sam/build/CodeReviewFunction/
```

---

## Webhook Issues

### Webhook Not Triggering

**Symptom**: PR created but no review comment appears

**Diagnosis**:

```bash
# Check webhook deliveries in GitHub
# Go to: Settings → Webhooks → [your webhook] → Recent Deliveries

# Check Lambda logs
aws logs tail /aws/lambda/code-review-agent --follow

# Test webhook manually
curl -X POST https://your-webhook-url/prod/webhook \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -d '{"action":"opened","pull_request":{"number":1},"repository":{"full_name":"owner/repo"}}'
```

**Common Causes**:

1. **Webhook signature mismatch**
   - Verify `GITHUB_WEBHOOK_SECRET` matches in both .env and GitHub
   - Check Lambda environment variables

2. **Wrong events selected**
   - Ensure "Pull requests" and "Issue comments" are checked
   - Re-save webhook configuration

3. **Webhook URL incorrect**
   - Verify URL from CloudFormation outputs
   - Check for typos

### Webhook Returns 401 Unauthorized

**Symptom**: GitHub shows 401 error in webhook deliveries

**Solution**:

```bash
# Check webhook secret is set correctly
aws lambda get-function-configuration \
    --function-name code-review-agent \
    --query 'Environment.Variables.GITHUB_WEBHOOK_SECRET'

# Update if needed
aws lambda update-function-configuration \
    --function-name code-review-agent \
    --environment Variables={GITHUB_WEBHOOK_SECRET=your_secret}
```

### Webhook Returns 500 Error

**Symptom**: GitHub shows 500 error in webhook deliveries

**Diagnosis**:

```bash
# Check Lambda errors
aws logs filter-pattern /aws/lambda/code-review-agent \
    --filter-pattern "ERROR" \
    --start-time -1h

# Check Lambda metrics
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Errors \
    --dimensions Name=FunctionName,Value=code-review-agent \
    --start-time $(date -u -d '1 hour ago' '+%Y-%m-%dT%H:%M:%S') \
    --end-time $(date -u '+%Y-%m-%dT%H:%M:%S') \
    --period 300 \
    --statistics Sum
```

---

## Authentication Issues

### GitHub Token Invalid

**Symptom**: Error "Bad credentials" or "401 Unauthorized"

**Solutions**:

1. **Check token expiration**:
   - Go to GitHub → Settings → Developer settings → Personal access tokens
   - Check if token is expired

2. **Verify token permissions**:
   - Token needs `repo` scope
   - Re-generate token if needed

3. **Update Lambda environment**:
   ```bash
   aws lambda update-function-configuration \
       --function-name code-review-agent \
       --environment Variables={GITHUB_TOKEN=your_new_token}
   ```

### Bedrock Access Denied

**Symptom**: `AccessDeniedException` when invoking Bedrock

**Solutions**:

1. **Enable model access**:
   - Go to AWS Console → Bedrock → Model access
   - Request access for Claude Sonnet 4.5

2. **Check IAM permissions**:
   ```bash
   # Get Lambda execution role
   aws lambda get-function --function-name code-review-agent \
       --query 'Configuration.Role'

   # Check role policies
   aws iam list-attached-role-policies --role-name <role-name>
   ```

3. **Verify region**:
   - Bedrock may not be available in all regions
   - Use `us-east-1` or check Bedrock availability

### Jira Authentication Failed

**Symptom**: Cannot fetch Jira tickets, 401 or 403 errors

**Solutions**:

1. **Verify Jira credentials**:
   ```bash
   # Test manually
   curl -u your-email@example.com:your-api-token \
       https://your-domain.atlassian.net/rest/api/3/myself
   ```

2. **Check API token permissions**:
   - Ensure token has read access to issues

3. **Update Lambda environment**:
   ```bash
   aws lambda update-function-configuration \
       --function-name code-review-agent \
       --environment Variables={JIRA_URL=...,JIRA_EMAIL=...,JIRA_API_TOKEN=...}
   ```

---

## Review Quality Issues

### Agent Not Finding Security Issues

**Symptom**: Known vulnerabilities not detected

**Solutions**:

1. **Customize security patterns**:
   - Edit `agentcore/tools/security_tool.py`
   - Add patterns specific to your codebase

2. **Verify diff parsing**:
   ```python
   # Test locally
   python test_local.py owner/repo PR_NUMBER
   ```

3. **Check code language**:
   - Some patterns are language-specific
   - Add patterns for your language

### Reviews Too Verbose or Too Terse

**Symptom**: Review comments are too long or too short

**Solutions**:

1. **Adjust Claude parameters**:
   ```python
   # In agentcore/config.py
   temperature: float = 0.1  # Decrease for more consistent
   max_tokens: int = 4096    # Increase for longer reviews
   ```

2. **Modify system prompt**:
   - Edit `agentcore/prompts/system_prompt.py`
   - Add instructions for desired style

3. **Update review template**:
   - Edit `agentcore/prompts/review_template.py`
   - Adjust section formatting

### False Positives in Security Scan

**Symptom**: Agent flags safe code as vulnerable

**Solutions**:

1. **Refine regex patterns**:
   ```python
   # In security_tool.py
   # Make patterns more specific
   "sql_injection": {
       "patterns": [
           r'execute\s*\(\s*["\'].*\+.*["\']',  # Original
           r'cursor\.execute\s*\([^,]*%[^s]',    # Refined
       ],
   }
   ```

2. **Add allow-list**:
   - Create exceptions for known safe patterns
   - Implement in security_tool.py

### Requirements Not Validated

**Symptom**: Requirements coverage always 0%

**Solutions**:

1. **Check Jira ticket format**:
   - Ensure requirements are in description
   - Use structured format:
     ```
     Requirements:
     - REQ-1: Feature description
     - REQ-2: Another feature

     Acceptance Criteria:
     - User can do X
     - System validates Y
     ```

2. **Link Jira ticket in PR**:
   - Include ticket ID in PR title: `[PROJ-123] Feature name`
   - Or in PR description: `Fixes PROJ-123`

3. **Test Jira integration**:
   ```bash
   python -c "
   from agentcore.tools import JiraTool
   tool = JiraTool()
   result = tool.fetch_ticket('PROJ-123')
   print(result)
   "
   ```

---

## Performance Issues

### Lambda Timeout

**Symptom**: Lambda execution exceeds timeout, review incomplete

**Solutions**:

1. **Increase timeout**:
   ```yaml
   # In deployment/template.yaml
   Timeout: 600  # Increase to 10 minutes
   ```

2. **Optimize API calls**:
   - Reduce number of files analyzed
   - Cache frequently accessed data

3. **Split large PRs**:
   - Review smaller chunks
   - Add logic to handle large diffs

### Slow Review Generation

**Symptom**: Reviews take several minutes

**Diagnosis**:

```bash
# Check Lambda duration
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Duration \
    --dimensions Name=FunctionName,Value=code-review-agent \
    --start-time $(date -u -d '1 hour ago' '+%Y-%m-%dT%H:%M:%S') \
    --end-time $(date -u '+%Y-%m-%dT%H:%M:%S') \
    --period 300 \
    --statistics Average,Maximum
```

**Solutions**:

1. **Increase Lambda memory**:
   ```yaml
   # In deployment/template.yaml
   MemorySize: 2048  # Increase from 1024
   ```

2. **Parallelize tool execution**:
   - Run security, quality, requirements checks in parallel
   - Requires code modification

3. **Limit analysis scope**:
   ```python
   # In tools
   # Only analyze changed lines, not entire files
   ```

### High Bedrock Latency

**Symptom**: Bedrock API calls are slow

**Solutions**:

1. **Use inference profile**:
   - Already configured: `us.anthropic.claude-sonnet-4-5-v2:0`

2. **Reduce prompt size**:
   - Summarize large diffs
   - Limit context sent to Claude

3. **Cache common patterns**:
   - Cache security pattern matches
   - Store frequent recommendations

---

## Cost Issues

### Unexpectedly High Costs

**Symptom**: AWS bill higher than expected

**Diagnosis**:

```bash
# Check Bedrock usage
aws ce get-cost-and-usage \
    --time-period Start=2024-01-01,End=2024-01-31 \
    --granularity MONTHLY \
    --metrics BlendedCost \
    --filter file://filter.json

# filter.json:
# {
#   "Dimensions": {
#     "Key": "SERVICE",
#     "Values": ["Amazon Bedrock"]
#   }
# }

# Check Lambda invocations
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Invocations \
    --dimensions Name=FunctionName,Value=code-review-agent \
    --start-time $(date -u -d '30 days ago' '+%Y-%m-%dT%H:%M:%S') \
    --end-time $(date -u '+%Y-%m-%dT%H:%M:%S') \
    --period 86400 \
    --statistics Sum
```

**Solutions**:

1. **Limit review frequency**:
   - Don't trigger on every commit
   - Only on PR open and "agent review" comment

2. **Reduce token usage**:
   ```python
   # In config.py
   max_tokens: int = 2048  # Reduce from 4096
   ```

3. **Set up cost alerts**:
   ```bash
   aws budgets create-budget \
       --account-id $(aws sts get-caller-identity --query Account --output text) \
       --budget file://budget.json
   ```

### Bedrock Throttling

**Symptom**: `ThrottlingException` from Bedrock

**Solutions**:

1. **Request quota increase**:
   - Go to AWS Service Quotas
   - Request increase for Bedrock

2. **Implement exponential backoff**:
   ```python
   # In agent.py
   import time
   for attempt in range(3):
       try:
           response = self.bedrock.converse(...)
           break
       except ThrottlingException:
           time.sleep(2 ** attempt)
   ```

3. **Queue reviews**:
   - Use SQS to queue reviews
   - Process at controlled rate

---

## Debugging Tips

### Enable Debug Logging

```python
# In lambda/handler.py
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
```

### Test Components Individually

```bash
# Test GitHub tool
python -c "
from agentcore.tools import GitHubTool
tool = GitHubTool()
print(tool.fetch_pr_details('owner/repo', 1))
"

# Test security tool
python -c "
from agentcore.tools import SecurityTool
tool = SecurityTool()
code = 'password = \"hardcoded\"'
print(tool.analyze_code_security(code, ['test.py']))
"
```

### Use Local Testing

```bash
# Full end-to-end test without deploying
python test_local.py owner/repo PR_NUMBER
```

### Check CloudWatch Insights

```bash
# Query Lambda logs
aws logs start-query \
    --log-group-name /aws/lambda/code-review-agent \
    --start-time $(date -u -d '1 hour ago' '+%s') \
    --end-time $(date -u '+%s') \
    --query-string 'fields @timestamp, @message | filter @message like /ERROR/'
```

---

## Getting Additional Help

If you've tried the solutions above and still have issues:

1. **Check CloudWatch Logs** for detailed error messages
2. **Test locally** with `test_local.py` to isolate the issue
3. **Review AWS service quotas** and limits
4. **Check GitHub webhook delivery logs** for request/response details
5. **Verify all credentials** are current and have correct permissions

---

**Still stuck?** Review the [setup guide](setup.md) to ensure all prerequisites are met.
