"""Cut a long CI log to the parts that explain the failure."""
import re

# Create a compiled re.Pattern object (for ease of use)
SIGNAL = re.compile(
    r"error|fail|exception|killed|exit code [1-9]|timed out|timeout|"
    r"denied|refused|unauthorized|no space left|could not|cannot",
    re.IGNORECASE,
)

WARNING = re.compile(r"^\s*(\[WARNING\]|npw WARN)")

ANSI = re.compile(r"\x1b\[[0-9;]*m")

def clean(log_text):
    """ 
    Goes over each line in a log file, checks for ANSI patterns in it and removes them
    """
    return [ANSI.sub("", line).rstrip() for line in log_text.splitlines()]

def find_signal_lines(lines):
    """
    Returns line numbers where relevant messages are
    """
    return [
        i for i, line in enumerate(lines)
        if SIGNAL.search(line) and not WARNING.search(line)
    ]

def build_ranges(signal_lines, total, context, tail):
    """
    Turn signal line numbers into merged (start, end) windows.
    total - the total number of lines in the log, so slices never go out of bound
    context - how many lines before and after each signal line to include
    tail - how many lines at the very end of the file to include
    """

    # For example, we want to keep 2 lines of context around a signal line 5,
    # and there are 100 lines in a log file
    # Here is will be (max (0,5-2), min (100, 5 + 2 + 1)) -> (3,8) so lines 3 through 7 are included
    ranges = [(max(0, i - context), min(total, i + context + 1)) for i in signal_lines]
    # We append an additional tuple with a range for the last lines
    ranges.append((max(0, total - tail), total))
    # In case tuples overlap in a ranges list comprehension, we sort them for the merger to process later
    # It first sorts on the first number, and if first numbers match, on the second
    # This way the merging loop processes ranges in log order
    ranges.sort()

    merged = [ranges[0]]

    for start, end in ranges[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged