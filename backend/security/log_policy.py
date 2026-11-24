"""Keep document text out of the logs, whatever the log level.

PDF parsers log the tokens they read at DEBUG: with the root logger at DEBUG, pdfminer writes a bill's patient name,
address and account number into the server log (found by eval/privacy_logs.py on 2026-11-24). These loggers are
pinned to WARNING, so turning on DEBUG for our own code never turns on theirs.
"""

from __future__ import annotations

import logging

DOCUMENT_PARSER_LOGGERS = ("pdfminer", "pdfplumber", "pypdf")
QUIET_LEVEL = logging.WARNING


def apply() -> None:
    for name in DOCUMENT_PARSER_LOGGERS:
        logging.getLogger(name).setLevel(QUIET_LEVEL)
