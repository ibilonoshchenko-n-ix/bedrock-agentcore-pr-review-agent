"""Configuration management for the Code Review Agent."""

import os
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class AWSConfig(BaseModel):
    """AWS configuration."""
    access_key_id: str = Field(default_factory=lambda: os.getenv("AWS_ACCESS_KEY_ID", ""))
    secret_access_key: str = Field(default_factory=lambda: os.getenv("AWS_SECRET_ACCESS_KEY", ""))
    region: str = Field(default_factory=lambda: os.getenv("AWS_REGION", "us-east-1"))
    bedrock_model_id: str = Field(default="anthropic.claude-sonnet-4-5-20250929-v1:0")


class GitHubConfig(BaseModel):
    """GitHub configuration."""
    token: str = Field(default_factory=lambda: os.getenv("GITHUB_TOKEN", ""))
    repo: str = Field(default_factory=lambda: os.getenv("GITHUB_REPO", ""))
    webhook_secret: Optional[str] = Field(default_factory=lambda: os.getenv("GITHUB_WEBHOOK_SECRET"))


class JiraConfig(BaseModel):
    """Jira configuration."""
    url: str = Field(default_factory=lambda: os.getenv("JIRA_URL", ""))
    email: str = Field(default_factory=lambda: os.getenv("JIRA_EMAIL", ""))
    api_token: str = Field(default_factory=lambda: os.getenv("JIRA_API_TOKEN", ""))


class AgentConfig(BaseModel):
    """Agent configuration."""
    temperature: float = 0.1
    max_tokens: int = 4096
    max_tool_iterations: int = 10


class Config(BaseModel):
    """Main configuration object."""
    aws: AWSConfig = Field(default_factory=AWSConfig)
    github: GitHubConfig = Field(default_factory=GitHubConfig)
    jira: JiraConfig = Field(default_factory=JiraConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)


# Global config instance
config = Config()
