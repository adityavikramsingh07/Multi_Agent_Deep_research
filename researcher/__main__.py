"""Command line: python -m researcher "your question" """

import sys

from dotenv import load_dotenv

load_dotenv()

from researcher.crew import ResearchError, choose_model, run_research  # noqa: E402
from researcher.search import choose_search  # noqa: E402


def main() -> int:
    question = " ".join(sys.argv[1:])
    if not question:
        print('Usage: python -m researcher "your question"', file=sys.stderr)
        return 2
    model = choose_model()
    if model is None:
        print("No model found. Start Ollama, or set LLM_MODEL. The README explains both.", file=sys.stderr)
        return 1
    try:
        report = run_research(question, model, choose_search()[1], lambda text: print(f"- {text}", file=sys.stderr))
    except ResearchError as error:
        print(error, file=sys.stderr)
        return 1
    print(report.markdown())
    return 0


if __name__ == "__main__":
    sys.exit(main())
