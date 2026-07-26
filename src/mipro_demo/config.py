"""Central LM configuration for the demo.

Task model:   deepseek-v4-flash with thinking disabled (fast/cheap; used by
              every predictor in the programs).
Prompt model: deepseek-v4-pro with thinking left on (its default; used only
              by MIPROv2 to propose instruction candidates).
"""

import os

import dspy
from dotenv import load_dotenv

from .paths import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")
API_BASE = os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com")
TASK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
PROMPT_MODEL = os.getenv("DEEPSEEK_PROMPT_MODEL", "deepseek-v4-pro")


def get_task_lm():
    api_key = os.environ["DEEPSEEK_API_KEY"]
    return dspy.LM(
        f"openai/{TASK_MODEL}",
        api_base=API_BASE,
        api_key=api_key,
        temperature=0.0,
        max_tokens=3000,
        num_retries=10,  # ride out transient DNS/connection blips
        # DeepSeek v4-flash defaults to thinking mode; turn it off.
        extra_body={"thinking": {"type": "disabled"}},
    )


def get_prompt_lm():
    api_key = os.environ["DEEPSEEK_API_KEY"]
    return dspy.LM(
        f"openai/{PROMPT_MODEL}",
        api_base=API_BASE,
        api_key=api_key,
        temperature=0.7,
        num_retries=10,
        # thinking stays enabled (v4-pro default); reasoning tokens count
        # toward completion, so leave generous headroom.
        max_tokens=16000,
    )


def configure():
    """Set the default LM for the whole process."""
    lm = get_task_lm()
    dspy.configure(lm=lm)
    return lm
