# /// script
# requires-python = ">=3.11"
# dependencies = ["pydantic>=2", "rich"]
# ///
from __future__ import annotations

import sys

from common import check, docs_rules, report
from update import GENERATORS

RULES = [*docs_rules(GENERATORS)]


if __name__ == "__main__":
    sys.exit(report(check(RULES)))
