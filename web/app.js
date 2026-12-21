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
async function request(input, signal) {
  const r = await fetch("/api", {
    method: "POST",
    headers: { "X-Desk-Token": token, "Content-Type": "application/json" },
    signal,
    body: JSON.stringify({ ...input, access }),
  });
  const reply = await r.json();
  if (reply.locked && input.action !== "load") {
    lockDesk();
    throw Error("Access expired. Sign in again.");
  }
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
    assignments: [],
    role: "owner",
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

let access = "",
  filter = "All",
  locked = false;
const deskKey = "halim.desk.v3";
const chat = window.setupChat();
const canEdit = () => data.role === "owner" || !data.role;
const storeName = () =>
  demo ? "Sample class" : local ? "Local register" : "This browser";
function blankDesk() {
  return {
    students: [],
    results: [],
    attendance: [],
    assignments: [],
    role: "owner",
  };
}
function picker() {
  return `<label class="student-picker"><select aria-label="Student" id="pupil">${data.students.map((s) => `<option value="${s.id}" ${id === s.id ? "selected" : ""}>${e(s.name)} · ${e(s.grade)}${e(s.section)} #${s.id}</option>`).join("")}</select></label>`;
}
function chart() {
  const rows = records(),
    recent = rows.slice(0, 7).reverse();
  return `<aside class="panel stack"><div class="row"><h2 class="prompt">Quiz record</h2><small>${rows.length} attempts</small></div>
  ${rows.length ? `<div class="row"><span class="display">${rate(rows)}%</span><p>All points earned</p></div><div class="history">${recent.map((r) => `<div title="${e(r.subject)} · ${e(r.day)}"><i style="height:${Math.min(100, Math.max(0, rate([r]))) * 0.78}%"></i><span style="bottom:${Math.min(100, Math.max(0, rate([r]))) * 0.78}%">${rate([r])}%</span></div>`).join("")}</div><p>Last ${recent.length} in entry order, newest on the right.</p>` : "<p>Your first completed quiz will appear here.</p>"}</aside>`;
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
 }</div><p>Changing a status saves it for the selected date. ${demo ? "Sample records last until you reload." : local ? "Saved locally in SQLite." : "Saved in this browser."}</p></div>
 <form class="panel stack" id="add"><h2 class="prompt">New learner</h2><label>Full name<input name="name" required maxlength="70" autocomplete="off"></label><div class="split"><label>Class<input name="grade" required maxlength="16"></label><label>Section<input name="section" required maxlength="12"></label></div><button class="primary">Add learner &nbsp; +</button></form></div></section>${classroom()}`;
}
function guardian() {
  const a = data.attendance.filter((r) => r.id === id),
    rows = records();
  return `<section><div class="subhead row"><div><small>${demo ? "Sample · " : ""}Guardian report</small><h1>${e(pupil().name)}</h1></div>${picker()}</div>
 <div class="split"><div class="stack"><h2>Learning record</h2><table><thead><tr><th>Date</th><th>Topic</th><th>Marks</th></tr></thead><tbody>${rows.map((r) => `<tr><td>${e(r.day)}</td><td>${e(r.topic)}</td><td>${r.score} / ${r.total}</td></tr>`).join("")}</tbody></table>${rows.length ? "" : "<p>No submitted quizzes.</p>"}<h3>Attendance</h3><p>${a.filter((r) => r.status === "Present").length} present · ${a.filter((r) => r.status === "Absent").length} absent · ${a.filter((r) => r.status === "Excused").length} excused. Only recorded days are counted.</p>
 <div class="actions"><button class="primary" data-act="print">Print or save PDF →</button><button data-act="report">Download report</button></div><details><summary>Recorded days</summary><div class="attendance-list">${a.map((r) => `<p>${e(r.day)} · ${e(r.status)}</p>`).join("") || "No days recorded."}</div></details>${lastReview()}</div>
 <div class="stack">${chart()}<div class="panel stack"><small>Suggested practice</small><h3>${book[suggestion().index].topic}</h3><p>${book[suggestion().index].note}</p></div>${assignments()}</div></div></section>`;
}
function quiz() {
  const l = book[lesson],
    i = answers.length,
    q = l.questions[i];
  return `<section><div class="subhead row"><div><small>${l.subject} &nbsp; / &nbsp; ${e(pupil().name)}</small><h1 class="quiz-title">${l.title}</h1></div><button data-view="study">Back to desk</button></div>
 <div class="split">${
   q
     ? `<form id="quiz" class="stack panel"><small>Question ${i + 1} of ${l.questions.length}</small><h2 class="prompt">${q[0]}</h2>${q[1].map((o, k) => `<label class="option"><input required name="choice" type="radio" value="${k}">${o}</label>`).join("")}<button class="primary">${i === l.questions.length - 1 ? "Submit quiz" : "Next question"} →</button></form>`
     : `<div class="stack"><h2>Review · <em>${records()[0].score} / ${i}</em></h2>${l.questions.map(([question, options, correct, why], j) => `<div class="review"><small>${answers[j] === correct ? "Correct" : "Review"} · ${question}</small><p>You chose ${options[answers[j]]}. Answer — ${options[correct]}.</p>${why}${answers[j] !== correct ? `<br><button class="link" data-coach="${j}">Help me understand this step →</button>` : ""}</div>`).join("")}<button data-lesson="${lesson}">Try again</button></div>`
 }
 <aside class="panel stack"><small>Study note</small><h2 class="prompt">${l.topic}</h2><p>${l.note}</p>${q ? `<details class="hint"><summary>Show a hint</summary><p>${l.hints[i]}</p></details>` : `<button data-topic="${lesson}">Ask Halim about this topic →</button>`}</aside></div></section>`;
}

function currentTasks(who = id) {
  return data.assignments.filter((a) => a.id === who);
}
function suggestion() {
  return chat.guide.recommend(records(), currentTasks());
}
function assignments(teacherMode = false) {
  const tasks = teacherMode ? data.assignments : currentTasks();
  return `<div class="panel stack tasks"><div class="row"><h2 class="prompt">Assignments</h2><small>${tasks.filter((t) => !t.completed).length} open</small></div>
    ${
      tasks.length
        ? tasks
            .map((a) => {
              const learner = data.students.find((s) => s.id === a.id);
              return `<div class="assignment"><small>${teacherMode ? e(learner?.name) + " · " : ""}${a.completed ? "Completed · due" : a.due < dayAt() ? "Overdue" : "Due"} · ${e(a.due)}</small>
      <strong>${e(a.topic)}</strong><p>${e(a.instruction)}</p>
      ${
        !a.completed && teacherMode
          ? `<button class="link" data-task="${Number(a.task)}" data-owner="${Number(a.id)}">Cancel assignment</button>`
          : !a.completed && book[a.lesson] && view === "study"
            ? `<button class="link" data-lesson="${Number(a.lesson)}">Begin assignment →</button>`
            : ""
      }</div>`;
            })
            .join("")
        : "<p>New tasks from the teacher will appear here.</p>"
    }</div>`;
}
function lastReview() {
  const row = records().find((r) => r.review?.length);
  if (!row) return "";
  const missed = row.review.filter((q) => !q.correct);
  return `<div class="panel stack"><small>Last review · ${e(row.topic)}</small><h2 class="prompt">${missed.length ? "Revisit these steps" : "Every answer correct"}</h2>
   ${missed.map((q) => `<details><summary>${e(q.question)}</summary><p>You chose ${e(q.chosen)}. Correct answer · ${e(q.answer)}</p>${e(q.why)}</details>`).join("") || "<p>Try a new topic, or explain the solution from memory.</p>"}</div>`;
}
function study() {
  const s = pupil(),
    { index, reason } = suggestion(),
    l = book[index];
  const subjects = [...new Set(book.map((l) => l.subject))];
  return `<section class="hero"><div class="copy"><div class="kicker">Study journal &nbsp; / &nbsp; Class ${e(s.grade)}${e(s.section)}</div>
  <h1>Welcome back,<br><em>${e(s.name.trim().split(" ")[0])}.</em></h1>
  <p>${reason} · <strong>${l.topic}</strong><br>Three questions with hints and a worked review.</p>
  <div class="actions"><button class="primary" data-view="tutor">Ask Halim AI &nbsp; →</button><button data-lesson="${index}">Practise ${l.topic.toLowerCase()}</button></div>
  ${demo ? `<button class="link switcher" data-act="mode">${local ? "Open local register" : "Create my own desk"} →</button>` : ""}
  </div>${observatory()}</section>
  <section class="split journal"><div class="stack"><div class="row"><h2>Study desk</h2>${picker()}</div>
  <div class="filters" aria-label="Subject filter">${["All", ...subjects].map((name) => `<button data-filter="${name}" aria-pressed="${filter === name}">${name}</button>`).join("")}</div>
  <div class="catalog">${book
    .map((l, i) => {
      const tone = subjects.indexOf(l.subject);
      const score = rate(
        records().filter((r) => r.topic === l.topic && r.subject === l.subject),
      );
      if (filter !== "All" && filter !== l.subject) return "";
      return `<details class="course" style="--tone:${["#f1cc95", "#99c7e8", "#a3d5c4"][tone]}">
   <summary class="subject"><span class="icon">${["λ", "∑", "Δ"][tone]}</span><span><strong>${l.topic}</strong><span class="soft">${l.subject}</span></span>
   <span class="bar"><i style="width:${Math.max(0, Math.min(100, score || 0))}%"></i></span><span class="percent">${score === null ? "—" : score + "%"}</span><span>+</span></summary>
   <div class="stack lesson"><p>${l.note}</p><p><strong>Worked example</strong><br>${l.example}</p>
   <div class="actions"><button class="primary" data-lesson="${i}">Practise →</button><button data-topic="${i}">Ask Halim</button></div></div></details>`;
    })
    .join("")}</div>
  <p>Percentages include all graded attempts in a topic. Recommendations prioritise open tasks, then topics below 75% across the last three attempts.</p>
  </div><aside class="stack">${chart()}${assignments()}${lastReview()}</aside></section>`;
}
function classroom() {
  const learners = data.students;
  if (!learners.length) return "";
  const opts = learners
    .map(
      (s) =>
        `<option value="${s.id}" ${s.id === id ? "selected" : ""}>${e(s.name)} · ${e(s.grade)}${e(s.section)} #${s.id}</option>`,
    )
    .join("");
  return `<section class="split journal"><div class="stack"><div class="panel stack">
  <h2 class="prompt">Class progress</h2>
  <table><thead><tr><th>Learner</th><th>Score</th><th>Next topic</th></tr></thead><tbody>
  ${learners
    .map((s) => {
      const rows = data.results.filter((r) => r.id === s.id && r.total > 0);
      const percent = rate(rows);
      const recommended = chat.guide.recommend(rows, currentTasks(s.id)).index;
      return `<tr><td><button class="link" data-report="${s.id}">${e(s.name)}</button></td><td>${percent === null ? "—" : percent + "%"}</td><td>${e(book[recommended].topic)}</td></tr>`;
    })
    .join("")}</tbody></table>
  <p>Choose a learner’s name to review their marks and attendance. Scores use all graded points.</p>
  <button data-act="csv">Export attendance · CSV</button></div>${assignments(true)}</div>
  <div class="stack"><form class="panel stack" id="assign"><h2 class="prompt">Assign practice</h2>
  <label>Learner<select name="id">${opts}</select></label>
  <label>Topic<select name="lesson">${book.map((l, i) => `<option value="${i}">${l.subject} · ${l.topic}</option>`).join("")}</select></label>
  <label>Due date<input type="date" name="due" value="${dayAt(3)}" min="${dayAt()}" required></label>
  <label>Instructions<textarea rows="3" maxlength="240" name="instruction" required>Complete the quiz and review the explanation for each error.</textarea></label>
  <button class="primary">Assign practice →</button></form>
  ${
    data.protected && local && !demo
      ? `<form id="access" class="panel stack"><h2 class="prompt">Private access</h2>
  <label>Learner<select name="id">${opts}</select></label>
  <label>Role<select name="role"><option value="student">Student</option><option value="guardian">Guardian</option></select></label>
  <p>A new code replaces the old one for this role. Save it privately. It will only appear once.</p>
  <div class="actions"><button name="action" value="issue">Create code</button><button name="action" value="revoke">Revoke</button></div><output id="new-code"></output></form>`
      : `<p class="disclosure">${demo ? "This example class is temporary." : "Only use this desk on a private device."} ${local ? "Set HALIM_TEACHER_CODE to use separate student and guardian codes." : "Views share one browser. Use the Python edition for private access codes."}</p>`
  }${
    !demo && local && data.channels?.length
      ? `<form class="panel stack" id="notify">
   <h2 class="prompt">Guardian reminder</h2>
   <p>Send a reminder to open the guardian report. It contains no names, grades or sign-in codes. The provider receives the contact and may charge for delivery.</p>
   <label>Learner<select name="id">${opts}</select></label>
   <label>Channel<select name="channel">${data.channels.map((c) => `<option>${e(c)}</option>`).join("")}</select></label>
   <label>Guardian email or phone with country code<input name="recipient" maxlength="254" required autocomplete="off"></label>
   <button>Review reminder →</button></form>`
      : ""
  }</div></section>`;
}
function gate() {
  return `<section class="gate panel stack"><small>Private classroom</small><h1 class="quiz-title">Open your <em>desk.</em></h1>
  <p>Enter a teacher, student or guardian code to continue.</p>
  <form class="stack" id="unlock"><label>Access code<input type="password" autocomplete="off" maxlength="512" name="access" required></label><button class="primary">Open desk →</button></form></section>`;
}
function empty() {
  return `<section class="gate panel stack"><small>Your own classroom</small><h1 class="quiz-title">Start a <em>new desk.</em></h1>
  <p>${local ? "Learners, results and attendance will be stored in the local database." : "Your browser will store names, results and assignments. Use an alias and a private device. Clearing browser data removes this desk."}</p>
  <form class="stack" id="add"><label>Name or alias<input name="name" autocomplete="off" maxlength="70" required></label>
  <div class="split"><label>Class<input name="grade" maxlength="16" value="12" required></label><label>Section<input name="section" maxlength="12" value="A" required></label></div>
  <button class="primary">Create desk →</button></form>${data.protected ? "" : '<button data-act="mode">Back to sample classroom</button>'}</section>`;
}

function switchLearner(selected) {
  id = selected;
  answers = [];
  filter = "All";
  chat.clear();
}
function lockDesk() {
  access = "";
  locked = true;
  demo = false;
  data = blankDesk();
  switchLearner(null);
  render();
}
function render() {
  const emptyDesk = !data.students.length;
  if (!pupil() && !emptyDesk) switchLearner(data.students[0].id);
  if (!canEdit() && view === "teacher") view = "study";
  if (data.role === "guardian") view = "guardian";
  if (data.role === "student" && view === "guardian") view = "study";
  $("#mode").textContent = locked
    ? "Private"
    : canEdit()
      ? storeName()
      : data.role;
  $("#switch").innerHTML = locked
    ? "Access required"
    : data.protected && !demo
      ? '<button class="link" data-act="lock">Sign out →</button>'
      : `<button class="link" data-act="mode">${demo ? (local ? "Open local register" : "Open my desk") : "Explore sample class"} →</button>
 ${!demo && !local && !emptyDesk ? '<button class="link" data-act="delete">Erase device records</button>' : ""}`;
  $("nav").hidden = locked || emptyDesk;
  document.querySelectorAll("nav button").forEach((b) => {
    const name = b.dataset.view;
    b.hidden =
      !canEdit() &&
      (name === "teacher" ||
        (data.role === "student" && name === "guardian") ||
        (data.role === "guardian" && name !== "guardian"));
    b.setAttribute("aria-pressed", name === (view === "quiz" ? "study" : view));
  });
  main.innerHTML = locked
    ? gate()
    : emptyDesk
      ? empty()
      : { study, teacher, guardian, quiz, tutor: chat.view }[view]();
  if (view === "tutor") chat.scroll();
}
function localDesk() {
  const saved = localStorage.getItem(deskKey);
  if (!saved) return blankDesk();
  const parsed = JSON.parse(saved);
  if (
    !["students", "attendance", "results", "assignments"].every((k) =>
      Array.isArray(parsed[k]),
    ) ||
    parsed.students.some(
      (s) => !Number.isSafeInteger(s.id) || typeof s.name !== "string",
    )
  )
    throw Error("Unreadable device records.");
  parsed.role = "owner";
  return parsed;
}
function openDesk(incoming, isSample) {
  if (incoming.locked) return lockDesk();
  data = incoming;
  locked = false;
  demo = isSample;
  view = "study";
  switchLearner(data.students[0]?.id);
}
async function save(payload) {
  if (local && !demo) {
    data = await request(payload);
    return;
  }
  const copy = JSON.parse(JSON.stringify(data));
  if (payload.action === "add")
    copy.students.push({
      name: payload.name,
      grade: payload.grade,
      section: payload.section,
      id: copy.students.length + 1,
    });
  else if (payload.action === "record")
    copy.attendance = [
      payload,
      ...copy.attendance.filter(
        (a) => a.id !== payload.id || a.day !== payload.day,
      ),
    ].sort((a, b) => b.day.localeCompare(a.day));
  else if (payload.action === "assign") {
    if (
      copy.assignments.some(
        (t) =>
          t.id === payload.id && t.lesson === payload.lesson && !t.completed,
      )
    )
      throw Error(
        "This learner already has unfinished practice for that topic.",
      );
    const task = copy.assignments.reduce((n, a) => Math.max(n, a.task), 0) + 1;
    copy.assignments.push({
      ...payload,
      topic: book[payload.lesson].topic,
      completed: false,
      task,
    });
  } else if (payload.action === "cancel")
    copy.assignments = copy.assignments.filter(
      (t) => t.task !== payload.task || t.completed,
    );
  else if (payload.action === "submit") {
    const l = book[payload.lesson];
    const review = l.questions.map(([question, options, correct, why], i) => ({
      question,
      chosen: options[payload.answers[i]],
      answer: options[correct],
      correct: correct === payload.answers[i],
      why,
    }));
    copy.results.unshift({
      id: payload.id,
      subject: l.subject,
      topic: l.topic,
      day: dayAt(),
      total: review.length,
      score: review.filter((q) => q.correct).length,
      review,
    });
    for (const t of copy.assignments)
      if (t.id === payload.id && t.lesson === payload.lesson)
        t.completed = true;
  }
  if (demo) sample = copy;
  else {
    try {
      localStorage.setItem(deskKey, JSON.stringify(copy));
    } catch {
      throw Error("Could not save. Check browser storage and free space.");
    }
  }
  data = copy;
}
function download(name, body, mime = "text/plain") {
  const a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(
    new Blob([body], { type: mime + ";charset=utf-8" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000);
}
function report() {
  const learner = pupil(),
    rows = records(),
    score = rate(rows),
    topic = book[suggestion().index];
  return [
    `Halim Nexus · ${storeName()} · ${dayAt()}`,
    `${learner.name} · ${learner.grade}${learner.section}`,
    "",
    score === null ? "No attempts" : `Points earned · ${score}%`,
    ...rows.map((r) => `${r.day} · ${r.topic} · ${r.score}/${r.total}`),
    "",
    "Attendance",
    ...data.attendance
      .filter((r) => r.id === id)
      .map((r) => `${r.day} · ${r.status}`),
    "",
    "Assignments",
    ...currentTasks().map(
      (t) =>
        `${t.topic} · ${t.completed ? "Completed" : "Due " + t.due} · ${t.instruction}`,
    ),
    "",
    `Next topic · ${topic.topic}`,
    topic.note,
  ].join("\n");
}
function attendanceCSV() {
  const cell = (v) =>
    '"' +
    String(v)
      .replace(/^\s*[=+\-@]/, "'$&")
      .replaceAll('"', '""') +
    '"';
  return [
    ["Date", "Learner ID", "Name", "Status"],
    ...data.attendance.map((a) => [
      a.day,
      a.id,
      data.students.find((s) => s.id === a.id)?.name || "",
      a.status,
    ]),
  ]
    .map((row) => row.map(cell).join(","))
    .join("\r\n");
}
async function run(task) {
  if (busy) return;
  busy = true;
  main.inert = true;
  try {
    await task();
  } catch (err) {
    notice(err.message);
    render();
  } finally {
    busy = false;
    main.inert = false;
  }
}
document.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button || button.form || busy || button.hasAttribute("data-prompt"))
    return;
  const {
    view: to,
    lesson: n,
    act,
    topic,
    filter: subject,
    report: who,
    coach,
    task,
    owner,
  } = button.dataset;
  if (act === "enable") return chat.ask(true);
  run(async () => {
    if (to) {
      view = to;
      if (location.protocol !== "file:")
        history.replaceState(
          null,
          "",
          to === "tutor" ? "#tutor" : location.pathname,
        );
    } else if (n !== undefined) {
      lesson = Number(n);
      answers = [];
      view = "quiz";
    } else if (subject) {
      filter = subject;
      render();
      return;
    } else if (coach !== undefined) {
      chat.review(lesson, Number(coach));
      window.scrollTo(0, 0);
      return;
    } else if (topic !== undefined) {
      chat.topic(Number(topic));
      window.scrollTo(0, 0);
      return;
    } else if (who) {
      switchLearner(Number(who));
      view = "guardian";
    } else if (task) {
      if (!confirm("Cancel this unfinished assignment?")) return;
      await save({ action: "cancel", id: Number(owner), task: Number(task) });
      render();
      return;
    } else if (act === "clear") chat.clear();
    else if (act === "lock") return lockDesk();
    else if (act === "mode") {
      if (!demo) openDesk(sample, true);
      else
        openDesk(
          local ? await request({ action: "load" }) : localDesk(),
          false,
        );
    } else if (act === "delete") {
      if (
        !local &&
        !demo &&
        confirm(
          "Erase this browser’s entire Halim register, including all marks, tasks and attendance?",
        )
      ) {
        localStorage.removeItem(deskKey);
        openDesk(sample, true);
      }
    } else if (act === "print") return window.print();
    else if (act === "report") return download("halim-report.txt", report());
    else if (act === "csv")
      return download("halim-attendance.csv", attendanceCSV(), "text/csv");
    else return;
    render();
    window.scrollTo(0, 0);
  });
});
main.addEventListener("change", ({ target: t }) => {
  if (t.closest("#access") && $("#new-code")) $("#new-code").textContent = "";
  if (!t.matches("#day,#pupil,[data-attend]")) return;
  run(async () => {
    if (t.id === "day") day = t.value && t.value <= dayAt() ? t.value : dayAt();
    else if (t.id === "pupil") switchLearner(Number(t.value));
    else {
      await save({
        action: "record",
        id: Number(t.dataset.attend),
        day,
        status: t.value,
      });
      notice("Attendance recorded");
      return;
    }
    render();
  });
});
main.addEventListener("submit", (event) => {
  event.preventDefault();
  const name = event.target.getAttribute("id");
  if (name === "ask") return chat.ask();
  if (name === "drill")
    return chat.checkPractice(event.target.elements.number.value);
  const fields = Object.fromEntries(
    [...new FormData(event.target)].map(([k, v]) => [k, v.trim()]),
  );
  run(async () => {
    if (!Object.values(fields).every(Boolean))
      return notice("Fill in each field.");
    if (name === "unlock") {
      access = fields.access;
      const result = await request({ action: "load" });
      if (result.locked) {
        access = "";
        return notice("Check your access code and try again.");
      }
      openDesk(result, false);
    } else if (name === "access") {
      const action = event.submitter?.value;
      if (
        !["issue", "revoke"].includes(action) ||
        !confirm(
          "This will invalidate the previous code for this learner and role. Continue?",
        )
      )
        return;
      const result = await request({
        action,
        id: Number(fields.id),
        role: fields.role,
      });
      $("#new-code").textContent = result.code || "Access revoked.";
      return;
    } else if (name === "notify") {
      if (
        !confirm(
          `Send one ${fields.channel} reminder to ${fields.recipient}? Confirm the recipient has agreed to receive this update.`,
        )
      )
        return;
      const reply = await request({
        action: "notify",
        ...fields,
        id: Number(fields.id),
        confirmed: true,
      });
      if (reply.accepted)
        notice("Provider accepted the reminder. Delivery is unconfirmed.");
    } else if (name === "add") {
      await save({ action: "add", ...fields });
      switchLearner(data.students.at(-1).id);
      notice("Learner added");
    } else if (name === "assign") {
      await save({
        action: "assign",
        ...fields,
        id: Number(fields.id),
        lesson: Number(fields.lesson),
      });
      notice("Assignment added");
    } else if (name === "quiz") {
      const picked = [...answers, Number(fields.choice)];
      if (picked.length === book[lesson].questions.length)
        await save({ action: "submit", id, lesson, answers: picked });
      answers = picked;
    }
    render();
    if (name !== "assign") window.scrollTo(0, 0);
  });
});
window.addEventListener("storage", (ev) => {
  if (!local && !demo && ev.key === deskKey) {
    openDesk(localDesk(), false);
    render();
    notice("Desk refreshed from another tab.");
  }
});
run(async () => {
  try {
    const state = local ? await request({ action: "load" }) : localDesk();
    if (state.locked || state.protected || state.students.length)
      openDesk(state, false);
    else openDesk(sample, true);
  } catch {
    openDesk(sample, true);
    notice("Could not load saved records. Showing sample data.");
  }
  if (!locked && pupil() && location.hash === "#tutor") view = "tutor";
  render();
});
