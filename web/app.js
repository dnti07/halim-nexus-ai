const $ = (selector) => document.querySelector(selector);
const escapeText = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const token = $("meta[name=desk]").content;
const local = !token.startsWith("__");
let toastTimer;
function notice(text) {
  clearTimeout(toastTimer);
  $("#notice").textContent = text;
  toastTimer = setTimeout(() => ($("#notice").textContent = ""), 5100);
}
async function request(input) {
  const r = await fetch("/api", {
    method: "POST",
    headers: { "X-Desk-Token": token, "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const reply = await r.json();
  if (!r.ok) throw new Error(reply.error || "Could not save. Try again.");
  return reply;
}
const main = $("main");
const book = window.lessons;
const dayAt = (offset = 0) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
};
function examples() {
  return {
    students: [
      { id: 1, name: "Noor Ali", grade: "10", section: "A" },
      { id: 2, name: "Kabir Roy", grade: "10", section: "A" },
    ],
    results: [7, 9, 8, 5, 7, 6, 4].map((score, i) => ({
      id: 1,
      score,
      total: 10,
      subject: book[i % 3].subject,
      topic: book[i % 3].topic,
      day: dayAt(-i - 1),
    })),
    attendance: ["Present", "Present", "Excused", "Present"].map(
      (status, i) => ({ id: 1, day: dayAt(-i - 1), status }),
    ),
  };
}
let sample = examples(),
  demo = !local,
  data = sample,
  id = 1,
  view = "study",
  day = dayAt(),
  lesson = 0,
  answers = [],
  busy = false;
const e = escapeText;
function pupil() {
  return data.students.find((s) => s.id === id);
}
function records() {
  return data.results.filter((r) => r.id === id && r.total > 0);
}
function rate(rows) {
  const t = rows.reduce((n, r) => n + r.total, 0);
  return t
    ? Math.round((100 * rows.reduce((n, r) => n + r.score, 0)) / t)
    : null;
}
const scoreOf = (l) =>
  rate(
    records().filter(
      (r) => r.subject.toLowerCase() === l.subject.toLowerCase(),
    ),
  );
const next = () =>
  book
    .map((l, i) => ({ i, value: scoreOf(l) ?? -1 }))
    .sort((a, b) => a.value - b.value)[0].i;
function picker() {
  return `<label class="student-picker"><select aria-label="Student" id="pupil">${data.students.map((s) => `<option value="${s.id}" ${id === s.id ? "selected" : ""}>${e(s.name)} · ${e(s.grade)}${e(s.section)} #${s.id}</option>`).join("")}</select></label>`;
}
function chart() {
  const rows = records(),
    recent = rows.slice(0, 7).reverse();
  return `<aside class="panel stack"><div class="row"><h3>Quiz record</h3><small>${rows.length} attempts</small></div>
  ${rows.length ? `<div class="row"><span class="display">${rate(rows)}%</span><p>All points earned</p></div><div class="history">${recent.map((r) => `<div title="${e(r.subject)} · ${e(r.day)}"><i style="height:${Math.min(100, Math.max(0, rate([r]))) * 0.78}%"></i><span style="bottom:${Math.min(100, Math.max(0, rate([r]))) * 0.78}%">${rate([r])}%</span></div>`).join("")}</div><p>Last ${recent.length} in entry order, newest on the right.</p>` : "<p>Your first completed quiz will appear here.</p>"}</aside>`;
}
function study() {
  const n = next(),
    s = pupil();
  return `<section class="hero"><div class="copy"><div class="kicker">Study journal &nbsp; / &nbsp; Class ${e(s.grade)}${e(s.section)}</div>
 <h1>Welcome back,<br><em>${e(s.name.trim().split(" ")[0])}.</em></h1>
 <p>${scoreOf(book[n]) === null ? "Try a new topic." : "Start with your lowest subject average."} <strong>${book[n].topic}</strong> has three questions and a worked review.</p>
 <button class="primary" data-lesson="${n}">Practise ${book[n].topic.toLowerCase()} &nbsp; →</button></div>${observatory()}</section>
 <section class="split journal"><div class="stack"><div class="row"><h2>Study desk</h2>${picker()}</div>
 <div>${book.map((l, i) => `<button class="subject" data-lesson="${i}" style="--tone:${["#f1cc95", "#99c7e8", "#a3d5c4"][i]}"><span class="icon">${["λ", "∑", "Δ"][i]}</span><span><strong>${l.subject}</strong><span class="soft">${l.topic}</span></span><span class="bar"><i style="width:${scoreOf(l) || 0}%"></i></span><span class="percent">${scoreOf(l) === null ? "—" : scoreOf(l) + "%"}</span><span>→</span></button>`).join("")}</div>
 <p>Each percentage is points earned divided by available marks across all attempts in that subject.</p></div>${chart()}</section>`;
}
function teacher() {
  return `<section class="stack"><div class="subhead"><small>Teaching desk &nbsp; / &nbsp; ${data.students.length} enrolled</small><h1>Class <em>register.</em></h1></div>
 <div class="split"><div class="stack"><div class="row"><h2>Attendance</h2><input aria-label="Attendance date" id="day" type="date" value="${day}" max="${dayAt()}"></div>
 <div>${
   data.students
     .map((s) => {
       const a = data.attendance.find((r) => r.id === s.id && r.day === day);
       return `<div class="record"><div><span class="person">${e(s.name)}</span><span class="soft">Class ${e(s.grade)}${e(s.section)} · #${s.id}</span></div><select aria-label="Attendance for ${e(s.name)}" data-attend="${s.id}"><option disabled ${a ? "" : "selected"}>Unmarked</option>${["Present", "Absent", "Excused"].map((o) => `<option ${a?.status === o ? "selected" : ""}>${o}</option>`).join("")}</select></div>`;
     })
     .join("") ||
   "<p>Register a learner to begin, or explore the sample classroom below.</p>"
 }</div><p>Changing a status saves it for the selected date. ${demo ? "Sample records last until you reload." : "Saved locally in SQLite."}</p></div>
 <form class="panel stack" id="add"><h3>New learner</h3><label>Full name<input name="name" required maxlength="70" autocomplete="off"></label><div class="split"><label>Class<input name="grade" required maxlength="16"></label><label>Section<input name="section" required maxlength="12"></label></div><button class="primary">Add learner &nbsp; +</button></form></div></section>`;
}
function guardian() {
  const a = data.attendance.filter((r) => r.id === id),
    rows = records();
  return `<section><div class="subhead row"><div><small>${demo ? "Sample · " : ""}Guardian report</small><h1>${e(pupil().name)}</h1></div>${picker()}</div>
 <div class="split"><div class="stack"><h2>Learning record</h2><table><thead><tr><th>Date</th><th>Topic</th><th>Marks</th></tr></thead><tbody>${rows.map((r) => `<tr><td>${e(r.day)}</td><td>${e(r.topic)}</td><td>${r.score} / ${r.total}</td></tr>`).join("")}</tbody></table>${rows.length ? "" : "<p>No submitted quizzes.</p>"}<h3>Attendance</h3><p>${a.filter((r) => r.status === "Present").length} present · ${a.filter((r) => r.status === "Absent").length} absent · ${a.filter((r) => r.status === "Excused").length} excused. Only recorded days are counted.</p>
 <div class="actions"><button class="primary" data-act="print">Print or save PDF →</button></div></div>
 <div class="stack">${chart()}<div class="panel stack"><small>Suggested practice</small><h3>${book[next()].topic}</h3><p>${book[next()].note}</p></div></div></div></section>`;
}
function quiz() {
  const l = book[lesson],
    i = answers.length,
    q = l.questions[i];
  return `<section><div class="subhead row"><div><small>${l.subject} &nbsp; / &nbsp; ${e(pupil().name)}</small><h1 class="quiz-title">${l.title}</h1></div><button data-view="study">Back to desk</button></div>
 <div class="split">${
   q
     ? `<form id="quiz" class="stack panel"><small>Question ${i + 1} of ${l.questions.length}</small><h2 class="prompt">${q[0]}</h2>${q[1].map((o, k) => `<label class="option"><input required name="choice" type="radio" value="${k}">${o}</label>`).join("")}<button class="primary">${i === l.questions.length - 1 ? "Submit quiz" : "Next question"} →</button></form>`
     : `<div class="stack"><h2>Review · <em>${records()[0].score} / ${i}</em></h2>${l.questions.map(([question, options, correct, why], j) => `<div class="review"><small>${answers[j] === correct ? "Correct" : "Review"} · ${question}</small><p>You chose ${options[answers[j]]}. Answer — ${options[correct]}.</p>${why}</div>`).join("")}<button data-lesson="${lesson}">Try again</button></div>`
 }
 <aside class="panel stack"><small>Study note</small><h2 class="prompt">${l.topic}</h2><p>${l.note}</p>${!demo ? '<button data-act="explain">Ask the AI tutor</button><p>Only this topic title is sent to Gemini. Check AI explanations against your textbook.</p><div id="report"></div>' : ""}</aside></div></section>`;
}
function render() {
  if (!pupil()) {
    id = data.students[0]?.id;
    if (!id) view = "teacher";
  }
  $("#mode").textContent = demo ? "Sample class" : "Local register";
  $("#switch").innerHTML = local
    ? `<button class="link" data-act="mode">${demo ? "Open local register" : "Explore sample class"} →</button>`
    : "Sample data · resets on reload";
  document
    .querySelectorAll("nav button")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        b.dataset.view === (view === "quiz" ? "study" : view),
      ),
    );
  main.innerHTML = { study, teacher, guardian, quiz }[view]();
}
async function save(payload) {
  if (!demo) {
    data = await request(payload);
    return;
  }
  if (payload.action === "add")
    data.students.push({ ...payload, id: data.students.length + 1 });
  if (payload.action === "record")
    data.attendance = [
      payload,
      ...data.attendance.filter((a) => a.id !== payload.id || a.day !== day),
    ];
  if (payload.action === "submit") {
    const l = book[lesson];
    data.results.unshift({
      id,
      subject: l.subject,
      topic: l.topic,
      score: l.questions.filter((q, i) => q[2] === payload.answers[i]).length,
      total: l.questions.length,
      day: dayAt(),
    });
  }
}
async function run(task) {
  if (busy) return;
  busy = true;
  main.inert = true;
  try {
    await task();
  } catch (error) {
    notice(error.message);
    render();
  } finally {
    busy = false;
    main.inert = false;
  }
}
document.addEventListener("click", (ev) => {
  const b = ev.target.closest("button");
  if (!b || b.form || busy) return;
  run(async () => {
    const { view: to, lesson: n, act } = b.dataset;
    if (to) {
      view = to;
      if (!pupil() && view !== "teacher")
        notice("Add a learner or open the sample classroom.");
    } else if (n !== undefined) {
      view = "quiz";
      lesson = Number(n);
      answers = [];
    } else if (act === "mode") {
      const incoming = demo ? await request({ action: "load" }) : sample;
      demo = !demo;
      data = incoming;
      view = "study";
      id = data.students[0]?.id;
    } else if (act === "print") return window.print();
    else if (act === "explain") {
      b.textContent = "Asking tutor…";
      const reply = await request({
        action: "explain",
        topic: book[lesson].topic,
      });
      b.textContent = "Ask again";
      $("#report").textContent = reply.answer;
      return;
    } else return;
    render();
    window.scrollTo(0, 0);
  });
});
main.addEventListener("change", ({ target: t }) =>
  t.matches("#day,#pupil,[data-attend]") && run(async () => {
    if (t.id === "day") {
      day = t.value || dayAt();
      if (day > dayAt()) day = dayAt();
    } else if (t.id === "pupil") id = Number(t.value);
    else if (t.dataset.attend) {
      await save({
        action: "record",
        day,
        id: Number(t.dataset.attend),
        status: t.value,
      });
      notice("Attendance recorded");
      return;
    } else return;
    render();
  }),
);
main.addEventListener("submit", (ev) => {
  ev.preventDefault();
  const form = new FormData(ev.target);
  run(async () => {
    if (ev.target.id === "add") {
      const entry = Object.fromEntries(
        [...form].map(([k, v]) => [k, v.trim()]),
      );
      if (!Object.values(entry).every(Boolean))
        return notice("Fill in each field.");
      await save({ action: "add", ...entry });
      id = data.students.at(-1).id;
      notice("Learner added");
    } else {
      const picked = [...answers, Number(form.get("choice"))];
      if (picked.length === book[lesson].questions.length)
        await save({ action: "submit", id, lesson, answers: picked });
      answers = picked;
    }
    render();
    window.scrollTo(0, 0);
  });
});
run(async () => {
  if (local) {
    try {
      data = await request({ action: "load" });
      if (!data.students.length) {
        demo = true;
        data = sample;
      }
    } catch (err) {
      demo = true;
      notice("Could not load the local register. Showing samples.");
    }
  }
  render();
});
