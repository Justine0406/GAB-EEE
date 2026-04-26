# Book Summarizer - Complete Architecture Documentation

> A comprehensive line-by-line walkthrough of the entire codebase

## Table of Contents

1. [Project Overview](#project-overview)
2. [Directory Structure](#directory-structure)
3. [Data Flow Diagram](#data-flow-diagram)
4. [Core Components](#core-components)
   - [State Definition (state.py)](#1-state-definition-statepy)
   - [Graph Orchestration (graph.py)](#2-graph-orchestration-graphpy)
   - [CLI Interface (main.py)](#3-cli-interface-mainpy)
   - [Prompt Engineering (prompts.py)](#4-prompt-engineering-promptspy)
   - [Utilities (utils.py)](#5-utilities-utilspy)
5. [Pipeline Nodes](#pipeline-nodes)
   - [Search Node (nodes/search.py)](#6-search-node-nodessearchpy)
   - [Fetch Node (nodes/fetch.py)](#7-fetch-node-nodesfetchpy)
   - [Summarize Node (nodes/summarizepy)](#8-summarize-node-nodessummarizepy)
   - [Format Node (nodes/format.py)](#9-format-node-nodesformatpy)
6. [Package Configuration](#package-configuration)
7. [How Everything Connects](#how-everything-connects)

---

## Project Overview

**Book Summarizer** is a polished CLI tool that generates AI-powered book summaries using:
- **LangGraph**: State machine orchestration for the pipeline
- **Groq API**: LLM inference using `llama-3.3-70b-versatile`
- **Google Books API**: Book metadata retrieval
- **DuckDuckGo Search**: Web scraping for reviews and summaries
- **Rich**: Beautiful terminal UI

### Key Design Patterns

| Pattern | Implementation |
|---------|----------------|
| **State Machine** | LangGraph StateGraph with typed state container |
| **Pipeline Architecture** | Sequential nodes with conditional error routing |
| **Graceful Degradation** | Continues if one data source fails |
| **Exponential Backoff** | Retries with increasing delays on rate limits |
| **Local Caching** | 24-hour file-based cache to minimize API calls |

---

## Directory Structure

```
book-summarizer/
├── src/book_summarizer/          # Main package directory
│   ├── __init__.py               # Package marker
│   ├── __main__.py               # Module entry point
│   ├── main.py                   # CLI entry point (486 lines)
│   ├── graph.py                  # LangGraph workflow (93 lines)
│   ├── state.py                  # State type definitions (42 lines)
│   ├── prompts.py                # LLM prompt template (27 lines)
│   ├── utils.py                  # Caching & retry utilities (152 lines)
│   └── nodes/                    # Pipeline node functions
│       ├── __init__.py           # Node exports
│       ├── search.py             # Google Books + DDG search (158 lines)
│       ├── fetch.py              # Content filtering (152 lines)
│       ├── summarize.py          # Groq LLM summarization (116 lines)
│       └── format.py             # Rich output formatting (55 lines)
├── pyproject.toml                # Project configuration
├── .env                          # API keys (GROQ_API_KEY)
└── uv.lock                       # Dependency lock file
```

---

## Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER INPUT                                      │
│                    "Atomic Habits by James Clear"                           │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              main.py                                         │
│  ┌─────────────────┐    ┌──────────────────┐    ┌─────────────────────┐    │
│  │ parse CLI args  │ -> │ create session   │ -> │ run_summarizer()    │    │
│  └─────────────────┘    └──────────────────┘    └─────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           graph.py (LangGraph)                               │
│                                                                              │
│   START ──▶ search_books ──▶ fetch_details ──▶ [error?] ──▶ synthesize     │
│                                                    │              │          │
│                                                    ▼              ▼          │
│                                                   END  ◀──── [error?]       │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
┌──────────────────────┐ ┌──────────────────┐ ┌──────────────────────┐
│    search.py         │ │    fetch.py      │ │   summarize.py       │
│  ┌────────────────┐  │ │ ┌──────────────┐ │ │ ┌──────────────────┐ │
│  │ Google Books   │  │ │ │ Parse query  │ │ │ │ Format prompt    │ │
│  │ API call       │  │ │ │ fallback     │ │ │ │ with metadata    │ │
│  └────────────────┘  │ │ └──────────────┘ │ │ └──────────────────┘ │
│  ┌────────────────┐  │ │ ┌──────────────┐ │ │ ┌──────────────────┐ │
│  │ DuckDuckGo     │  │ │ │ Filter DDG   │ │ │ │ Call Groq API    │ │
│  │ web search     │  │ │ │ by relevance │ │ │ │ with retry       │ │
│  └────────────────┘  │ │ └──────────────┘ │ │ └──────────────────┘ │
└──────────────────────┘ │ ┌──────────────┐ │ └──────────────────────┘
                         │ │ Build clean  │ │
                         │ │ LLM content  │ │
                         │ └──────────────┘ │
                         └──────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              OUTPUT                                          │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │ ╭─────────────────────────────────────────────────────────────────╮ │   │
│  │ │ Atomic Habits by James Clear                                    │ │   │
│  │ ├─────────────────────────────────────────────────────────────────┤ │   │
│  │ │ OVERVIEW: ...                                                   │ │   │
│  │ │ KEY IDEAS: ...                                                  │ │   │
│  │ │ KEY TAKEAWAYS: ...                                              │ │   │
│  │ ╰─────────────────────────────────────────────────────────────────╯ │   │
│  │            Sourced from 7 references                                │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Core Components

### 1. State Definition (`state.py`)

This file defines the typed state container that flows through the entire pipeline.

```python
"""BookState TypedDict definition for the LangGraph workflow."""

from typing import TypedDict
```

**Lines 1-3**: Module docstring and import. `TypedDict` allows us to define dictionaries with typed keys, providing IDE autocomplete and type checking.

---

```python
class DDGResult(TypedDict):
    """A single DuckDuckGo search result."""

    title: str
    snippet: str
    url: str
```

**Lines 6-11**: Defines the structure of a single DuckDuckGo search result:
- `title`: The webpage title (e.g., "Atomic Habits Summary - Key Ideas")
- `snippet`: The text excerpt shown in search results
- `url`: The source webpage URL

---

```python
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
```

**Lines 14-41**: The main state container:
- `total=False`: Makes all fields optional (not all fields exist at every pipeline stage)
- This state object is passed through each node, which reads and updates specific fields
- **Flow**: `query` → (search) → `google_books_data`, `ddg_results` → (fetch) → `book_*` fields, `cleaned_content` → (summarize) → `summary`

---

### 2. Graph Orchestration (`graph.py`)

This file wires up the LangGraph state machine that orchestrates the pipeline.

```python
"""LangGraph StateGraph wiring for the book summarizer workflow."""

from typing import Literal

from langgraph.graph import END, START, StateGraph

from book_summarizer.nodes.fetch import fetch_details
from book_summarizer.nodes.search import search_books
from book_summarizer.nodes.summarize import synthesize_summary
from book_summarizer.state import BookState
```

**Lines 1-10**: Imports:
- `Literal`: For type-safe routing values
- `END, START, StateGraph`: LangGraph primitives for building the graph
- Node functions from the `nodes/` subpackage
- `BookState`: The typed state container

---

```python
def check_error_after_fetch(state: BookState) -> Literal["end", "synthesize_summary"]:
    """Check if there's an error after fetch_details.

    Args:
        state: The current BookState.

    Returns:
        "end" if error exists, "synthesize_summary" otherwise.
    """
    if state.get("error"):
        return "end"
    return "synthesize_summary"
```

**Lines 13-24**: Conditional routing function #1:
- Called after `fetch_details` node completes
- Checks if `state["error"]` is set
- Returns `"end"` to stop pipeline, or `"synthesize_summary"` to continue
- Uses `Literal` type for safety - can only return these two exact strings

---

```python
def check_error_after_summarize(state: BookState) -> Literal["end", "complete"]:
    """Check if there's an error after synthesize_summary.

    Args:
        state: The current BookState.

    Returns:
        "end" if error exists, "complete" otherwise.
    """
    if state.get("error"):
        return "end"
    return "complete"
```

**Lines 27-38**: Conditional routing function #2:
- Called after `synthesize_summary` node completes
- Same logic: check for error, route accordingly
- Both "end" and "complete" route to `END` (see edges below)

---

```python
def build_graph() -> StateGraph:
    """Build the book summarizer StateGraph.

    Graph flow:
        START -> search_books -> fetch_details -> check_error
            -> (if error) END
            -> (if no error) synthesize_summary -> check_error -> END

    Note: This graph only processes data. All output/formatting is handled
    by the CLI layer in main.py.

    Returns:
        The configured StateGraph.
    """
    # Create the graph with BookState
    graph = StateGraph(BookState)
```

**Lines 41-56**: Graph builder function start:
- Creates a `StateGraph` parameterized with `BookState`
- The state type tells LangGraph what shape of data flows through nodes

---

```python
    # Add processing nodes only (no output nodes)
    graph.add_node("search_books", search_books)
    graph.add_node("fetch_details", fetch_details)
    graph.add_node("synthesize_summary", synthesize_summary)
```

**Lines 58-61**: Register the three processing nodes:
- Each node is a function that takes `BookState` and returns a dict of updates
- Node names (`"search_books"`) are used for routing

---

```python
    # Add edges for the main flow
    graph.add_edge(START, "search_books")
    graph.add_edge("search_books", "fetch_details")
```

**Lines 63-65**: Static edges (always followed):
- `START` → `search_books`: Pipeline begins here
- `search_books` → `fetch_details`: Always go to fetch after search

---

```python
    # Add conditional edge after fetch_details
    graph.add_conditional_edges(
        "fetch_details",
        check_error_after_fetch,
        {
            "end": END,
            "synthesize_summary": "synthesize_summary",
        },
    )
```

**Lines 67-75**: First conditional edge:
- After `fetch_details`, calls `check_error_after_fetch`
- If function returns `"end"` → go to `END` (stop pipeline)
- If returns `"synthesize_summary"` → go to `synthesize_summary` node

---

```python
    # Add conditional edge after synthesize_summary
    graph.add_conditional_edges(
        "synthesize_summary",
        check_error_after_summarize,
        {
            "end": END,
            "complete": END,
        },
    )

    return graph
```

**Lines 77-87**: Second conditional edge:
- After `synthesize_summary`, calls `check_error_after_summarize`
- Both outcomes route to `END` (pipeline complete either way)
- The distinction allows for potential future handling of success vs error states

---

```python
# Build and compile the graph
graph = build_graph()
app = graph.compile()
```

**Lines 90-92**: Module-level execution:
- Calls `build_graph()` to create the graph
- Compiles it into an executable `app` object
- `app.invoke(initial_state)` runs the entire pipeline

---

### 3. CLI Interface (`main.py`)

The main entry point with 486 lines of CLI logic.

#### Imports and Windows Fix (Lines 1-30)

```python
"""CLI entry point for the book summarizer - a polished interactive terminal app."""

import argparse
import io
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.rule import Rule
from rich.status import Status
from rich.table import Table
from rich.text import Text

from book_summarizer.graph import app
from book_summarizer.state import BookState
from book_summarizer.utils import clear_cache
```

**Lines 1-22**: Standard library and third-party imports:
- `argparse`: CLI argument parsing
- `io, os, sys`: System operations
- `re`: Regular expressions for slugifying
- `dataclasses`: For `SessionState` class
- `pathlib`: Cross-platform file paths
- `rich.*`: Terminal UI components
- Local imports: `app` (compiled graph), `BookState`, `clear_cache`

---

```python
# Fix Windows console encoding for Unicode/emoji support
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# Console with Windows compatibility
console = Console(force_terminal=True)
```

**Lines 24-30**: Windows Unicode fix:
- Windows command prompt defaults to CP1252 encoding
- Rewraps stdout/stderr with UTF-8 encoding
- `errors="replace"` prevents crashes on unencodable characters
- `force_terminal=True` enables colors even in pipes

---

#### Color Scheme and Session State (Lines 32-55)

```python
# Color scheme
COLORS = {
    "primary": "cyan",
    "secondary": "magenta",
    "success": "green",
    "warning": "yellow",
    "error": "red",
    "muted": "dim",
    "accent": "bright_blue",
}
```

**Lines 32-41**: Centralized color definitions:
- Used throughout the CLI for consistent styling
- Rich color names (e.g., `"cyan"`, `"dim"`, `"bright_blue"`)

---
    
```python
@dataclass
class SessionState:
    """Tracks session state for interactive mode."""

    auto_save: bool = False
    verbose: bool = False
    history: list[dict] = field(default_factory=list)

    def add_to_history(self, title: str, author: str) -> None:
        """Add a book to the session history."""
        self.history.append({"title": title, "author": author})
```

**Lines 44-55**: Session state dataclass:
- `auto_save`: Whether to save summaries to .md files automatically
- `verbose`: Whether to show step-by-step progress
- `history`: List of `{title, author}` dicts for books summarized this session
- `field(default_factory=list)`: Ensures each instance gets its own list

---

#### Utility Functions (Lines 57-89)

```python
def slugify(text: str) -> str:
    """Convert text to a URL/filename-safe slug."""
    slug = text.lower()                          # "Atomic Habits" -> "atomic habits"
    slug = slug.replace(" ", "-")                # "atomic habits" -> "atomic-habits"
    slug = re.sub(r"[^a-z0-9\-]", "", slug)      # Remove non-alphanumeric
    slug = re.sub(r"-+", "-", slug)              # Collapse multiple dashes
    slug = slug.strip("-")                       # Remove leading/trailing dashes
    return slug
```

**Lines 57-64**: Converts titles to filenames:
- Input: `"Atomic Habits by James Clear"`
- Output: `"atomic-habits-by-james-clear"`

---

```python
def save_summary_to_file(state: BookState, output_dir: Path | None = None) -> Path:
    """Save the book summary to a markdown file."""
    book_title = state.get("book_title", "unknown-book")
    book_author = state.get("book_author", "Unknown Author")
    summary = state.get("summary", "No summary available.")
    ddg_results = state.get("ddg_results", [])
    google_books_data = state.get("google_books_data", {})

    source_count = len(ddg_results) + (1 if google_books_data else 0)

    filename = f"{slugify(book_title)}.md"
    filepath = output_dir / filename if output_dir else Path(filename)

    content = f"""# {book_title}
**Author:** {book_author}

{summary}

---
*Generated by book-summarizer | Sourced from {source_count} reference{'s' if source_count != 1 else ''}*
"""
    filepath.write_text(content, encoding="utf-8")
    return filepath
```

**Lines 67-89**: Saves summary to markdown:
- Extracts all relevant state fields
- Calculates source count (DDG results + 1 if Google Books)
- Builds markdown content with title, author, summary, and footer
- Writes to file with UTF-8 encoding

---

#### UI Display Functions (Lines 92-233)

```python
def print_welcome_banner() -> None:
    """Display the welcome banner with styled title."""
    title = Text()
    title.append("📚 ", style="bold")
    title.append("Book Summarizer", style="bold bright_cyan")

    subtitle = Text("AI-powered book summaries at your fingertips", style="italic dim")

    banner_content = Text()
    banner_content.append(title)
    banner_content.append("\n")
    banner_content.append(subtitle)

    console.print()
    console.print(
        Panel(
            banner_content,
            border_style="bright_cyan",
            box=__import__("rich.box", fromlist=["DOUBLE"]).DOUBLE,
            padding=(1, 2),
        )
    )
    console.print()
    console.print(
        f"[{COLORS['muted']}]Type a book title to get started, or [bold]/help[/bold] for commands[/{COLORS['muted']}]"
    )
    console.print()
```

**Lines 92-118**: Welcome banner:
- Uses `Text` objects for styled text composition
- Dynamic import of `DOUBLE` box style (for aesthetic border)
- `Panel` wraps content in a bordered box
- `padding=(1, 2)` = 1 line vertical, 2 chars horizontal

---

```python
def print_help_table() -> None:
    """Display the help table with available commands."""
    table = Table(
        title="Available Commands",
        title_style=f"bold {COLORS['primary']}",
        border_style=COLORS["primary"],
        show_header=True,
        header_style=f"bold {COLORS['secondary']}",
    )

    table.add_column("Command", style=f"bold {COLORS['accent']}")
    table.add_column("Description", style="white")

    commands = [
        ("/help", "Show this help message"),
        ("/save on|off", "Toggle auto-save to markdown files"),
        ("/verbose on|off", "Toggle verbose mode with step details"),
        ("/history", "Show books summarized this session"),
        ("/clear", "Clear the terminal screen"),
        ("/clear-cache", "Clear the local API cache"),
        ("/quit, /exit", "Exit the application"),
    ]

    for cmd, desc in commands:
        table.add_row(cmd, desc)

    console.print()
    console.print(table)
    console.print()
```

**Lines 121-149**: Help table:
- `Table` from Rich for formatted output
- Two columns: Command and Description
- Iterates over command tuples to add rows

---

```python
def print_history(session: SessionState) -> None:
    """Display the session history table."""
    if not session.history:
        console.print(f"[{COLORS['muted']}]No books summarized yet[/{COLORS['muted']}]")
        return

    table = Table(
        title="Session History",
        title_style=f"bold {COLORS['primary']}",
        border_style=COLORS["primary"],
        show_header=True,
        header_style=f"bold {COLORS['secondary']}",
    )

    table.add_column("#", style=f"bold {COLORS['muted']}", justify="right")
    table.add_column("Title", style=f"bold {COLORS['accent']}")
    table.add_column("Author", style="italic")

    for i, book in enumerate(session.history, 1):
        table.add_row(str(i), book["title"], book["author"])

    console.print()
    console.print(table)
    console.print()
```

**Lines 152-175**: History table:
- Early return if no history
- `enumerate(session.history, 1)` starts numbering at 1
- Three columns: #, Title, Author

---

```python
def print_goodbye() -> None:
    """Display a styled goodbye message."""
    console.print()
    console.print(
        Panel(
            Text("Thanks for using Book Summarizer! Happy reading! 📖", style="bold"),
            border_style=COLORS["success"],
            padding=(0, 2),
        )
    )
    console.print()
```

**Lines 178-188**: Goodbye message with green border.

---

```python
def print_error_panel(message: str) -> None:
    """Display an error in a styled panel."""
    console.print()
    console.print(
        Panel(
            Text(f"⚠️  {message}", style="bold"),
            border_style=COLORS["error"],
            title="[bold red]Error[/bold red]",
            padding=(0, 2),
        )
    )
    console.print()
```

**Lines 191-202**: Error panel with red border and title.

---

```python
def print_summary_panel(state: BookState) -> None:
    """Display the book summary in a styled panel."""
    book_title = state.get("book_title", "Unknown Title")
    book_author = state.get("book_author", "Unknown Author")
    summary = state.get("summary", "No summary available.")
    ddg_results = state.get("ddg_results", [])
    google_books_data = state.get("google_books_data", {})

    source_count = len(ddg_results) + (1 if google_books_data else 0)

    # Build the title
    panel_title = f"[bold bright_white]{book_title}[/bold bright_white] by [italic]{book_author}[/italic]"

    console.print()
    console.print(
        Panel(
            Markdown(summary),          # Renders markdown syntax
            title=panel_title,
            border_style="bright_green",
            expand=False,               # Don't fill terminal width
            padding=(1, 2),
        )
    )
    console.print()
    console.print(
        f"[{COLORS['muted']}]Sourced from {source_count} reference{'s' if source_count != 1 else ''}[/{COLORS['muted']}]",
        justify="center",
    )
```

**Lines 205-232**: Main summary display:
- `Markdown(summary)` renders the LLM output as formatted markdown
- Green border for success state
- `expand=False` keeps panel compact
- Centered source count footer

---

#### Core Run Function (Lines 235-313)

```python
def run_summarizer(
    query: str, session: SessionState, single_run: bool = False
) -> BookState | None:
    """Run the book summarizer pipeline with styled output.

    Args:
        query: The book query.
        session: The current session state.
        single_run: Whether this is a single-run (not interactive) mode.

    Returns:
        The final state if successful, None if there was an error.
    """
    initial_state: BookState = {
        "query": query,
        "google_books_data": {},
        "ddg_results": [],
        "book_title": "",
        "book_author": "",
        "book_description": "",
        "book_categories": [],
        "book_page_count": 0,
        "cleaned_content": "",
        "summary": "",
    }
```

**Lines 235-259**: Function signature and initial state:
- Creates empty `BookState` with just the `query` filled
- All other fields start empty/zero
- This state will flow through the entire pipeline

---

```python
    try:
        if session.verbose:
            # Verbose mode: show step-by-step progress
            console.print(f"\n[{COLORS['muted']}]🔍 Searching for \"{query}\"...[/{COLORS['muted']}]")
            console.print(f"[{COLORS['muted']}]🔍 Querying Google Books API...[/{COLORS['muted']}]")
            console.print(f"[{COLORS['muted']}]🔍 Searching DuckDuckGo...[/{COLORS['muted']}]")

            final_state = app.invoke(initial_state)

            ddg_count = len(final_state.get("ddg_results", []))
            gb_found = "Yes" if final_state.get("google_books_data") else "No"
            console.print(
                f"[{COLORS['muted']}]📊 Found {ddg_count} web results, Google Books: {gb_found}[/{COLORS['muted']}]"
            )
            console.print(f"[{COLORS['muted']}]🧹 Cleaning and filtering content...[/{COLORS['muted']}]")
            console.print(f"[{COLORS['muted']}]🤖 Generating summary with AI...[/{COLORS['muted']}]")
        else:
            # Normal mode: show spinner
            with Status(
                f"[bold {COLORS['primary']}]Searching for \"{query}\"...",
                spinner="dots",
                console=console,
            ):
                final_state = app.invoke(initial_state)
```

**Lines 261-284**: Two execution modes:
- **Verbose**: Prints step-by-step messages before/after `app.invoke()`
- **Normal**: Shows animated spinner during execution
- `app.invoke(initial_state)` executes the entire LangGraph pipeline

---

```python
        # Check for errors
        if final_state.get("error"):
            print_error_panel(final_state["error"])
            return None

        # Display the summary
        print_summary_panel(final_state)

        # Add to history
        session.add_to_history(
            final_state.get("book_title", query),
            final_state.get("book_author", "Unknown"),
        )

        # Handle auto-save
        if session.auto_save and final_state.get("summary"):
            filepath = save_summary_to_file(final_state)
            console.print(f"[bold {COLORS['success']}]💾 Saved to {filepath}[/bold {COLORS['success']}]")
            console.print()

        return final_state

    except KeyboardInterrupt:
        console.print(f"\n[{COLORS['warning']}]Interrupted[/{COLORS['warning']}]")
        return None
    except Exception as e:
        print_error_panel(f"An unexpected error occurred: {e}")
        return None
```

**Lines 286-313**: Post-processing:
- Check for pipeline errors
- Display summary panel
- Add to session history
- Auto-save if enabled
- Handle interrupts and exceptions gracefully

---

#### Slash Command Handler (Lines 316-379)

```python
def handle_slash_command(command: str, session: SessionState) -> bool:
    """Handle a slash command.

    Args:
        command: The command string (including the leading /).
        session: The current session state.

    Returns:
        True if the app should continue, False if it should exit.
    """
    parts = command.lower().split()
    cmd = parts[0]
    args = parts[1:] if len(parts) > 1 else []

    if cmd in ("/quit", "/exit"):
        print_goodbye()
        return False

    elif cmd == "/help":
        print_help_table()

    elif cmd == "/save":
        if not args:
            status = "enabled" if session.auto_save else "disabled"
            console.print(f"[{COLORS['muted']}]Auto-save is currently {status}[/{COLORS['muted']}]")
        elif args[0] == "on":
            session.auto_save = True
            console.print(f"[{COLORS['success']}]✓ Auto-save enabled[/{COLORS['success']}]")
        elif args[0] == "off":
            session.auto_save = False
            console.print(f"[{COLORS['warning']}]✗ Auto-save disabled[/{COLORS['warning']}]")
        else:
            console.print(f"[{COLORS['error']}]Usage: /save on|off[/{COLORS['error']}]")

    elif cmd == "/verbose":
        if not args:
            status = "enabled" if session.verbose else "disabled"
            console.print(f"[{COLORS['muted']}]Verbose mode is currently {status}[/{COLORS['muted']}]")
        elif args[0] == "on":
            session.verbose = True
            console.print(f"[{COLORS['success']}]✓ Verbose mode enabled[/{COLORS['success']}]")
        elif args[0] == "off":
            session.verbose = False
            console.print(f"[{COLORS['warning']}]✗ Verbose mode disabled[/{COLORS['warning']}]")
        else:
            console.print(f"[{COLORS['error']}]Usage: /verbose on|off[/{COLORS['error']}]")

    elif cmd == "/history":
        print_history(session)

    elif cmd == "/clear":
        console.clear()
        print_welcome_banner()

    elif cmd == "/clear-cache":
        count = clear_cache()
        console.print(f"[{COLORS['success']}]✓ Cleared {count} cached entries[/{COLORS['success']}]")

    else:
        console.print(
            f"[{COLORS['error']}]Unknown command. Type /help for available commands.[/{COLORS['error']}]"
        )

    return True
```

**Lines 316-379**: Complete slash command handler:
- Parses command and arguments
- Returns `False` for `/quit` and `/exit` to break the REPL loop
- Each command either modifies `session` or calls a display function
- Returns `True` to continue the REPL

---

#### Interactive Mode (Lines 382-419)

```python
def interactive_mode() -> None:
    """Run the interactive CLI loop."""
    session = SessionState()

    print_welcome_banner()

    while True:
        try:
            # Get user input with styled prompt
            user_input = Prompt.ask(f"[bold {COLORS['primary']}]📚 book>[/bold {COLORS['primary']}]")
            user_input = user_input.strip()

            if not user_input:
                continue

            # Handle slash commands
            if user_input.startswith("/"):
                should_continue = handle_slash_command(user_input, session)
                if not should_continue:
                    break
                continue

            # Run the summarizer
            run_summarizer(user_input, session)

            # Print separator between summaries
            console.print()
            console.print(Rule(style=COLORS["muted"]))
            console.print()

        except KeyboardInterrupt:
            console.print()
            print_goodbye()
            break
        except EOFError:
            console.print()
            print_goodbye()
            break
```

**Lines 382-419**: Interactive REPL:
- Creates fresh `SessionState`
- Infinite loop with `Prompt.ask()` for input
- Routes to slash command handler or summarizer
- `Rule()` prints horizontal separator between queries
- Handles Ctrl+C and Ctrl+D gracefully

---

#### Single Run Mode and Main (Lines 422-485)

```python
def single_run_mode(query: str, save: bool = False, verbose: bool = False) -> None:
    """Run a single book summary and exit."""
    session = SessionState(auto_save=save, verbose=verbose)

    # Show a mini banner for single-run mode
    console.print()
    console.print(
        f"[bold {COLORS['primary']}]📚 Book Summarizer[/bold {COLORS['primary']}]"
    )
    console.print()

    result = run_summarizer(query, session, single_run=True)

    if result is None:
        sys.exit(1)
```

**Lines 422-436**: Single-run mode:
- Creates `SessionState` with flags from CLI args
- Minimal banner (no full panel)
- Exits with code 1 on failure

---

```python
def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        prog="book-summarizer",
        description="AI-powered book summaries at your fingertips",
    )
    parser.add_argument(
        "book",
        nargs="*",
        help="The book title (e.g., 'Atomic Habits by James Clear')",
    )
    parser.add_argument(
        "--save",
        action="store_true",
        help="Save the summary to a markdown file",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show detailed progress information",
    )
    parser.add_argument(
        "--clear-cache",
        action="store_true",
        help="Clear the local cache and exit",
    )

    args = parser.parse_args()

    # Handle --clear-cache
    if args.clear_cache:
        count = clear_cache()
        console.print(f"[bold {COLORS['success']}]✓ Cleared {count} cached entries[/bold {COLORS['success']}]")
        return

    # If no book provided, enter interactive mode
    if not args.book:
        interactive_mode()
        return

    # Single-run mode
    query = " ".join(args.book)
    single_run_mode(query, save=args.save, verbose=args.verbose)


if __name__ == "__main__":
    main()
```

**Lines 439-485**: Main entry point:
- `argparse` for CLI argument parsing
- `nargs="*"` allows multiple words without quotes: `book-summarizer Atomic Habits`
- Three modes:
  1. `--clear-cache`: Clear cache and exit
  2. No arguments: Interactive mode
  3. With book title: Single-run mode
- `" ".join(args.book)` reconstructs the query from word list

---

### 4. Prompt Engineering (`prompts.py`)

```python
"""Prompt templates for the book summarizer."""

SUMMARIZE_PROMPT = """You are a book analyst. Given the following information about a book, create a concise and informative summary.

BOOK METADATA:
Title: {title}
Author: {author}
Description: {description}

ADDITIONAL CONTEXT FROM REVIEWS AND ANALYSES:
{cleaned_content}

Create a summary with exactly these 3 sections:

OVERVIEW: 2-3 sentences explaining what this book is about at its core.

KEY IDEAS: The 3-5 most important concepts or arguments from the book. Be specific — reference actual concepts, frameworks, or ideas from the book, not generic statements.

KEY TAKEAWAYS: 3-5 actionable or memorable insights a reader would walk away with.

Rules:
- Keep total output under 400 words
- Only include information supported by the provided context
- If information is insufficient for a section, say so honestly
- No filler phrases like "this groundbreaking book offers valuable insights"
"""
```

**Full file (27 lines)**: Single prompt template with:
- **Role assignment**: "You are a book analyst"
- **Input placeholders**: `{title}`, `{author}`, `{description}`, `{cleaned_content}`
- **Structured output**: Three required sections
- **Constraints**:
  - Under 400 words
  - Evidence-based (use provided context)
  - Honest about insufficient info
  - No filler phrases

---

### 5. Utilities (`utils.py`)

```python
"""Utility functions for rate limiting, caching, and retries."""

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

# Cache directory
CACHE_DIR = Path.home() / ".cache" / "book-summarizer"
CACHE_EXPIRY_HOURS = 24

T = TypeVar("T")
```

**Lines 1-13**: Setup:
- `CACHE_DIR`: Cross-platform cache location (`~/.cache/book-summarizer/`)
- `CACHE_EXPIRY_HOURS`: 24-hour TTL
- `T = TypeVar("T")`: Generic type for retry function return

---

```python
def exponential_backoff_retry(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 10.0,
    retry_on: Callable[[Exception], bool] | None = None,
) -> T:
    """Execute a function with exponential backoff retry logic.

    Args:
        func: The function to execute.
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay in seconds (doubles each retry).
        max_delay: Maximum delay between retries.
        retry_on: Optional function to check if exception is retryable.
                  If None, retries on all exceptions.

    Returns:
        The result of the function call.

    Raises:
        The last exception if all retries fail.
    """
    last_exception: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as e:
            last_exception = e

            # Check if we should retry this exception
            if retry_on is not None and not retry_on(e):
                raise

            # Don't sleep after the last attempt
            if attempt < max_retries:
                delay = min(base_delay * (2 ** attempt), max_delay)
                time.sleep(delay)

    raise last_exception  # type: ignore
```

**Lines 16-56**: Exponential backoff:
- Attempts: 0, 1, 2, 3 (4 total with `max_retries=3`)
- Delays: `1*2^0=1s`, `1*2^1=2s`, `1*2^2=4s`, `1*2^3=8s` (capped at `max_delay`)
- `retry_on`: Predicate to decide if exception is retryable
- Re-raises non-retryable exceptions immediately

---

```python
def is_rate_limit_error(error: Exception) -> bool:
    """Check if an exception indicates rate limiting.

    Args:
        error: The exception to check.

    Returns:
        True if the error indicates rate limiting.
    """
    error_str = str(error).lower()
    return (
        "429" in error_str
        or "rate limit" in error_str
        or "quota" in error_str
        or "too many requests" in error_str
    )
```

**Lines 59-74**: Rate limit detection:
- Checks error message for common rate limit indicators
- Case-insensitive matching
- Used as `retry_on` predicate throughout

---

```python
def get_cache_path(key: str) -> Path:
    """Get the cache file path for a given key.

    Args:
        key: The cache key (will be hashed).

    Returns:
        Path to the cache file.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key_hash = hashlib.md5(key.encode()).hexdigest()
    return CACHE_DIR / f"{key_hash}.json"
```

**Lines 77-88**: Cache path generation:
- Creates cache directory if needed
- MD5 hashes the key for filename safety
- Returns path like `~/.cache/book-summarizer/a1b2c3d4.json`

---

```python
def get_cached(key: str) -> dict | None:
    """Get a cached value if it exists and is not expired.

    Args:
        key: The cache key.

    Returns:
        The cached data dict, or None if not found/expired.
    """
    cache_path = get_cache_path(key)

    if not cache_path.exists():
        return None

    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        cached_time = data.get("_cached_at", 0)
        expiry_seconds = CACHE_EXPIRY_HOURS * 3600

        if time.time() - cached_time > expiry_seconds:
            # Cache expired, delete it
            cache_path.unlink(missing_ok=True)
            return None

        return data.get("value")
    except (json.JSONDecodeError, KeyError):
        return None
```

**Lines 91-117**: Cache retrieval:
- Returns `None` if file doesn't exist
- Checks `_cached_at` timestamp against 24-hour expiry
- Deletes expired cache files automatically
- Returns `data["value"]` (the actual cached content)

---

```python
def set_cached(key: str, value: dict) -> None:
    """Store a value in the cache.

    Args:
        key: The cache key.
        value: The data to cache (must be JSON-serializable).
    """
    cache_path = get_cache_path(key)

    data = {
        "_cached_at": time.time(),
        "value": value,
    }

    cache_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
```

**Lines 120-134**: Cache storage:
- Stores current timestamp with data
- `ensure_ascii=False` preserves Unicode characters
- UTF-8 encoding for file writing

---

```python
def clear_cache() -> int:
    """Clear all cached data.

    Returns:
        Number of cache files deleted.
    """
    if not CACHE_DIR.exists():
        return 0

    count = 0
    for cache_file in CACHE_DIR.glob("*.json"):
        cache_file.unlink()
        count += 1

    return count
```

**Lines 137-151**: Cache clearing:
- Deletes all `.json` files in cache directory
- Returns count for user feedback

---

## Pipeline Nodes

### 6. Search Node (`nodes/search.py`)

```python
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
```

**Lines 1-16**: Imports and config:
- `httpx`: Modern async-capable HTTP client (used synchronously here)
- `DDGS`: DuckDuckGo search library
- Utility imports for caching and retry
- API endpoint constant

---

```python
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
```

**Lines 19-60**: Google Books API fetch:
- **Cache check first**: Returns cached data if available
- **Request function**:
  - 10-second timeout
  - `maxResults=3` but only uses first result
  - Extracts `volumeInfo` from first item
- **Retry wrapper**: Exponential backoff on rate limits
- **Cache on success**: Only caches non-empty results
- **Graceful failure**: Returns empty dict on any error

---

```python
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
```

**Lines 63-107**: DuckDuckGo search:
- **Query enhancement**: Appends `"book summary key ideas review"` for better results
- **Result transformation**: Maps DDG format (`body`, `href`) to our format (`snippet`, `url`)
- **Max 8 results**: Keeps API calls light
- Same caching and retry pattern as Google Books

---

```python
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
```

**Lines 110-157**: Main search node:
- **Input validation**: Returns error if no query
- **Sequential calls**: Google Books first, then DDG
- **Courtesy delay**: 0.5s between API calls
- **Smart query**: Uses Google Books title for DDG if available
- **Graceful degradation**: Only errors if BOTH sources fail

---

### 7. Fetch Node (`nodes/fetch.py`)

```python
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
```

**Lines 1-20**: Configuration:
- `RELEVANCE_SIGNALS`: Keywords that indicate book-related content
- `MIN_SNIPPET_LENGTH`: Skip very short snippets (likely noise)
- `MAX_FILTERED_RESULTS`: Limit context size for LLM

---

```python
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
```

**Lines 23-44**: Query parsing fallback:
- Used when Google Books returns no data
- `r"\s+by\s+"`: Matches " by " with flexible whitespace
- `maxsplit=1`: Only split on first occurrence
- Example: `"Atomic Habits by James Clear"` → `("Atomic Habits", "James Clear")`

---

```python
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
```

**Lines 47-71**: Relevance filtering:
- Checks if snippet contains any relevance signal OR the book title
- Case-insensitive matching
- Filters out irrelevant search results (e.g., Amazon listings)

---

```python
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
```

**Lines 74-107**: Step 1 - Metadata extraction:
- **Primary source**: Google Books API data
- **Fallback**: Parse from original query
- `authors` is a list in Google Books (e.g., `["James Clear"]`)
- Joins multiple authors with commas

---

```python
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
```

**Lines 109-125**: Step 2 - Filtering:
- Skips snippets under 30 characters
- Keeps only relevant snippets
- Stops at 6 results (avoids LLM context overflow)

---

```python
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
```

**Lines 127-151**: Step 3 - Content assembly:
- Starts with Google Books description (if available)
- Adds numbered web research snippets
- Format: `[1] Title\nSnippet text`
- Returns all extracted fields

**Example `cleaned_content`:**
```
Book Description:
The #1 New York Times bestseller. Over 4 million copies sold!...

Web Research:

[1] Atomic Habits Summary - Key Ideas
Small habits compound over time. The 1% improvement principle...

[2] James Clear's Atomic Habits Review
Four laws of behavior change: make it obvious, attractive...
```

---

### 8. Summarize Node (`nodes/summarize.py`)

```python
"""Summarize node - synthesizes book information into a summary using Groq LLM."""

import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

from book_summarizer.prompts import SUMMARIZE_PROMPT
from book_summarizer.state import BookState
from book_summarizer.utils import exponential_backoff_retry, is_rate_limit_error

# Load environment variables from .env
load_dotenv()
```

**Lines 1-13**: Setup:
- `load_dotenv()`: Loads `GROQ_API_KEY` from `.env` file
- `ChatGroq`: LangChain wrapper for Groq API

---

```python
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
```

**Lines 16-46**: Prompt preparation:
- Extracts all relevant fields with defaults
- Uses `.format()` to fill in the prompt template

---

```python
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
```

**Lines 48-73**: LLM invocation:
- **API key check**: Returns error dict if missing
- **Model config**:
  - `llama-3.3-70b-versatile`: Large, capable model
  - `temperature=0.3`: Low randomness for consistent output
- **Retry wrapper**: Same pattern as API calls
- **Error handling**: Returns error dict (not exception) for pipeline

---

```python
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
```

**Lines 76-115**: Debug test script:
- Run with `python -m book_summarizer.nodes.summarize`
- Manually chains all three nodes
- Displays progress and final result
- Useful for testing without the full graph

---

### 9. Format Node (`nodes/format.py`)

```python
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
```

**Full file (55 lines)**: Output formatting node:
- **Status**: LEGACY - Not used in compiled graph
- **Functionality moved to**: `main.py:print_summary_panel()`
- **Why moved**: Formatting is now handled by CLI layer for more control
- **Returns empty dict**: Would not modify state if used

---

## Package Configuration

### `__init__.py` (Package Root)

```python
"""Book Summarizer - A CLI tool for summarizing books using LangGraph and Groq."""

pass
```

Package marker with docstring. The `pass` is required for valid Python syntax.

---

### `__main__.py` (Module Entry Point)

```python
"""Allow running the package as a module: python -m book_summarizer."""

from book_summarizer.main import main

if __name__ == "__main__":
    main()
```

Enables `python -m book_summarizer` execution. Simply imports and calls `main()`.

---

### `nodes/__init__.py` (Node Exports)

```python
"""Node functions for the book summarizer LangGraph workflow."""

from book_summarizer.nodes.fetch import fetch_details
from book_summarizer.nodes.search import search_books
from book_summarizer.nodes.summarize import synthesize_summary

__all__ = ["search_books", "fetch_details", "synthesize_summary"]
```

Re-exports node functions for cleaner imports:
```python
from book_summarizer.nodes import search_books  # Instead of .nodes.search
```

---

### `pyproject.toml` (Project Configuration)

```toml
[project]
name = "book-summarizer"
version = "0.1.0"
description = "A CLI tool for summarizing books using LangGraph, Groq API, and Google Books"
readme = "README.md"
requires-python = ">=3.13"
dependencies = [
    "ddgs>=9.11.4",
    "httpx>=0.28.1",
    "jsonpatch>=1.33",
    "langchain-groq>=1.1.2",
    "langgraph>=1.1.3",
    "python-dotenv>=1.2.2",
    "rich>=14.3.3",
]

[project.scripts]
book-summarizer = "book_summarizer.main:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/book_summarizer"]
```

**Sections explained:**
- `[project]`: Package metadata
- `requires-python`: Python 3.13+ required
- `dependencies`: Runtime requirements
- `[project.scripts]`: CLI entry point (`book-summarizer` command)
- `[build-system]`: Uses Hatchling for building
- `[tool.hatch.build.targets.wheel]`: Specifies source directory

---

## How Everything Connects

### Execution Flow Summary

```
1. USER INVOCATION
   └── uv run python -m book_summarizer "Atomic Habits"
       └── __main__.py imports main() from main.py

2. CLI PARSING (main.py)
   └── main() parses args
       └── single_run_mode("Atomic Habits", save=False, verbose=False)
           └── Creates SessionState
           └── Calls run_summarizer()

3. PIPELINE EXECUTION (main.py → graph.py)
   └── run_summarizer() creates initial_state
       └── app.invoke(initial_state)  # Compiled LangGraph
           │
           ├── search_books(state)         # nodes/search.py
           │   ├── _fetch_google_books()   # → google_books_data
           │   └── _fetch_ddg_results()    # → ddg_results
           │
           ├── check_error_after_fetch()   # graph.py - routing
           │
           ├── fetch_details(state)        # nodes/fetch.py
           │   ├── Extract metadata        # → book_title, book_author, etc.
           │   ├── Filter DDG results      # → relevant snippets only
           │   └── Build cleaned_content   # → LLM-ready text
           │
           ├── check_error_after_summarize() # graph.py - routing
           │
           └── synthesize_summary(state)   # nodes/summarize.py
               └── ChatGroq.invoke()       # → summary

4. OUTPUT (main.py)
   └── print_summary_panel(final_state)
       └── Rich Panel with Markdown rendering
```

### State Transformation Table

| Stage | Input Fields | Output Fields |
|-------|--------------|---------------|
| **Initial** | `query` | - |
| **After search_books** | `query` | `google_books_data`, `ddg_results`, `error?` |
| **After fetch_details** | `google_books_data`, `ddg_results` | `book_title`, `book_author`, `book_description`, `book_categories`, `book_page_count`, `cleaned_content` |
| **After synthesize_summary** | `book_title`, `book_author`, `book_description`, `cleaned_content` | `summary`, `error?` |

### File Dependencies

```
main.py
├── imports from: graph.py (app), state.py (BookState), utils.py (clear_cache)
└── uses: Rich library for UI

graph.py
├── imports from: nodes/*.py (node functions), state.py (BookState)
└── uses: langgraph.graph (StateGraph, START, END)

nodes/search.py
├── imports from: state.py (BookState), utils.py (retry, cache functions)
└── uses: httpx, ddgs

nodes/fetch.py
├── imports from: state.py (BookState)
└── uses: re (regex)

nodes/summarize.py
├── imports from: prompts.py (SUMMARIZE_PROMPT), state.py (BookState), utils.py (retry)
└── uses: langchain_groq, dotenv

utils.py
└── uses: hashlib, json, time, pathlib
```

---

## Quick Reference

### Running the App

```bash
# Interactive mode
uv run python -m book_summarizer

# Single query
uv run python -m book_summarizer "Atomic Habits by James Clear"

# With options
uv run python -m book_summarizer "The 48 Laws of Power" --save --verbose

# Clear cache
uv run python -m book_summarizer --clear-cache
```

### Environment Setup

```bash
# .env file
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxx
```

### Key Design Decisions

1. **LangGraph over plain Python**: Provides visual pipeline, error routing, and future extensibility
2. **TypedDict over Pydantic**: Lighter weight, sufficient for this use case
3. **Rich over plain print**: Professional terminal UI with minimal code
4. **File-based caching over Redis**: Zero dependencies, works offline
5. **Graceful degradation**: Pipeline continues even if Google Books fails
6. **Formatting in CLI layer**: Separates data processing from presentation

---

*Generated for the Book Summarizer project - A CLI tool for AI-powered book summaries*
