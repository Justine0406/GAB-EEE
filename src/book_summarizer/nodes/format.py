"""Format output node - renders the final summary using Rich."""

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from book_summarizer.state import BookState

# Create console for output (legacy_windows=False to avoid encoding issues)
console = Console(force_terminal=True, legacy_windows=False)


def format_output(state: BookState) -> dict:
    """Format and print the book summary using Rich.

    Displays a nicely formatted panel with the book summary rendered
    as Markdown, plus a footer showing the number of sources used.

    Args:
        state: The current BookState with summary and metadata.

    Returns:
        Empty dict (this node only prints, doesn't modify state).
    """
    summary = state.get("summary", "No summary available.")
    book_title = state.get("book_title", "Unknown Title")
    book_author = state.get("book_author", "Unknown Author")
    ddg_results = state.get("ddg_results", [])
    google_books_data = state.get("google_books_data", {})

    # Build panel title with book title and author
    panel_title = f"[bold cyan]{book_title}[/bold cyan] by [italic]{book_author}[/italic]"

    # Render summary as Markdown inside a Panel
    console.print()
    console.print(Panel(
        Markdown(summary),
        title=panel_title,
        expand=False,
        border_style="green",
    ))

    # Calculate source count: DDG results + 1 if Google Books data exists
    source_count = len(ddg_results)
    if google_books_data:
        source_count += 1

    # Print footer with source count
    console.print(
        f"\n[dim]Sourced from {source_count} reference{'s' if source_count != 1 else ''}[/dim]",
        justify="center",
    )

    return {}
