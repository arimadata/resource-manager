# /// script
# requires-python = ">=3.11"
# dependencies = ["pydantic>=2", "rich"]
# ///
from __future__ import annotations

from common import Generator, update_docs

GENERATORS: list[Generator] = []


if __name__ == "__main__":
    update_docs(GENERATORS)
