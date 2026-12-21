window.createTutor = function createTutor(book) {
  // A small, auditable multinomial Naive Bayes model. Fit it on curriculum terms.
  const tokenize = (text) =>
    text
      .toLowerCase()
      .replace(/[’']/g, "")
      .split(/[^a-z0-9²]+/)
      .filter(Boolean);
  const counts = book.map((lesson) => {
    const words = tokenize(
      [lesson.topic, lesson.topic, lesson.terms, lesson.terms].join(" "),
    );
    const freq = new Map();
    for (const w of words) freq.set(w, (freq.get(w) || 0) + 1);
    return { freq, size: words.length };
  });
  const vocab = new Set(counts.flatMap((c) => [...c.freq.keys()]));
  function classify(text) {
    const tokens = tokenize(text).filter((w) => vocab.has(w));
    if (!tokens.length) return -1;
    const scores = counts.map(({ freq, size }) =>
      tokens.reduce(
        (n, t) => n + Math.log(((freq.get(t) || 0) + 1) / (size + vocab.size)),
        0,
      ),
    );
    return scores.indexOf(Math.max(...scores));
  }

  const format = (n) => Number(n.toPrecision(9)).toString();
  function calculate(text) {
    const cleaned = text
      .trim()
      .toLowerCase()
      .replace(/−/g, "-")
      .replace(/[×·]/g, "*")
      .replace(/÷/g, "/")
      .replace(
        /^(?:please )?(?:solve|calculate|evaluate|what is|find x in|solve for x)\s*:?\s*/,
        "",
      )
      .replace(/[?!.]$/, "")
      .replace(/\s+/g, "");
    const linear = cleaned.match(
      /^([+-]?(?:\d+(?:\.\d+)?)?)\*?x([+-]\d+(?:\.\d+)?)?=([+-]?\d+(?:\.\d+)?)$/,
    );
    if (linear && !cleaned.startsWith("*") && cleaned.length < 75) {
      const a =
        linear[1] === "-" ? -1 : Number(linear[1].replace(/^\+$/, "") || 1);
      const b = Number(linear[2] || 0),
        c = Number(linear[3]);
      if (!a)
        return {
          index: 1,
          text:
            b === c
              ? "Both sides are equal for any x."
              : "The x term vanishes. The two constants differ, so there is no solution.",
        };
      return {
        index: 1,
        text: `x = ${format((c - b) / a)}\n\n1. Remove the constant on the left from both sides.\n${a}x = ${c} − (${b}) = ${format(c - b)}\n\n2. Divide both sides by ${a}.\nx = ${format(c - b)} ÷ (${a}) = ${format((c - b) / a)}\n\nCheck by substituting this value into the original equation. Decimals are rounded to nine significant digits.`,
      };
    }
    const pair = cleaned.match(/^(-?\d+(?:\.\d+)?)([+\-*/])(-?\d+(?:\.\d+)?)$/);
    if (pair && cleaned.length < 60) {
      const a = Number(pair[1]),
        b = Number(pair[3]),
        op = pair[2];
      if (op === "/" && b === 0)
        return {
          index: 1,
          text: "Division by zero is undefined. There is no unique quotient.",
        };
      const n = { "+": a + b, "-": a - b, "*": a * b, "/": a / b }[op];
      return {
        index: 1,
        text: `${a} ${op} ${b} = ${format(n)}\nRounded to nine significant digits where needed.`,
      };
    }
    const physics = text
      .toLowerCase()
      .match(
        /^(?:find |calculate |what is (?:the )?)?(speed|force|current|moles)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(m|kg|v|g)\s*(?:,|and|in|over|at|with|\/|×|x)?\s*(\d+(?:\.\d+)?)\s*(s|m\/s²|m\/s2|ohms?|ω|g\/mol)\s*[?!.]?$/,
      );
    if (!physics || text.length > 120) return null;
    const [, key, av, unit1, bv, unit2] = physics;
    const [index, units, formula, unit] = {
      speed: [0, /^m s$/, "speed = distance ÷ time", "m/s"],
      force: [3, /^kg m\/s[2²]$/, "net force = mass × acceleration", "N"],
      current: [4, /^v (ohms?|ω)$/, "current = voltage ÷ resistance", "A"],
      moles: [10, /^g g\/mol$/, "amount = mass ÷ molar mass", "mol"],
    }[key];
    if (!units.test(`${unit1} ${unit2}`)) return null;
    const multiply = key === "force";
    if (!Number(bv) && !multiply)
      return {
        index,
        text: "The denominator must be greater than zero in this example.",
      };
    const result = multiply ? Number(av) * Number(bv) : Number(av) / Number(bv);
    return {
      index,
      text: `${formula}\n\nSubstitute ${av} ${unit1} and ${bv} ${unit2}.\n${av} ${multiply ? "×" : "÷"} ${bv} = ${format(result)} ${unit}.`,
    };
  }

  function guidance(text, previous, recommended) {
    const item = book[previous];
    const review = item?.questions.findIndex((q) => text.includes(q[0]));
    if (review >= 0) {
      const [question, options, answer, why] = item.questions[review];
      return {
        index: previous,
        source: "Worked review · " + item.topic,
        text: [
          item.note,
          question,
          item.hints[review],
          why,
          "Answer · " + options[answer],
          "Check your understanding. Can you explain why a different option would fail?",
        ].join("\n\n"),
      };
    }
    const solved = calculate(text);
    if (solved) return { ...solved, source: "Worked calculation" };
    let index = classify(text);
    const follow =
      /\b(again|it|this|that|example|why|another|simpler|easier|more|explain|help|how|further)\b/i.test(
        text,
      );
    const plan =
      /\b(weak|weakness|revise|revision|recommend|plan|practice|practise|quiz|test)\b/i.test(
        text,
      );
    if (index < 0 && plan) index = recommended;
    if (index < 0 && follow && tokenize(text).length <= 5) index = previous;
    if (index < 0 || !book[index])
      return {
        index: -1,
        source: "Study guide",
        text: "I could not match that to a class topic. Try “What is acceleration?”, “Solve 4x + 7 = 31” or “Current 12 V 3 ohms”. For open questions, choose a language model in Tutor mode.",
      };
    const l = book[index];
    let reply = l.note + "\n\nWorked example\n" + l.example;
    if (plan)
      reply = `Start with ${l.topic.toLowerCase()}.\n\nToday · ${l.note}\n\nTry the three practice questions without looking at your notes. Review each missed step.\n\nTomorrow · Explain this example in your own words.\n${l.example}\n\nIn three days · Retry the topic and compare your scores.`;
    else if (
      follow &&
      previous === index &&
      /\b(example|another|why|more|again|simpler|easier)\b/i.test(text)
    ) {
      const q = l.questions[0];
      reply = `Try it in smaller steps.\n\n${q[0]}\n${l.hints[0]}\n\n${q[3]}\nSo the answer is ${q[1][q[2]]}.`;
    }
    return { index, text: reply, source: "Class notes · " + l.topic };
  }

  // Keep recent work, current gaps and completed assignments distinct.
  function recommend(rows, assignments = []) {
    const upcoming = assignments
      .filter((a) => !a.completed && book[a.lesson])
      .sort((a, b) => a.due.localeCompare(b.due));
    if (upcoming.length)
      return { index: upcoming[0].lesson, reason: "Your next assignment" };
    const scores = book.map((l, i) => {
      const attempts = rows
        .filter(
          (r) => r.subject === l.subject && r.topic === l.topic && r.total > 0,
        )
        .slice(0, 3);
      const possible = attempts.reduce((n, r) => n + r.total, 0);
      return {
        i,
        score: possible
          ? attempts.reduce((n, r) => n + r.score, 0) / possible
          : null,
      };
    });
    const low = scores
      .filter((x) => x.score !== null)
      .sort((a, b) => a.score - b.score)[0];
    if (low && low.score < 0.75)
      return { index: low.i, reason: "Review your lowest recent score" };
    const unseen = scores.find((x) => x.score === null);
    return {
      index: unseen?.i ?? low?.i ?? 0,
      reason: unseen ? "Try a new topic" : "Practise your least secure topic",
    };
  }
  return { classify, calculate, guidance, recommend };
};
