"""Assemble all report content blocks in final order."""
from pathlib import Path
import textwrap

from report_blocks import Blocks
from content_ch12 import add_ch12
from content_ch34 import add_ch34
from content_ch5 import add_ch5
from content_ch67 import add_ch67

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
CODE_WRAP = 96


def _prepare_code(text, width=CODE_WRAP):
    out = []
    for line in text.splitlines():
        if len(line) <= width:
            out.append(line.rstrip())
        else:
            # wrap long lines with a visible continuation indent
            first = True
            for piece in textwrap.wrap(line, width=width, subsequent_indent="        ",
                                       break_long_words=True, break_on_hyphens=False,
                                       drop_whitespace=False):
                out.append(piece.rstrip())
                first = False
    return "\n".join(out)


def build_content():
    b = Blocks()
    add_ch12(b)
    add_ch34(b)
    add_ch5(b)
    add_ch67(b)

    # Appendix B: selected full C sources, reproduced from the submitted files
    sources = [
        ("c/p3_producer_consumer.c", "Listing B.1  Complete source of c/p3_producer_consumer.c (POSIX threads and semaphores)"),
    ]
    for rel, caption in sources:
        raw = (PROJECT / rel).read_text(encoding="utf-8").rstrip()
        b.code(_prepare_code(raw, CODE_WRAP), caption)

    # Normalise every code block so both builders get identical, wrap-safe lines.
    for item in b.items:
        if item["type"] == "code":
            item["text"] = _prepare_code(item["text"], CODE_WRAP)
        elif item["type"] == "p":
            item["text"] = item["text"].replace("[[SPLIT]]", " ")
    return b.items


if __name__ == "__main__":
    items = build_content()
    from collections import Counter
    print(Counter(i["type"] for i in items))
    print("H1:")
    for i in items:
        if i["type"] == "h1":
            print("  ", i["key"], "|", i["label"], "|", i["title"])
    print("H2 count:", sum(1 for i in items if i["type"] == "h2"))
    long = []
    for i in items:
        if i["type"] == "code":
            mx = max(len(l) for l in i["text"].splitlines())
            if mx > CODE_WRAP:
                long.append(mx)
    print("max code line after wrap:", max(len(l) for i in items if i["type"] == "code" for l in i["text"].splitlines()))
