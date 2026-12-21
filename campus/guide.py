"""Transparent topic selection, worked calculations and generated practice."""

import re
from collections import Counter
from fractions import Fraction
from math import log
from random import randint

from studio import BOOK


def words(text):
    return re.findall(r"[a-z0-9]+", text.casefold())


COUNTS = [Counter(words(l["topic"] + " " + l["terms"])) for l in BOOK]
VOCAB = set().union(*COUNTS)


def match(text):
    known = [w for w in words(text) if w in VOCAB]
    if not known:
        return None

    def score(index):
        freq = COUNTS[index]
        return sum(
            log((freq[w] + 1) / (sum(freq.values()) + len(VOCAB))) for w in known
        )

    return max(range(len(BOOK)), key=score)


def fmt(x):
    return str(x) if x.denominator == 1 else f"{x}  (≈ {float(x):.8g})"


def calculate(text):
    q = (
        text.casefold()
        .strip()
        .rstrip("?!")
        .replace("−", "-")
        .replace("×", "*")
        .replace("÷", "/")
    )
    q = re.sub(
        r"^(?:please )?(?:solve for x|solve|calculate|what is|evaluate|find)\s*:?\s*",
        "",
        q,
    )
    if len(q) > 120:
        return None
    number = r"\d{1,12}(?:\.\d{1,9})?"
    if re.search(r"\d\s+\d", q) is None:
        raw = q.replace(" ", "")
        equation = re.fullmatch(
            rf"([+-]?(?:{number})?)x([+-]{number})?=([+-]?{number})", raw
        )
        if equation:
            a, b, c = equation.groups()
            a = Fraction({"": "1", "+": "1", "-": "-1"}.get(a, a))
            b, c = Fraction(b or 0), Fraction(c)
            if not a:
                return (
                    "All values of x work."
                    if b == c
                    else "No solution. The constants differ."
                )
            x = (c - b) / a
            return f"x = {fmt(x)}\n\nSubtract {b} from both sides.\n{a}x = {c} − ({b}) = {c - b}\n\nDivide by {a}.\nx = ({c - b}) ÷ ({a}) = {fmt(x)}\n\nCheck · {a} × ({x}) + ({b}) = {c}"
        simple = re.fullmatch(rf"([+-]?{number})([+*/-])([+-]?{number})", raw)
        if simple:
            a, op, b = simple.groups()
            a, b = Fraction(a), Fraction(b)
            if op == "/" and not b:
                return "Division by zero is undefined."
            n = {
                "+": lambda: a + b,
                "-": lambda: a - b,
                "*": lambda: a * b,
                "/": lambda: a / b,
            }[op]()
            return f"{a} {op} {b} = {fmt(n)}"
    for name, u, v, unit, formula in (
        ("speed", "m", "s", "m/s", "distance ÷ time"),
        ("force", "kg", r"m/s[²2]", "N", "mass × acceleration"),
        ("current", "v", r"(?:ohms?|ω)", "A", "voltage ÷ resistance"),
        ("moles", "g", "g/mol", "mol", "mass ÷ molar mass"),
    ):
        result = re.fullmatch(
            rf"{name}\s*[:=]?\s*({number})\s*{u}\s*(?:in|and|over|at|,|\*)?\s*({number})\s*{v}",
            q,
        )
        if not result:
            continue
        a, b = map(Fraction, result.groups())
        if name != "force" and not b:
            return "The denominator must be positive."
        n = a * b if name == "force" else a / b
        return f"{name.title()} = {formula}\n\n{a} {'×' if name == 'force' else '÷'} {b} = {fmt(n)} {unit}"
    return None


def explain(question, index, suggested):
    solved = calculate(question)
    if solved:
        return "Worked calculation", solved
    if set(words(question)) & {"revise", "revision", "weakness", "plan"}:
        l = BOOK[suggested]
        return (
            "Study plan",
            f"Start with {l['topic']}.\n\nToday · {l['note']}\n\nTomorrow · Explain this example from memory.\n{l['example']}\n\nIn three days · Retry the quiz and compare your score.",
        )
    found = match(question)
    if found is None:
        if not set(words(question)) & {
            "another",
            "example",
            "simpler",
            "again",
            "it",
            "why",
            "this",
            "help",
        }:
            return (
                "Study guide",
                "I could not match a lesson. Try “What is acceleration?”, “Solve 4x + 7 = 31” or switch to Device AI for open questions.",
            )
        found = index
    l = BOOK[found]
    if set(words(question)) & {"simpler", "another", "again"}:
        q, options, correct, why = l["questions"][0]
        return l[
            "topic"
        ], f"{q}\n\nHint · {l['hints'][0]}\n\n{why}\nAnswer · {options[correct]}"
    return l["topic"], l["note"] + "\n\nWorked example\n" + l["example"]


def drill(i):
    a, b, c = randint(2, 9), randint(2, 12), randint(1, 5)
    return [
        (
            f"An object travels {a * b} m in {b} s. Average speed in m/s?",
            a,
            f"{a * b} ÷ {b}",
        ),
        (f"Solve {a}x + {b} = {a * c + b}.", c, f"({a * c + b} − {b}) ÷ {a}"),
        (
            f"Carbon has atomic number 6. How many neutrons are in carbon-{c + 10}?",
            c + 4,
            f"{c + 10} − 6",
        ),
        (
            f"Find the net force in newtons for {a} kg accelerating at {b} m/s².",
            a * b,
            f"{a} × {b}",
        ),
        (
            f"Find the current in amperes through {b} Ω at {a * b} V.",
            a,
            f"{a * b} ÷ {b}",
        ),
        (f"Wave speed in m/s for {a} Hz and wavelength {b} m?", a * b, f"{a} × {b}"),
        (
            f"Smaller root of x² − {2 * a + b}x + {a * (a + b)} = 0?",
            a,
            f"(x − {a})(x − {a + b}) = 0, smaller root",
        ),
        (f"Find f′({b}) for f(x) = {a}x² + {c}.", 2 * a * b, f"2 × {a} × {b}"),
        (
            f"Of 20 counters, {a} are red. What is the chance of red as a percentage?",
            5 * a,
            f"100 × {a} ÷ 20",
        ),
        (f"How many O–H single bonds in {b} water molecules?", 2 * b, f"2 × {b}"),
        (f"How many moles in {b * 18} g of water at 18 g/mol?", b, f"{b * 18} ÷ 18"),
        (
            f"pH drops from 7 to {7 - c}. By what factor does hydrogen ion activity rise?",
            10**c,
            f"10^{c}",
        ),
    ][i]
