"""Fetch details node - processes raw search results into clean, LLM-ready content."""

import re

from book_summarizer.state import BookState

# Relevance signals for filtering DuckDuckGo results
RELEVANCE_SIGNALS = [
    "book",
    "author",
    "chapter",
    "summary",
    "review",
    "key ideas",
    "takeaway",
    "lesson",
]

MIN_SNIPPET_LENGTH = 30
MAX_FILTERED_RESULTS = 6


def _parse_query_fallback(query: str) -> tuple[str, str]:
    """Parse book title and author from query string as fallback.

    Attempts to split on " by " to separate title from author.

    Args:
        query: The original search query.

    Returns:
        Tuple of (title, author). Author may be empty string if not found.
    """
    if not query:
        return "", ""

    # Try to split on " by " (case insensitive)
    match = re.split(r"\s+by\s+", query, maxsplit=1, flags=re.IGNORECASE)

    if len(match) == 2:
        return match[0].strip(), match[1].strip()

    # No "by" found, assume entire query is the title
    return query.strip(), ""


def _is_relevant_snippet(snippet: str, book_title: str) -> bool:
    """Check if a snippet contains relevance signals.

    Args:
        snippet: The snippet text to check.
        book_title: The book title to also check for.

    Returns:
        True if snippet contains at least one relevance signal or the book title.
    """
    if not snippet:
        return False

    snippet_lower = snippet.lower()

    # Check for relevance signals
    for signal in RELEVANCE_SIGNALS:
        if signal in snippet_lower:
            return True

    # Check for book title (if we have one)
    if book_title and book_title.lower() in snippet_lower:
        return True

    return False


def fetch_details(state: BookState) -> BookState:
    """Process raw search results into clean, LLM-ready content.

    Step 1: Extract confirmed book metadata from google_books_data,
            or parse from query as fallback.
    Step 2: Filter DuckDuckGo results for relevance.
    Step 3: Build cleaned_content string for LLM summarization.

    Args:
        state: The current BookState with search results.

    Returns:
        Updated state with book_title, book_author, book_description,
        book_categories, book_page_count, and cleaned_content.
    """
    google_books_data = state.get("google_books_data", {})
    ddg_results = state.get("ddg_results", [])
    query = state.get("query", "")

    # Step 1: Extract confirmed book metadata
    if google_books_data:
        book_title = google_books_data.get("title", "")
        # Authors is a list in Google Books API
        authors = google_books_data.get("authors", [])
        book_author = ", ".join(authors) if authors else ""
        book_description = google_books_data.get("description", "")
        book_categories = google_books_data.get("categories", [])
        book_page_count = google_books_data.get("pageCount", 0)
    else:
        # Fallback: parse from query
        book_title, book_author = _parse_query_fallback(query)
        book_description = ""
        book_categories = []
        book_page_count = 0

    # Step 2: Filter DuckDuckGo results
    filtered_results = []

    for result in ddg_results:
        snippet = result.get("snippet", "")

        # Skip snippets that are too short
        if len(snippet) < MIN_SNIPPET_LENGTH:
            continue

        # Check for relevance signals
        if _is_relevant_snippet(snippet, book_title):
            filtered_results.append(result)

        # Stop once we have enough results
        if len(filtered_results) >= MAX_FILTERED_RESULTS:
            break

    # Step 3: Build cleaned_content string
    content_parts = []

    # Prepend the Google Books description if available
    if book_description:
        content_parts.append(f"Book Description:\n{book_description}")

    # Add filtered snippets
    if filtered_results:
        content_parts.append("\nWeb Research:")
        for i, result in enumerate(filtered_results, 1):
            snippet = result.get("snippet", "")
            title = result.get("title", "")
            content_parts.append(f"\n[{i}] {title}\n{snippet}")

    cleaned_content = "\n".join(content_parts)

    return {
        "book_title": book_title,
        "book_author": book_author,
        "book_description": book_description,
        "book_categories": book_categories,
        "book_page_count": book_page_count,
        "cleaned_content": cleaned_content,
    }
