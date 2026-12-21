const { test } = require("node:test");
const assert = require("node:assert/strict");
global.window = {};
require("../web/lessons.js");
require("../web/tutor.js");
const book = window.lessons,
  model = window.createTutor(book);
test("question bank has unique topics, hints, choices and valid answer indices", () => {
  assert.equal(book.length, 12);
  assert.equal(new Set(book.map((l) => l.topic)).size, book.length);
  for (const lesson of book) {
    assert.equal(lesson.questions.length, 3);
    assert.equal(lesson.hints.length, 3);
    for (const [q, options, answer, reason] of lesson.questions) {
      assert.ok(q && reason && options[answer]);
      assert.equal(new Set(options).size, options.length);
    }
  }
});
test("classify real prompts and decline unsupported topics", () => {
  const cases = [
    "What is acceleration?",
    "solve a linear equation",
    "describe a neutron",
    "explain inertia",
    "what is voltage",
    "frequency of waves",
    "quadratic roots",
    "differentiate",
    "odds of a coin toss",
    "polar covalent bonds",
    "molar mass",
    "pH of a base",
  ];
  cases.forEach((q, i) => assert.equal(model.classify(q), i, q));
  assert.equal(model.classify("Discuss medieval history"), -1);
  assert.equal(model.guidance("another example", 3, 4).index, 3);
});
test("solutions are computed and inputs never evaluated as code", () => {
  for (const [q, answer] of [
    ["2x+8=12", "x = 2"],
    ["-x-3=4", "x = -7"],
    ["speed 240 m in 12 s", "20 m/s"],
    ["current 12 V 3 ohms", "4 A"],
    ["force 3 kg 4 m/s²", "12 N"],
    ["moles 36 g 18 g/mol", "2 mol"],
    ["2 / 0", "undefined"],
    ["0x + 1 = 2", "no solution"],
  ]) {
    assert.ok(model.calculate(q).text.includes(answer), q);
  }
  assert.equal(model.calculate("alert(100)"), null);
});
test("unfinished work outranks a weak area and unattempted topics", () => {
  const weak = [
    { topic: "Algebra", subject: "Mathematics", score: 1, total: 3 },
  ];
  assert.equal(model.recommend(weak).index, 1);
  assert.equal(
    model.recommend(weak, [{ lesson: 4, due: "2026-02-01" }]).index,
    4,
  );
  assert.equal(
    model.recommend(weak, [{ lesson: 4, due: "2026-02-01", completed: 1 }])
      .index,
    1,
  );
});
require("../web/drills.js");
test("twelve extra practice generators return checked quantities and explanations", () => {
  const expected = [2, 1, 6, 4, 2, 4, 2, 4, 5, 4, 1, 10];
  for (let i = 0; i < book.length; i++) {
    const first = window.practiceDrill(i, () => 0);
    assert.equal(first.answer, expected[i], book[i].topic);
    for (let n = 0; n < 100; n++) {
      const drill = window.practiceDrill(i, () => n / 100);
      assert.ok(Number.isSafeInteger(drill.answer) && drill.answer > 0);
      assert.ok(drill.hint && drill.steps && drill.question);
    }
  }
  assert.throws(() => window.practiceDrill(12), RangeError);
});
