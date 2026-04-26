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
