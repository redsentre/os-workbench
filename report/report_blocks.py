"""Typed content blocks shared by the PDF and DOCX report builders."""


class Blocks:
    def __init__(self):
        self.items = []

    def h1(self, key, label, title, lede=None):
        self.items.append({"type": "h1", "key": key, "label": label, "title": title, "lede": lede})

    def h2(self, key, title):
        self.items.append({"type": "h2", "key": key, "title": title})

    def p(self, text, cls=""):
        self.items.append({"type": "p", "text": text, "cls": cls})

    def bullets(self, items):
        self.items.append({"type": "bullets", "items": items})

    def numbered(self, items):
        self.items.append({"type": "numbered", "items": items})

    def table(self, caption, headers, rows, widths=None, left_cols=None, small=False):
        self.items.append({
            "type": "table", "caption": caption, "headers": headers, "rows": rows,
            "widths": widths, "left_cols": left_cols, "small": small,
        })

    def figure(self, path, caption, width=470, max_h=None):
        self.items.append({"type": "figure", "path": path, "caption": caption, "width": width, "max_h": max_h})

    def code(self, text, caption=None):
        self.items.append({"type": "code", "text": text.strip("\n"), "caption": caption})

    def callout(self, title, text):
        self.items.append({"type": "callout", "title": title, "text": text})

    def pagebreak(self):
        self.items.append({"type": "pagebreak"})
