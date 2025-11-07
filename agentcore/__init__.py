"""AWS Bedrock AgentCore Code Review Agent."""

from .agent import CodeReviewAgent
from .config import config

__all__ = ["CodeReviewAgent", "config"]
__version__ = "1.0.0"
