import re


def on_page_content(html, **kwargs):
    counts = {"table": 0, "pre": 0}

    def wrap(match):
        tag = match.group(1)
        counts[tag] += 1
        label = "table" if tag == "table" else "code block"
        return (
            f'<div class="scroll-region" role="group" tabindex="0" '
            f'aria-label="Scrollable {label} {counts[tag]}">{match.group(0)}</div>'
        )

    return re.sub(r"<(table|pre)\b[^>]*>.*?</\1>", wrap, html, flags=re.S)
