"""Web search, and a book that remembers every page that was found."""

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx

HEADERS = {"User-Agent": "deep-research-demo/1.0 (https://github.com/adityavikramsingh07)"}
STOP_WORDS = frozenset(
    "a about an and are as at be by can could did do does for from had has have how i in is it its many much me my of on "
    "or our should so that the their there these they this those to was we were what when where which who whom whose why "
    "will with would you your tell explain describe please".split()
)


class SearchError(RuntimeError):
    """The search did not work. The message is safe to show to the user."""


@dataclass(frozen=True)
class Page:
    title: str
    url: str
    text: str


Search = Callable[[str], list[Page]]


def linkup(query: str) -> list[Page]:
    from linkup import LinkupClient

    try:
        response = LinkupClient(api_key=os.environ["LINKUP_API_KEY"]).search(
            query, depth="standard", output_type="searchResults", max_results=6
        )
    except Exception as error:  # the package has a dozen error types, and one message is enough here
        raise SearchError(f"LinkUp could not answer ({type(error).__name__}). Check your key and your balance.") from error
    return [Page(r.name, r.url, r.content) for r in response.results if getattr(r, "content", "")]


def wikipedia(query: str) -> list[Page]:
    # Wikipedia matches words, so "what is the" would only bring in unrelated pages.
    words = [word for word in re.findall(r"[\w-]+", query) if word.lower() not in STOP_WORDS]
    try:
        response = httpx.get(
            "https://en.wikipedia.org/w/api.php",
            headers=HEADERS,
            params={
                "action": "query", "format": "json", "formatversion": 2,
                "generator": "search", "gsrsearch": " ".join(words) or query, "gsrlimit": 5,
                "prop": "extracts|info", "inprop": "url", "exintro": 1, "explaintext": 1, "exlimit": "max",
            },
            timeout=15.0,
        )
        response.raise_for_status()
        found = response.json().get("query", {}).get("pages", [])
    except (httpx.HTTPError, ValueError) as error:
        raise SearchError("Wikipedia could not be reached.") from error
    found.sort(key=lambda page: page.get("index", 99))
    return [Page(p["title"], p["fullurl"], p.get("extract", "")) for p in found]


def choose_search() -> tuple[str, Search]:
    """The name of the search service in use, and the function that calls it."""
    return ("LinkUp", linkup) if os.getenv("LINKUP_API_KEY") else ("Wikipedia", wikipedia)


@dataclass
class SourceBook:
    """Gives every page a number, so the agents can only cite pages that really exist."""

    search: Search
    limit: int = 6  # searches per report, so an agent can never search without end
    pages: list[Page] = field(default_factory=list)
    queries: list[str] = field(default_factory=list)

    def look_up(self, query: str) -> str:
        """Searches, and returns the pages as numbered text for the agents."""
        query = query.strip()
        if not query:
            return "Give a search query."
        if query.lower() in (old.lower() for old in self.queries):
            return "This was already searched. Use the results you have, or search for something else."
        if len(self.queries) >= self.limit:
            return "The search limit is reached. Work with the results you have."
        self.queries.append(query)
        numbers = []
        for page in self.search(query):
            if not page.text.strip() or not page.url.startswith(("https://", "http://")):
                continue
            known = next((i for i, old in enumerate(self.pages) if old.url == page.url), None)
            if known is None:
                self.pages.append(page)
                known = len(self.pages) - 1
            numbers.append(known + 1)
        if not numbers:
            return "Nothing found. Try other words."
        return "\n\n".join(
            f"[{n}] {self.pages[n - 1].title}\n{self.pages[n - 1].text.strip()[:1500]}" for n in dict.fromkeys(numbers)
        )
