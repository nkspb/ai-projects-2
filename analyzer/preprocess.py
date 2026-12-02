"""Cut a long CI log to the parts that explain the failure."""
import re

SIGNAL = re.compile(
    r"error|fail|exception|killed|exit code [1-9]|timed out|timeout|"
    r"denied|refused|unauthorized|no space left|could not|cannot",
    re.IGNORECASE,
)

WARNING = re.compile(r"^\s*(\[WARNING\]|npw WARN)")

ANSI = re.compile(r"\x1b\[[0-9;]*m")

def clean(log_text):
    return [ANSI.sub("", line).rstrip() for line in log_text.splitlines()]

def find_signal_lines(lines):
    return [
        i for i, line in enumerate(lines)
        if SIGNAL.search(line) and not WARNING.search(line)
    ]