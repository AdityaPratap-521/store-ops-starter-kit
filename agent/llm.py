
from langchain_groq import ChatGroq

from agent.config import GROQ_API_KEY, GROQ_MODEL


def get_llm() -> ChatGroq:
    """Initialize and return the Groq language model."""

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. "
            "Please configure it in the .env file."
        )

    return ChatGroq(
        model=GROQ_MODEL,
        api_key=GROQ_API_KEY,
        temperature=0,
        max_retries=3,
        timeout=60,
    )
