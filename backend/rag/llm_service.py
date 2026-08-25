"""
LLM provider abstraction. Set LLM_PROVIDER=openai|claude in .env to switch.
All higher-level features (chat, summarize, compare, gap-finding, citations)
call complete() so the provider is swappable in one place.
"""
from config import get_settings

settings = get_settings()


def complete(system: str, user: str, max_tokens: int = 1000) -> str:
    if settings.LLM_PROVIDER == "claude":
        return _complete_claude(system, user, max_tokens)
    return _complete_openai(system, user, max_tokens)


def _complete_openai(system: str, user: str, max_tokens: int) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    resp = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return resp.choices[0].message.content


def _complete_claude(system: str, user: str, max_tokens: int) -> str:
    import anthropic
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    resp = client.messages.create(
        model=settings.CLAUDE_MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(block.text for block in resp.content if block.type == "text")


# ---------------------------------------------------------------------
# Prompt templates for each feature
# ---------------------------------------------------------------------

RAG_CHAT_SYSTEM = """You are a research assistant answering questions strictly from the
provided paper excerpts. Cite the page number for every claim using the format (p. N).
If the excerpts don't contain the answer, say so plainly instead of guessing."""

SUMMARY_SYSTEM_BY_MODE = {
    "one_sentence": "Summarize the paper in exactly one clear sentence.",
    "abstract": "Write a concise abstract-style summary (150-250 words).",
    "technical": "Write a technical summary for an expert audience, including methodology and key results.",
    "beginner": "Explain the paper in plain language for someone new to the field, avoiding jargon.",
    "section_wise": "Summarize the paper section by section: Abstract, Methodology, Results, Conclusion.",
}

COMPARE_SYSTEM = """Compare the two research papers below. Return a JSON object with:
{"table": {"Dataset": {"paper_a": "...", "paper_b": "..."}, "Accuracy": {...}, "Algorithm": {...},
"Limitations": {...}, "Future Work": {...}}, "narrative": "2-3 paragraph comparison"}
Respond with ONLY the JSON object, no markdown fences, no preamble."""

GAP_ANALYSIS_SYSTEM = """Analyze the paper excerpts and identify research gaps. Return ONLY a JSON object:
{"missing_experiments": [...], "dataset_problems": [...], "future_opportunities": [...],
"weaknesses": [...], "open_problems": [...]}
Each list should have 2-5 short bullet-point strings."""

CITATION_SYSTEM = """Given the paper's metadata (title, authors, year, venue) and raw reference text,
produce a correctly formatted citation in the requested style. Return only the formatted citation text,
no explanation."""
