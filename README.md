# Multi-Agent Deep Research

[![Tests](https://github.com/adityavikramsingh07/Multi_Agent_Deep_research/actions/workflows/tests.yml/badge.svg)](https://github.com/adityavikramsingh07/Multi_Agent_Deep_research/actions/workflows/tests.yml)

Ask a question. Three AI agents search the web, check the facts against each other and write a report. Every source in the report is a page that was really found. Runs with a free model on your own computer.

```mermaid
flowchart LR
    Q([Question]) --> F[First search]
    F --> A1[Web Searcher<br>finds facts]
    A1 --> A2[Research Analyst<br>checks them]
    A2 --> A3[Technical Writer<br>writes the report]
    A3 --> C[Source check]
    C --> R([Report])
    B[(Source book<br>numbered pages)]
    F -.-> B
    A1 -. up to 6 searches .-> B
    A2 -.-> B
    B -.-> C
```

## Start it

You need Python 3.10 to 3.13.

```bash
git clone https://github.com/adityavikramsingh07/Multi_Agent_Deep_research.git
cd Multi_Agent_Deep_research
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Then get a model. The free way is [Ollama](https://ollama.com):

```bash
ollama pull qwen2.5:3b
```

Now use it in one of three ways:

| Way | Command |
|---|---|
| Web page | `streamlit run app.py` |
| Terminal | `python -m researcher "What is the Model Context Protocol?"` |
| In an AI editor | See below |

Without a model, the web page still opens and shows the search results.

## Settings

All settings are optional. Copy `.env.example` to `.env`.

| Name | Use |
|---|---|
| `LLM_MODEL` | For example `ollama/llama3.2`, or `openai/<name>` for a service with an OpenAI-style API |
| `LLM_BASE_URL`, `LLM_API_KEY` | Address and key of that service |
| `LINKUP_API_KEY` | Searches the whole web with [LinkUp](https://www.linkup.so). Without it, Wikipedia is used |

Tips for a better report:

- Larger models write clearly better reports, and they cite after each fact. A 3B model takes about three minutes on a normal CPU and often puts its sources at the end.
- Give Ollama more room to read. Set `OLLAMA_CONTEXT_LENGTH=8192` before you start it, or it cuts off long search results.
- The model must support tool calls, or it can only work with the first search.

## Use it in an AI editor (MCP)

`server.py` offers one tool, `deep_research`, over the [Model Context Protocol](https://modelcontextprotocol.io). In Cursor, add this to `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "deep-research": {
      "command": "/path/to/Multi_Agent_Deep_research/.venv/bin/python",
      "args": ["/path/to/Multi_Agent_Deep_research/server.py"]
    }
  }
}
```

## How the sources stay honest

Language models like to invent links. So the agents never write one:

1. Every page that a search finds goes into a "source book" and gets a number.
2. The agents see the numbers and cite them, for example `[2]`.
3. At the end, plain code removes numbers that do not exist and adds the list of sources.
4. The first search always happens in code. A weak model cannot skip it and answer from memory.

This proves that a page exists and was read. It does not prove that the agent understood it, so open the sources for anything important.

## Files

```
app.py                  web page
server.py               MCP server
researcher/search.py    LinkUp, Wikipedia and the source book
researcher/crew.py      the three agents, their tasks and the source check
tests/                  run them with: python -m pytest
```

The tests start a small stand-in for a model server, so the whole crew runs without a real model. A second job on GitHub writes a full report with Ollama. Start it by hand on the Actions page.

## Credits

This started from the [Multi-Agent deep researcher](https://github.com/patchy631/ai-engineering-hub/tree/main/Multi-Agent-deep-researcher-mcp-windows-linux) in **AI Engineering Hub by patchy631** (MIT License). The idea of the three agents, CrewAI and LinkUp come from there.

I added the source book and source check, Wikipedia search without a key, any model instead of one fixed model, the search limit, clear errors, the terminal command, a new web page and the tests.

Aditya Singh · [GitHub](https://github.com/adityavikramsingh07) · adityavsingh95@gmail.com · [MIT License](LICENSE)
