"""Summarize node - synthesizes book information into a summary using Groq LLM."""

import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from book_summarizer.prompts import SUMMARIZE_PROMPT
from book_summarizer.state import BookState
from book_summarizer.utils import exponential_backoff_retry, is_rate_limit_error

# Load environment variables from .env
load_dotenv()


def synthesize_summary(state: BookState) -> dict:
    """Generate a book summary using Groq LLM.

    Takes the processed book information from state and uses the Groq API
    with llama-3.3-70b-versatile to generate a structured summary.

    Features:
    - Exponential backoff retry on rate limits (429 errors)
    - Retries up to 3 times with delays: 2s, 4s, 8s

    Args:
        state: The current BookState with book_title, book_author,
               book_description, and cleaned_content.

    Returns:
        Dict with 'summary' key containing the generated summary,
        or 'error' key if generation failed.
    """
    # Extract values from state
    title = state.get("book_title", "Unknown")
    author = state.get("book_author", "Unknown")
    description = state.get("book_description", "No description available.")
    cleaned_content = state.get("cleaned_content", "No additional context available.")

    # Format the prompt
    formatted_prompt = SUMMARIZE_PROMPT.format(
        title=title,
        author=author,
        description=description,
        cleaned_content=cleaned_content,
    )

    # Check for API key
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return {"error": "Failed to generate summary: GROQ_API_KEY not found in environment"}

    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0.3,
        api_key=api_key,
    )

    def do_invoke() -> str:
        response = llm.invoke(formatted_prompt)
        return response.content

    try:
        summary = exponential_backoff_retry(
            do_invoke,
            max_retries=3,
            base_delay=2.0,
            max_delay=15.0,
            retry_on=is_rate_limit_error,
        )
        return {"summary": summary}
    except Exception as e:
        return {"error": f"Failed to generate summary: {e}"}


if __name__ == "__main__":
    from rich.console import Console
    from rich.markdown import Markdown
    from rich.panel import Panel

    from book_summarizer.nodes.fetch import fetch_details
    from book_summarizer.nodes.search import search_books

    # Create console with UTF-8 encoding for Windows compatibility
    console = Console(force_terminal=True)

    # Test query
    query = "Atomic Habits by James Clear"

    console.print(Panel(f"[bold blue]Testing Book Summarizer Pipeline[/bold blue]\n\nQuery: {query}"))

    # Chain all 3 nodes: search_books -> fetch_details -> synthesize_summary
    console.print("\n[yellow]Step 1:[/yellow] Searching for book information...")
    state = {"query": query}
    state.update(search_books(state))

    console.print(f"  [green]>[/green] Google Books: {state.get('book_title', state.get('google_books_data', {}).get('title', 'N/A'))}")
    console.print(f"  [green]>[/green] DDG Results: {len(state.get('ddg_results', []))} found")

    console.print("\n[yellow]Step 2:[/yellow] Processing and filtering results...")
    state.update(fetch_details(state))

    console.print(f"  [green]>[/green] Title: {state.get('book_title', 'N/A')}")
    console.print(f"  [green]>[/green] Author: {state.get('book_author', 'N/A')}")
    console.print(f"  [green]>[/green] Cleaned content: {len(state.get('cleaned_content', ''))} chars")

    console.print("\n[yellow]Step 3:[/yellow] Generating summary with Groq LLM...")
    state.update(synthesize_summary(state))

    # Display the result
    if "error" in state:
        console.print(Panel(f"[bold red]Error:[/bold red] {state['error']}", title="Error"))
    else:
        summary = state.get("summary", "No summary generated")
        console.print(Panel(Markdown(summary), title="[bold green]Book Summary[/bold green]", expand=False))
