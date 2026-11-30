"""Build the companion notebook from the Markdown lesson without executing it.

Each main section starts a new cell. SVG attachments keep the figures available
when the notebook is downloaded without the course's figure directory.
"""
from pathlib import Path
import base64
import re

import nbformat


ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "constrained_optimization_adjoint_methods.md"
TARGET = ROOT / "adjoint-methods-worked-examples.ipynb"
text = PAGE.read_text().replace(
    "A [notebook version](adjoint-methods-worked-examples.ipynb) includes the verification code and embeds all diagrams.",
    "The [course page](constrained_optimization_adjoint_methods.md) contains the same worked examples.",
)
parts = re.split(r"^```python\n(.*?)^```\s*$", text, flags=re.M | re.S)
assert len(parts) == 3, "Expected one verification code block"
cells = []
for section in re.split(r"(?=^## \d+\.)", parts[0], flags=re.M):
    if not section.strip():
        continue
    attachments = {}

    def attach(match):
        alt, name = match.groups()
        svg = (ROOT / "figs" / name).read_bytes()
        attachments[name] = {"image/svg+xml": base64.b64encode(svg).decode("ascii")}
        return f"![{alt}](attachment:{name})"

    section = re.sub(r"!\[([^\]]*)\]\(figs/([^)]*\.svg)\)", attach, section)
    cell = nbformat.v4.new_markdown_cell(section.strip(), id=f"adjoint-section-{len(cells):02}")
    if attachments:
        cell["attachments"] = attachments
    cells.append(cell)
cells.append(nbformat.v4.new_code_cell(parts[1].strip(), id="adjoint-verification"))
assert not parts[2].strip()
notebook = nbformat.v4.new_notebook(cells=cells, metadata={
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "file_extension": ".py"},
})
nbformat.validate(notebook)
nbformat.write(notebook, TARGET)
print(f"Notebook cells: {len(cells)}")
print(f"Embedded diagrams: {sum(len(c.get('attachments', {})) for c in cells)}")
