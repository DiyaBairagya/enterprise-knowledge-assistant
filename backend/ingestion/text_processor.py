
import re


def normalize_text(text: str) -> str:
    """Normalize whitespace while preserving paragraph boundaries."""

    if not isinstance(text, str):
        raise TypeError("Input text must be a string.")

    # Normalize Windows and Mac line endings.
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove unwanted control characters while preserving newlines and tabs.
    text = "".join(
        character
        for character in text
        if character == "\n"
        or character == "\t"
        or ord(character) >= 32
    )

    # Replace tabs with spaces.
    text = text.replace("\t", " ")

    # Remove extra spaces within each line.
    lines = [
        re.sub(r" {2,}", " ", line).strip()
        for line in text.split("\n")
    ]

    # Collapse excessive blank lines into a single paragraph break.
    text = "\n\n".join(
        "\n".join(lines[index:index + 1])
        for index in range(len(lines))
        if lines[index]
    )

    return text.strip()


def remove_duplicate_whitespace(text: str) -> str:
    """Collapse all consecutive whitespace into single spaces."""

    if not isinstance(text, str):
        raise TypeError("Input text must be a string.")

    return re.sub(r"\s+", " ", text).strip()


def clean_text(text: str) -> str:
    """Clean extracted text for downstream processing."""

    return normalize_text(text)
