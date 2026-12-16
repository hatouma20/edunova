"""Équations Word (OMML) vers LaTeX, pour les afficher dans une leçon.

Seules des formes connues sont produites (fractions, racines, exposants, indices, sommes, accents,
parenthèses, matrices…) : tout texte du document est échappé, rien d'exécutable ne passe. Une
équation trop grosse ou trop imbriquée est ignorée plutôt que tronquée.
"""

from xml.etree import ElementTree

M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
MAX_LATEX = 2000
MAX_DEPTH = 30

SYMBOLS = {
    "×": r"\times ",
    "÷": r"\div ",
    "±": r"\pm ",
    "∓": r"\mp ",
    "≤": r"\leq ",
    "≥": r"\geq ",
    "⩽": r"\leq ",
    "⩾": r"\geq ",
    "≠": r"\neq ",
    "≈": r"\approx ",
    "≡": r"\equiv ",
    "∼": r"\sim ",
    "∝": r"\propto ",
    "∞": r"\infty ",
    "∈": r"\in ",
    "∉": r"\notin ",
    "⊂": r"\subset ",
    "⊃": r"\supset ",
    "⊆": r"\subseteq ",
    "⊇": r"\supseteq ",
    "∪": r"\cup ",
    "∩": r"\cap ",
    "∅": r"\emptyset ",
    "∀": r"\forall ",
    "∃": r"\exists ",
    "∠": r"\angle ",
    "⊥": r"\perp ",
    "∥": r"\parallel ",
    "→": r"\to ",
    "←": r"\leftarrow ",
    "↔": r"\leftrightarrow ",
    "⇒": r"\Rightarrow ",
    "⇔": r"\Leftrightarrow ",
    "°": r"^{\circ}",
    "·": r"\cdot ",
    "⋅": r"\cdot ",
    "∘": r"\circ ",
    "…": r"\ldots ",
    "⋯": r"\cdots ",
    "∑": r"\sum ",
    "∏": r"\prod ",
    "∫": r"\int ",
    "′": "'",
    "″": "''",
    "−": "-",
    "∂": r"\partial ",
    "∇": r"\nabla ",
    "≅": r"\cong ",
    "△": r"\triangle ",
    "∴": r"\therefore ",
    "∵": r"\because ",
    "|": r"\vert ",
    "‖": r"\Vert ",
    "∣": r"\mid ",
    "√": r"\sqrt{}",
    "ℝ": r"\mathbb{R} ",
    "ℕ": r"\mathbb{N} ",
    "ℤ": r"\mathbb{Z} ",
    "ℚ": r"\mathbb{Q} ",
    "ℂ": r"\mathbb{C} ",
    "²": "^{2}",
    "³": "^{3}",
    "¹": "^{1}",
    "₀": "_{0}",
    "₁": "_{1}",
    "₂": "_{2}",
    "₃": "_{3}",
}
GREEK = {
    **{
        c: rf"\{name} "
        for c, name in zip(
            "αβγδεζηθικλμνξπρστυφχψω",
            "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma "
            "tau upsilon phi chi psi omega".split(),
            strict=True,
        )
    },
    **{
        c: rf"\{name} "
        for c, name in zip(
            "ΓΔΘΛΞΠΣΦΨΩ", "Gamma Delta Theta Lambda Xi Pi Sigma Phi Psi Omega".split(), strict=True
        )
    },
    "∆": r"\Delta ",
    "ϕ": r"\varphi ",
    "ϵ": r"\varepsilon ",
}
ESCAPED = {
    "\\": r"\backslash ",
    "{": r"\{",
    "}": r"\}",
    "#": r"\#",
    "%": r"\%",
    "&": r"\&",
    "_": r"\_",
    "~": r"\sim ",
    "^": r"\textasciicircum ",
    "$": "",
    "\n": " ",
    "\r": " ",
}
FUNCTIONS = {
    "sin",
    "cos",
    "tan",
    "cot",
    "sec",
    "csc",
    "log",
    "ln",
    "lg",
    "exp",
    "lim",
    "max",
    "min",
    "sup",
    "inf",
    "det",
    "gcd",
    "mod",
    "arcsin",
    "arccos",
    "arctan",
    "sinh",
    "cosh",
    "tanh",
}
NARY = {
    "∑": r"\sum",
    "∏": r"\prod",
    "∫": r"\int",
    "∬": r"\iint",
    "∭": r"\iiint",
    "∮": r"\oint",
    "⋃": r"\bigcup",
    "⋂": r"\bigcap",
    "∐": r"\coprod",
}
ACCENTS = {
    "̂": r"\widehat",
    "̃": r"\widetilde",
    "̌": r"\check",
    "̄": r"\overline",
    "̅": r"\overline",
    "¯": r"\overline",
    "⃗": r"\vec",
    "→": r"\vec",
    "̇": r"\dot",
    "˙": r"\dot",
    "̈": r"\ddot",
    "¨": r"\ddot",
    "̆": r"\breve",
    "´": r"\acute",
    "`": r"\grave",
    "^": r"\widehat",
    "~": r"\widetilde",
}
DELIMITERS = {
    "(": "(",
    ")": ")",
    "[": "[",
    "]": "]",
    "{": r"\{",
    "}": r"\}",
    "|": r"\vert",
    "‖": r"\Vert",
    "⟨": r"\langle",
    "⟩": r"\rangle",
    "〈": r"\langle",
    "〉": r"\rangle",
    "⌊": r"\lfloor",
    "⌋": r"\rfloor",
    "⌈": r"\lceil",
    "⌉": r"\rceil",
    "": ".",
}


class TooComplex(Exception):  # noqa: N818 - signal interne, pas une erreur de l'application
    pass


def text_latex(text: str, style: str = "", normal: bool = False) -> str:
    """Le texte d'une équation, échappé. Les lettres non latines passent en texte simple."""
    out, plain = "", ""

    def flush() -> str:
        nonlocal plain
        if not plain:
            return ""
        done, plain = rf"\text{{{plain}}}", ""
        return done

    for char in text:
        if char in SYMBOLS or char in GREEK:
            out += flush() + (SYMBOLS.get(char) or GREEK[char])
        elif char in ESCAPED:
            out += flush() + ESCAPED[char]
        elif char.isascii():
            out += flush() + char
        elif char.isalpha() or char.isspace():
            plain += char
        else:
            plain += char
    out += flush()
    if normal and out.strip():
        return rf"\text{{{text.replace('\\', '').replace('{', '').replace('}', '')}}}"
    if style == "p" and out.strip():
        return rf"\mathrm{{{out}}}"
    if style in ("b", "bi") and out.strip():
        return rf"\mathbf{{{out}}}"
    return out


def flag(properties: ElementTree.Element | None, tag: str, default: bool = False) -> bool:
    node = properties.find(f"{M}{tag}") if properties is not None else None
    if node is None:
        return default
    return node.get(f"{M}val", "1") not in ("0", "false", "off")


def prop(properties: ElementTree.Element | None, tag: str) -> str | None:
    node = properties.find(f"{M}{tag}") if properties is not None else None
    return node.get(f"{M}val") if node is not None else None


def child(node: ElementTree.Element, tag: str) -> ElementTree.Element:
    """Le fils d'une équation, ou un élément vide (un élément sans fils est « faux » en Python)."""
    found = node.find(f"{M}{tag}")
    return found if found is not None else ElementTree.Element(f"{M}{tag}")


def plain_text(node: ElementTree.Element) -> str:
    return "".join(t.text or "" for t in node.iter(f"{M}t")).strip()


def group(node: ElementTree.Element | None, depth: int) -> str:
    return "".join(convert(child, depth + 1) for child in node) if node is not None else ""


def convert(node: ElementTree.Element, depth: int = 0) -> str:  # noqa: C901, PLR0911, PLR0912
    if depth > MAX_DEPTH:
        raise TooComplex
    if not node.tag.startswith(M):
        return ""
    name = node.tag[len(M) :]
    if name.endswith("Pr"):
        return ""

    def part(tag: str) -> str:
        return group(node.find(f"{M}{tag}"), depth)

    if name == "r":
        properties = node.find(f"{M}rPr")
        text = "".join(t.text or "" for t in node.findall(f"{M}t"))
        return text_latex(text, prop(properties, "sty") or "", flag(properties, "nor"))
    if name == "f":
        kind = prop(node.find(f"{M}fPr"), "type")
        top, bottom = part("num"), part("den")
        if kind == "noBar":
            return rf"\genfrac{{}}{{}}{{0pt}}{{}}{{{top}}}{{{bottom}}}"
        if kind in ("lin", "skw"):
            return f"{{{top}}}/{{{bottom}}}"
        return rf"\frac{{{top}}}{{{bottom}}}"
    if name == "rad":
        index = part("deg")
        hidden = flag(node.find(f"{M}radPr"), "degHide") or not index.strip()
        return rf"\sqrt{{{part('e')}}}" if hidden else rf"\sqrt[{index}]{{{part('e')}}}"
    if name == "sSup":
        return f"{{{part('e')}}}^{{{part('sup')}}}"
    if name == "sSub":
        return f"{{{part('e')}}}_{{{part('sub')}}}"
    if name == "sSubSup":
        return f"{{{part('e')}}}_{{{part('sub')}}}^{{{part('sup')}}}"
    if name == "sPre":
        return f"{{}}_{{{part('sub')}}}^{{{part('sup')}}}{{{part('e')}}}"
    if name == "nary":
        properties = node.find(f"{M}naryPr")
        chosen = prop(properties, "chr")
        sign = NARY.get(chosen, r"\int") if chosen is not None else r"\int"
        lower = "" if flag(properties, "subHide") else part("sub")
        upper = "" if flag(properties, "supHide") else part("sup")
        return (
            sign
            + (f"_{{{lower}}}" if lower.strip() else "")
            + (f"^{{{upper}}}" if upper.strip() else "")
            + f"{{{part('e')}}}"
        )
    if name == "d":
        properties = node.find(f"{M}dPr")
        begin = prop(properties, "begChr")
        end = prop(properties, "endChr")
        separator = prop(properties, "sepChr")
        left = DELIMITERS.get("(" if begin is None else begin, ".")
        right = DELIMITERS.get(")" if end is None else end, ".")
        glue = {"|": r"\mid ", None: r"\mid "}.get(separator, text_latex(separator or ""))
        items = [group(item, depth) for item in node.findall(f"{M}e")]
        return rf"\left{left} {glue.join(items)} \right{right}"
    if name == "func":
        word = plain_text(child(node, "fName")).lower()
        label = rf"\{word} " if word in FUNCTIONS else rf"\operatorname{{{part('fName')}}} "
        return label + part("e")
    if name == "acc":
        properties = node.find(f"{M}accPr")
        chosen = prop(properties, "chr")
        command = ACCENTS.get("̂" if chosen is None else chosen, r"\widehat")
        return f"{command}{{{part('e')}}}"
    if name == "bar":
        below = prop(node.find(f"{M}barPr"), "pos") == "bot"
        return rf"\underline{{{part('e')}}}" if below else rf"\overline{{{part('e')}}}"
    if name == "groupChr":
        above = prop(node.find(f"{M}groupChrPr"), "pos") == "top"
        return rf"\overbrace{{{part('e')}}}" if above else rf"\underbrace{{{part('e')}}}"
    if name == "limLow":
        base = plain_text(child(node, "e")).lower()
        if base in FUNCTIONS:
            return rf"\{base}_{{{part('lim')}}}"
        return rf"\underset{{{part('lim')}}}{{{part('e')}}}"
    if name == "limUpp":
        return rf"\overset{{{part('lim')}}}{{{part('e')}}}"
    if name == "eqArr":
        rows = r" \\ ".join(group(row, depth) for row in node.findall(f"{M}e"))
        return rf"\begin{{aligned}} {rows} \end{{aligned}}"
    if name == "m":
        lines = [
            " & ".join(group(cell, depth) for cell in row.findall(f"{M}e"))
            for row in node.findall(f"{M}mr")
        ]
        return rf"\begin{{matrix}} {r' \\ '.join(lines)} \end{{matrix}}"
    return "".join(convert(child, depth + 1) for child in node)  # e, box, phant, oMath…


def to_latex(node: ElementTree.Element) -> str | None:
    """Le LaTeX d'une équation (`m:oMath`), ou rien si elle est vide, trop grosse ou imbriquée."""
    try:
        latex = convert(node)
    except (TooComplex, RecursionError):
        return None
    latex = " ".join(latex.split()).replace("|", r"\vert ")
    return latex if latex and len(latex) <= MAX_LATEX else None
