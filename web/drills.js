// Worked numerical drills are separate from the finite, graded classroom quizzes.
window.practiceDrill = function practiceDrill(index, random = Math.random) {
  const pick = (low, high) => low + Math.floor(random() * (high - low + 1));
  const a = pick(2, 9),
    b = pick(2, 12),
    c = pick(1, 18);
  const make = (question, answer, hint, steps) => ({
    question,
    answer,
    hint,
    steps,
  });
  switch (index) {
    case 0:
      return make(
        `A cyclist travels ${a * b} metres in ${b} seconds. Find the average speed in m/s.`,
        a,
        "Divide total distance by elapsed time.",
        `${a * b} m ÷ ${b} s = ${a} m/s.`,
      );
    case 1:
      return make(
        `Find x if ${a}x + ${b} = ${a * c + b}.`,
        c,
        "Undo the addition first.",
        `Subtract ${b} on both sides. Then ${a}x = ${a * c}. Divide by ${a} for x = ${c}.`,
      );
    case 2: {
      const isotopes = [
        [6, 12],
        [6, 13],
        [7, 14],
        [8, 16],
        [8, 18],
        [11, 23],
        [17, 35],
        [17, 37],
        [26, 56],
        [29, 63],
        [92, 238],
      ];
      const [z, m] = isotopes[pick(0, isotopes.length - 1)];
      return make(
        `A nucleus has mass number ${m} and atomic number ${z}. How many neutrons does it have?`,
        m - z,
        "Mass number counts protons and neutrons.",
        `There are ${z} protons. That leaves ${m} − ${z} = ${m - z} neutrons.`,
      );
    }
    case 3:
      return make(
        `A ${a} kg cart accelerates at ${b} m/s². Find the net force in newtons.`,
        a * b,
        "Multiply mass by acceleration.",
        `F = ma = ${a} × ${b} = ${a * b} N.`,
      );
    case 4:
      return make(
        `The potential difference across a ${b} Ω resistor is ${a * b} V. Find the current in amperes.`,
        a,
        "Rearrange V = IR for I.",
        `I = V ÷ R = ${a * b} ÷ ${b} = ${a} A.`,
      );
    case 5:
      return make(
        `A wave has frequency ${a} Hz and wavelength ${b} m. What is its speed in m/s?`,
        a * b,
        "Multiply cycles per second by the length of a cycle.",
        `v = fλ = ${a} × ${b} = ${a * b} m/s.`,
      );
    case 6:
      return make(
        `Find the smaller root of x² − ${2 * a + b}x + ${a * (a + b)} = 0.`,
        a,
        `Find two numbers whose sum is ${2 * a + b} and product is ${a * (a + b)}.`,
        `Factor as (x − ${a})(x − ${a + b}) = 0. The roots are ${a} and ${a + b}, so ${a} is smaller.`,
      );
    case 7:
      return make(
        `For f(x) = ${a}x² + ${b}, find f′(${c}).`,
        2 * a * c,
        "Differentiate, then substitute the point.",
        `The constant drops out. f′(x) = ${2 * a}x, so f′(${c}) = ${2 * a * c}.`,
      );
    case 8:
      return make(
        `A bag holds ${c} red and ${20 - c} blue counters. What percentage chance is there of drawing red at random?`,
        c * 5,
        "Count all counters first, then express the red fraction as a percentage.",
        `${c} of the 20 counters are red. ${c} ÷ 20 × 100 = ${c * 5}%.`,
      );
    case 9:
      return make(
        `How many shared electron pairs are in the O–H bonds of ${c + 1} water molecules?`,
        (c + 1) * 2,
        "Each water molecule has two single O–H bonds.",
        `Each single bond has one shared pair. ${c + 1} molecules × 2 bonds = ${(c + 1) * 2} shared pairs.`,
      );
    case 10:
      return make(
        `Use a molar mass of 18 g/mol. How many moles are in ${c * 18} g of water?`,
        c,
        "Divide mass by molar mass.",
        `n = m ÷ M = ${c * 18} ÷ 18 = ${c} mol.`,
      );
    case 11: {
      const start = pick(6, 12),
        change = pick(1, 5);
      return make(
        `The pH drops from ${start} to ${start - change}. By what factor does hydrogen ion activity increase?`,
        10 ** change,
        "A drop of one pH unit means a tenfold increase.",
        `A drop of ${change} units gives 10^${change} = ${10 ** change}.`,
      );
    }
    default:
      throw RangeError("Unknown practice topic");
  }
};
