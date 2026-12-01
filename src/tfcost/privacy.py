"""Redaction applied to every file the model reads and to everything the logs keep.

Public Terraform still leaks credentials now and then. Treat each repo as a customer's: the
model never needs a secret to price infrastructure, so secrets are replaced before the text
leaves the machine and before it is written to a log.
"""

import re

PATTERNS = [
    (re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY_ID]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
     "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    # name = "literal" where the name says it is a secret
    (re.compile(r'((?:secret|password|passwd|token|api_key|access_key|private_key)\w*\s*=\s*)"[^"$\n]{4,}"',
                re.I), r'\1"[REDACTED]"'),
]


def redact(text: str) -> str:
    for pattern, repl in PATTERNS:
        text = pattern.sub(repl, text)
    return text
