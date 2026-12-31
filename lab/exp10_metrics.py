"""Experiment 10: measure the themis package.

Run from the repository root:  python lab/exp10_metrics.py
"""

import ast
import io
import keyword
import math
import textwrap
import tokenize
from collections import Counter
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "themis"
CLOSING = {")", "]", "}"}
LAYOUT = {tokenize.NEWLINE, tokenize.NL, tokenize.INDENT, tokenize.DEDENT,
          tokenize.COMMENT, tokenize.ENDMARKER, tokenize.ENCODING}
VALUES = {"True", "False", "None"}


def functions(tree):
    return [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]


def without_docstrings(source):
    """Blank out docstrings so that they are not counted as code."""
    lines = source.splitlines()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and \
                ast.get_docstring(node, clean=False) is not None:
            doc = node.body[0]
            for i in range(doc.lineno - 1, doc.end_lineno):
                lines[i] = ""
    return "\n".join(lines) + "\n"


def lines_of_code(source):
    code = (line.strip() for line in without_docstrings(source).splitlines())
    return sum(1 for line in code if line and not line.startswith("#"))


def own_nodes(function):
    """Every node of a function, leaving out functions defined inside it."""
    stack = list(function.body)
    while stack:
        node = stack.pop()
        if not isinstance(node, ast.FunctionDef):
            yield node
            stack.extend(ast.iter_child_nodes(node))


def cyclomatic(function):
    """Decisions + 1, using McCabe's rule that each extra and/or adds one."""
    decisions = 0
    for node in own_nodes(function):
        if isinstance(node, (ast.If, ast.For, ast.While, ast.IfExp, ast.ExceptHandler)):
            decisions += 1
        elif isinstance(node, ast.BoolOp):
            decisions += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            decisions += 1 + len(node.ifs)
    return decisions + 1


def halstead_counts(source):
    """Operators: keywords and symbols, a bracket pair counts once.
    Operands: names, numbers, strings, True, False and None."""
    operators, operands = Counter(), Counter()
    code = without_docstrings(source)
    for token in tokenize.generate_tokens(io.StringIO(code).readline):
        text = token.string
        if token.type in LAYOUT or text in CLOSING:
            continue
        is_keyword = keyword.iskeyword(text) and text not in VALUES
        if token.type == tokenize.OP or is_keyword:
            operators[text] += 1
        else:
            operands[text] += 1
    return operators, operands


def halstead(source):
    operators, operands = halstead_counts(source)
    n1, n2 = len(operators), len(operands)
    N1, N2 = sum(operators.values()), sum(operands.values())
    volume = (N1 + N2) * math.log2(n1 + n2)
    difficulty = n1 / 2 * N2 / n2
    return {"n1": n1, "n2": n2, "N1": N1, "N2": N2, "vocabulary": n1 + n2,
            "length": N1 + N2, "volume": volume, "difficulty": difficulty,
            "effort": difficulty * volume, "time_s": difficulty * volume / 18,
            "bugs": volume / 3000}


def main():
    sources = {p.name: p.read_text() for p in sorted(PACKAGE.glob("*.py"))}
    total, all_functions = 0, []
    print(f"{'Module':<16}{'LOC':>5}{'Functions':>11}{'Highest V(G)':>14}")
    for name, source in sources.items():
        found = functions(ast.parse(source))
        all_functions += [(cyclomatic(f), f"{name}:{f.name}") for f in found]
        highest = max((cyclomatic(f) for f in found), default=0)
        total += lines_of_code(source)
        print(f"{name:<16}{lines_of_code(source):>5}{len(found):>11}{highest or '-':>14}")
    average = sum(v for v, _ in all_functions) / len(all_functions)
    print(f"{'Total':<16}{total:>5}{len(all_functions):>11}   average V(G) {average:.2f}")

    print("\nMost complex functions")
    for value, name in sorted(all_functions, key=lambda x: (-x[0], x[1]))[:5]:
        print(f"  {value:>2}  {name}")

    source = sources["router.py"]
    function = next(f for f in functions(ast.parse(source)) if f.name == "expected_cost")
    text = textwrap.dedent(ast.get_source_segment(source, function, padded=True))
    operators, operands = halstead_counts(text)
    print("\nHalstead: Router.expected_cost")
    print("  operators:", dict(operators))
    print("  operands: ", dict(operands))
    for key, value in halstead(text).items():
        print(f"  {key:<11}{value:>9.2f}" if isinstance(value, float)
              else f"  {key:<11}{value:>9}")


if __name__ == "__main__":
    main()
