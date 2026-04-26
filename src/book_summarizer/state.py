"""BookState TypedDict definition for the LangGraph workflow."""

from typing import TypedDict


class DDGResult(TypedDict):
    """A single DuckDuckGo search result."""

    title: str
    snippet: str
    url: str


class BookState(TypedDict, total=False):
    """State for the book summarizer LangGraph workflow.

    Attributes:
        query: The search query (e.g., "Atomic Habits by James Clear").
        google_books_data: The volumeInfo from Google Books API first result.
        ddg_results: List of DuckDuckGo search results.
        book_title: Extracted/confirmed book title.
        book_author: Extracted/confirmed book author(s).
        book_description: Book description from Google Books.
        book_categories: Book categories/genres.
        book_page_count: Number of pages in the book.
        cleaned_content: Filtered and combined content for LLM summarization.
        summary: The final synthesized book summary.
        error: Error message if something went wrong.
    """

    query: str
    google_books_data: dict
    ddg_results: list[DDGResult]
    book_title: str
    book_author: str
    book_description: str
    book_categories: list[str]
    book_page_count: int
    cleaned_content: str
    summary: str
    error: str
