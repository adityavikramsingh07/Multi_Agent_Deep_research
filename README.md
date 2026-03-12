# 🔍 Agentic Deep Researcher

A **multi-agent deep research system** powered by [CrewAI](https://www.crewai.com/), [LinkUp](https://www.linkup.so/) deep web search, and a local [Ollama](https://ollama.com/) LLM. It runs three specialized AI agents in sequence to search the web, analyze findings, and produce a well-structured research report — all from a single query.

The project offers **two interfaces**:

| Interface | File | Description |
|-----------|------|-------------|
| **Streamlit Web App** | `app.py` | Interactive chat UI in the browser |
| **MCP Server** | `server.py` | Exposes the research pipeline as a tool for AI-powered editors (Cursor, VS Code Copilot, etc.) via the Model Context Protocol |

---

## Architecture & Workflow

```
┌─────────────┐
│  User Query  │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│                    CrewAI Pipeline (Sequential)           │
│                                                          │
│  ┌──────────────┐   ┌──────────────────┐   ┌──────────┐ │
│  │ Web Searcher │──▶│ Research Analyst  │──▶│ Technical│ │
│  │   (Agent 1)  │   │    (Agent 2)     │   │  Writer  │ │
│  │              │   │                  │   │ (Agent 3)│ │
│  └──────┬───────┘   └────────┬─────────┘   └────┬─────┘ │
│         │                    │                   │       │
│    LinkUp API          Fact-checking &      Markdown     │
│    Deep Search         Pattern Analysis     Report       │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────┐
│ Final Report │  (with citations & source URLs)
└──────────────┘
```

### Step-by-step Workflow

1. **User submits a research query** — through the Streamlit chat UI (`app.py`) or via the MCP tool (`server.py`).

2. **Agent 1 — Web Searcher**
   - Receives the user query.
   - Formulates optimized search queries and calls the **LinkUp Search Tool** to retrieve results from the web.
   - Supports `standard` and `deep` search depths.
   - Passes raw search results (including source URLs) to the Research Analyst.

3. **Agent 2 — Research Analyst**
   - Receives the raw search results from Agent 1.
   - Analyzes the information, identifies patterns, and extracts key insights.
   - Can **delegate back** to the Web Searcher for additional fact-checking or verification searches.
   - Produces a structured analysis with verified facts and source links.
   - Passes the structured analysis to the Technical Writer.

4. **Agent 3 — Technical Writer**
   - Receives the structured analysis from Agent 2.
   - Produces a clear, comprehensive, well-organized markdown response.
   - Includes proper citations with source URLs.
   - Returns the final report to the user.

5. **Result delivered** — The finished research report is displayed in the Streamlit chat or returned via MCP.

---

## Key Components

### `agents.py` — Core Research Pipeline

| Component | Purpose |
|-----------|---------|
| `get_llm_client()` | Initializes the local LLM (`deepseek-r1:7b` via Ollama at `http://localhost:11434`) |
| `LinkUpSearchTool` | Custom CrewAI tool that wraps the LinkUp SDK to perform web searches |
| `create_research_crew()` | Configures the three agents, their tasks, and assembles them into a sequential CrewAI `Crew` |
| `run_research()` | Entry point — creates the crew, kicks off execution, and returns the raw result |

### `app.py` — Streamlit Web Interface

- Provides a chat-based UI for submitting research queries.
- Sidebar for entering the **LinkUp API Key** (stored in session state and set as an environment variable).
- Displays conversation history with user/assistant messages.
- Calls `run_research()` on each user query.

### `server.py` — MCP Server

- Exposes the research pipeline as an MCP tool named `crew_research`.
- Runs over **stdio** transport, making it compatible with AI editors like Cursor or VS Code.
- Allows any MCP-compatible client to invoke the full multi-agent research pipeline with a single function call.

---

## Prerequisites

- **Python** ≥ 3.11
- **Ollama** installed and running locally with the `deepseek-r1:7b` model pulled:
  ```bash
  ollama pull deepseek-r1:7b
  ```
- **LinkUp API Key** — [sign up here](https://app.linkup.so/sign-up) to get a free key.

---

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Multi-Agent-deep-researcher-mcp-windows-linux
   ```

2. **Install dependencies** (using [uv](https://docs.astral.sh/uv/) or pip)

   With `uv`:
   ```bash
   uv sync
   ```

   With `pip`:
   ```bash
   pip install -e .
   ```

3. **Create a `.env` file** (optional — the Streamlit UI also lets you enter the key at runtime):
   ```
   LINKUP_API_KEY=your_linkup_api_key_here
   ```

---

## Usage

### Option 1: Streamlit Web App

```bash
streamlit run app.py
```

1. Open the URL shown in the terminal (usually `http://localhost:8501`).
2. Enter your **LinkUp API Key** in the sidebar.
3. Type a research query in the chat box and press Enter.
4. Wait for the three-agent pipeline to complete — the final report appears in the chat.

### Option 2: MCP Server (for AI Editors)

Run the server directly:
```bash
python server.py
```

Or configure it in your editor's MCP settings. For example, in **Cursor** (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "crew_research": {
      "command": "uv",
      "args": [
        "--directory",
        "/path/to/Multi-Agent-deep-researcher-mcp-windows-linux",
        "run",
        "server.py"
      ],
      "env": {
        "LINKUP_API_KEY": "your_linkup_api_key_here"
      }
    }
  }
}
```

Once configured, the `crew_research` tool is available to the AI assistant inside the editor.

---

## Tech Stack

| Technology | Role |
|------------|------|
| [CrewAI](https://www.crewai.com/) | Multi-agent orchestration framework |
| [LinkUp SDK](https://www.linkup.so/) | Deep web search API |
| [Ollama](https://ollama.com/) + DeepSeek R1 7B | Local LLM inference |
| [Streamlit](https://streamlit.io/) | Web-based chat interface |
| [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) | Tool server for AI editors |
| [Pydantic](https://docs.pydantic.dev/) | Input validation for tools |

---

## Project Structure

```
├── agents.py        # CrewAI agents, tasks, tools, and research pipeline
├── app.py           # Streamlit chat interface
├── server.py        # MCP server exposing the research tool
├── pyproject.toml   # Project metadata and dependencies
└── README.md        # This file
```

---