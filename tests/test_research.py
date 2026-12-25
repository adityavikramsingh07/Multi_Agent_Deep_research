import asyncio
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx
import pytest

import researcher  # noqa: F401  (switches off the CrewAI usage data)
from researcher import crew, search
from researcher.crew import ResearchError, finish, run_research
from researcher.search import Page, SearchError, SourceBook

ROOT = Path(__file__).parent.parent
PAGES = [
    Page("Solid-state battery", "https://example.org/solid", "It uses a solid electrolyte."),
    Page("Lithium-ion battery", "https://example.org/lithium", "It uses a liquid electrolyte."),
]


def fake_search(query: str) -> list[Page]:
    return PAGES


# ---------- the source book ----------


def test_same_page_keeps_its_number():
    results = {"a": [PAGES[0]], "b": [PAGES[1], PAGES[0]]}
    book = SourceBook(lambda query: results[query])
    assert book.look_up("a").startswith("[1] Solid-state battery")
    second = book.look_up("b")
    assert "[2] Lithium-ion battery" in second
    assert "[1] Solid-state battery" in second
    assert len(book.pages) == 2


def test_no_endless_searching():
    book = SourceBook(fake_search, limit=2)
    book.look_up("one")
    assert "already searched" in book.look_up(" ONE ")
    book.look_up("two")
    assert "limit is reached" in book.look_up("three")
    assert book.queries == ["one", "two"]


def test_pages_without_text_or_web_address_are_ignored():
    book = SourceBook(lambda query: [Page("empty", "https://example.org", " "), Page("bad", "javascript:x", "text")])
    assert book.look_up("q") == "Nothing found. Try other words."


# ---------- the end of the report ----------


def test_invented_source_numbers_are_removed():
    book = SourceBook(fake_search)
    book.look_up("q")
    report = finish("<think>hm</think>Solid [1]. Liquid [2, 7]. Made up [9]. A [link](https://x).", book)
    assert report.text == "Solid [1]. Liquid [2]. Made up. A [link](https://x)."
    assert [number for number, _ in report.sources] == [1, 2]
    assert report.markdown().endswith("- [2] [Lithium-ion battery](https://example.org/lithium)")


def test_report_in_a_code_block_is_unpacked():
    book = SourceBook(fake_search)
    book.look_up("q")
    assert finish("```markdown\n# Title\n\nSolid [1].\n```\n[2]", book).text == "# Title\n\nSolid [1].\n[2]"
    code = "Run this:\n```python\nprint()\n```"
    assert finish(code, book).text == code


def test_only_cited_pages_are_listed():
    book = SourceBook(fake_search)
    book.look_up("q")
    assert "lithium" not in finish("Solid [1].", book).markdown()


# ---------- the whole crew, with a small stand-in for a model server ----------


class FakeModelServer(BaseHTTPRequestHandler):
    """Answers like Ollama. The first call asks for one search, the next ones answer."""

    calls: list[dict] = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.calls.append(body)
        number = len(self.calls)
        if number == 1:
            function = {"name": "web_search", "arguments": '{"query": "battery safety"}'}
            call = {"id": "c1", "type": "function", "function": function}
            message = {"role": "assistant", "content": None, "tool_calls": [call]}
        else:
            message = {"role": "assistant", "content": f"Answer {number}: a solid electrolyte [1], not a liquid one [2][8]."}
        reply = {
            "id": "x", "object": "chat.completion", "created": 0, "model": "fake",
            "choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if number == 1 else "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }
        data = json.dumps(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def model_url():
    FakeModelServer.calls = []
    server = HTTPServer(("127.0.0.1", 0), FakeModelServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def use_model(monkeypatch, url):
    monkeypatch.setenv("LLM_MODEL", "ollama/fake")
    monkeypatch.setenv("LLM_BASE_URL", url)


def test_three_agents_write_one_report(monkeypatch, model_url):
    use_model(monkeypatch, model_url)
    progress = []
    report = run_research("How do they differ?", crew.choose_model(), fake_search, progress.append)

    assert report.text.endswith("a solid electrolyte [1], not a liquid one [2].")
    assert [page for _, page in report.sources] == PAGES
    assert report.queries == ["How do they differ?", "battery safety"]
    agents = ["Web Searcher", "Research Analyst", "Technical Writer"]
    assert progress == ["First search found 2 pages", *(f"{agent} is done" for agent in agents)]
    # Each agent sees the work of the one before it.
    assert "Answer 2" in json.dumps(FakeModelServer.calls[2])
    assert "Answer 3" in json.dumps(FakeModelServer.calls[3])


def test_no_model_call_when_nothing_is_found():
    with pytest.raises(ResearchError, match="found nothing"):
        run_research("q", None, lambda query: [])

    def broken(query):
        raise SearchError("Wikipedia could not be reached.")

    with pytest.raises(ResearchError, match="could not be reached"):
        run_research("q", None, broken)


def test_unreachable_model_gives_a_clear_message(monkeypatch):
    use_model(monkeypatch, "http://127.0.0.1:9")
    with pytest.raises(ResearchError, match="could not finish the report"):
        run_research("q", crew.choose_model(), fake_search)


# ---------- choosing a model and a search service ----------


def test_model_choice(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)

    def installed(url, timeout):
        return httpx.Response(200, json={"models": [{"name": "nomic-embed-text"}, {"name": "llama3.2:latest"}]})

    monkeypatch.setattr(httpx, "get", installed)
    assert crew.choose_model().model == "llama3.2:latest"

    def not_running(url, timeout):
        raise httpx.ConnectError("no")

    monkeypatch.setattr(httpx, "get", not_running)
    assert crew.choose_model() is None


def test_search_choice(monkeypatch):
    monkeypatch.delenv("LINKUP_API_KEY", raising=False)
    assert search.choose_search()[0] == "Wikipedia"
    monkeypatch.setenv("LINKUP_API_KEY", "test")
    assert search.choose_search()[0] == "LinkUp"


def test_wikipedia_answer_is_read_in_order(monkeypatch):
    pages = [
        {"title": "B", "index": 2, "fullurl": "https://b", "extract": "second"},
        {"title": "A", "index": 1, "fullurl": "https://a", "extract": "first"},
    ]

    def get(url, headers, params, timeout):
        assert params["gsrsearch"] == "solid-state batteries"
        return httpx.Response(200, json={"query": {"pages": pages}}, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx, "get", get)
    assert [page.title for page in search.wikipedia("What are solid-state batteries?")] == ["A", "B"]


@pytest.mark.skipif("LIVE_TESTS" not in os.environ, reason="needs the internet")
def test_real_wikipedia():
    pages = search.wikipedia("How do solid-state batteries work?")
    assert any("electrolyte" in page.text for page in pages)


# ---------- the MCP server and the web page ----------


def test_mcp_server_answers_over_stdio(model_url):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    # No internet is needed: the proxy address leads nowhere, so the search fails and says so.
    env = {
        **os.environ, "LLM_MODEL": "ollama/fake", "LLM_BASE_URL": model_url,
        "HTTPS_PROXY": "http://127.0.0.1:9", "LINKUP_API_KEY": "",
    }

    async def talk():
        parameters = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")], env=env)
        async with stdio_client(parameters) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            result = await session.call_tool("deep_research", {"question": "What is a battery?"})
            return [tool.name for tool in tools.tools], result.content[0].text

    names, text = asyncio.run(asyncio.wait_for(talk(), 60))
    assert names == ["deep_research"]
    assert text == "No report: Wikipedia could not be reached."


def test_app_shows_search_results_without_a_model(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(crew, "choose_model", lambda: None)
    monkeypatch.setattr(search, "choose_search", lambda: ("Test", fake_search))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.button[0].click().run()
    assert not app.exception
    assert app.subheader[0].value == "Search results"
    assert any("solid electrolyte" in block.value for block in app.text)
