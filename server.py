"""MCP server, so an AI editor can ask for a report. It talks over standard input and output."""

import asyncio
import contextlib
import sys

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

from researcher.crew import ResearchError, choose_model, run_research  # noqa: E402
from researcher.search import choose_search  # noqa: E402

mcp = FastMCP("deep-research")


def write_report(question: str) -> str:
    model = choose_model()
    if model is None:
        return "No model found. Start Ollama, or set LLM_MODEL. The README explains both."
    # Standard output belongs to the protocol. Anything a library prints there would break it.
    with contextlib.redirect_stdout(sys.stderr):
        try:
            return run_research(question, model, choose_search()[1]).markdown()
        except ResearchError as error:
            return f"No report: {error}"


@mcp.tool()
async def deep_research(question: str) -> str:
    """Researches a question on the web with three agents. Returns a Markdown report with sources. Takes a few minutes."""
    return await asyncio.to_thread(write_report, question)


if __name__ == "__main__":
    mcp.run()
