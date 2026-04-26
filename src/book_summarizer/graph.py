"""LangGraph StateGraph wiring for the book summarizer workflow."""

from typing import Literal

from langgraph.graph import END, START, StateGraph

from book_summarizer.nodes.fetch import fetch_details
from book_summarizer.nodes.search import search_books
from book_summarizer.nodes.summarize import synthesize_summary
from book_summarizer.state import BookState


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

    # Add processing nodes only (no output nodes)
    graph.add_node("search_books", search_books)
    graph.add_node("fetch_details", fetch_details)
    graph.add_node("synthesize_summary", synthesize_summary)

    # Add edges for the main flow
    graph.add_edge(START, "search_books")
    graph.add_edge("search_books", "fetch_details")

    # Add conditional edge after fetch_details
    graph.add_conditional_edges(
        "fetch_details",
        check_error_after_fetch,
        {
            "end": END,
            "synthesize_summary": "synthesize_summary",
        },
    )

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


# Build and compile the graph
graph = build_graph()
app = graph.compile()
