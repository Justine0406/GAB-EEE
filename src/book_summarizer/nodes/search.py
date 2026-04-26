"""Search books node - searches for books using DuckDuckGo and Google Books API."""

import time

import httpx
from ddgs import DDGS

from book_summarizer.state import BookState
from book_summarizer.utils import (
    exponential_backoff_retry,
    get_cached,
    is_rate_limit_error,
    set_cached,
)

GOOGLE_BOOKS_API_URL = "https://www.googleapis.com/books/v1/volumes"


def _fetch_google_books(query: str) -> dict:
    """Fetch book data from Google Books API with retry logic.

    Args:
        query: The search query.

    Returns:
        The volumeInfo dict from the first result, or empty dict.
    """
    cache_key = f"google_books:{query}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    def do_request() -> dict:
        with httpx.Client(timeout=10.0) as client:
            response = client.get(
                GOOGLE_BOOKS_API_URL,
                params={"q": query, "maxResults": 3},
            )
            response.raise_for_status()
            data = response.json()

            items = data.get("items", [])
            if items:
                return items[0].get("volumeInfo", {})
            return {}

    try:
        result = exponential_backoff_retry(
            do_request,
            max_retries=3,
            base_delay=2.0,
            max_delay=15.0,
            retry_on=is_rate_limit_error,
        )
        # Cache successful results
        if result:
            set_cached(cache_key, result)
        return result
    except Exception:
        return {}


def _fetch_ddg_results(query: str) -> list[dict]:
    """Fetch search results from DuckDuckGo with retry logic.

    Args:
        query: The search query.

    Returns:
        List of result dicts with title, snippet, url.
    """
    cache_key = f"ddg:{query}"
    cached = get_cached(cache_key)
    if cached is not None:
        return cached

    search_query = f"{query} book summary key ideas review"

    def do_search() -> list[dict]:
        with DDGS() as ddgs:
            results = list(ddgs.text(search_query, max_results=8))

            if results:
                return [
                    {
                        "title": result.get("title", ""),
                        "snippet": result.get("body", ""),
                        "url": result.get("href", ""),
                    }
                    for result in results
                ]
            return []

    try:
        result = exponential_backoff_retry(
            do_search,
            max_retries=3,
            base_delay=2.0,
            max_delay=15.0,
            retry_on=is_rate_limit_error,
        )
        # Cache successful results
        if result:
            set_cached(cache_key, result)
        return result
    except Exception:
        return []


def search_books(state: BookState) -> BookState:
    """Search for book information using Google Books API and DuckDuckGo.

    Takes state["query"] (a book title like "Atomic Habits by James Clear") and:
    1. Searches Google Books API for book metadata (title, authors, description,
       categories, pageCount, publishedDate).
    2. Searches DuckDuckGo for summaries, key ideas, and reviews.

    Features:
    - Exponential backoff retry on rate limits (429 errors)
    - 24-hour local cache to avoid repeated API calls
    - Graceful degradation if one source fails

    Args:
        state: The current BookState containing the query.

    Returns:
        Updated state with:
        - google_books_data: volumeInfo from first Google Books result (or empty dict)
        - ddg_results: list of dicts with title, snippet, url (or empty list)
        - error: set only if BOTH searches fail
    """
    query = state.get("query", "")
    if not query:
        return {"error": "No query provided", "google_books_data": {}, "ddg_results": []}

    # 1. Google Books API search (with retry and cache)
    google_books_data = _fetch_google_books(query)

    # Add small delay between API calls to be respectful
    time.sleep(0.5)

    # 2. DuckDuckGo search (with retry and cache)
    # Use the book title from Google Books if available for better search results
    book_title = google_books_data.get("title", query)
    ddg_results = _fetch_ddg_results(book_title)

    # Build the result state
    result: BookState = {
        "google_books_data": google_books_data,
        "ddg_results": ddg_results,
    }

    # Set error only if BOTH searches failed
    if not google_books_data and not ddg_results:
        result["error"] = "No results found for this book"

    return result
