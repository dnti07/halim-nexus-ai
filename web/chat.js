window.setupChat = function () {
  const guide = window.createTutor(book);
  let mode = "guide",
    log = [],
    context = -1;
  let worker = null,
    ready = false,
    pending = null,
    cloud = null;
  const status = (t) => {
    if ($("#ai-status")) $("#ai-status").textContent = t;
  };
  function dispose() {
    worker?.terminate();
    worker = null;
    ready = false;
    pending?.(new Error("Stopped. No reply was saved."));
    cloud?.abort();
  }
  let drill = null;
  function clear() {
    drill = null;
    dispose();
    mode = "guide";
    log = [];
    context = -1;
  }
  function scroll() {
    const dialog = $("#dialog");
    if (dialog) dialog.scrollTop = dialog.scrollHeight;
  }
  function generate(payload) {
    if (!worker) worker = new Worker("brain.js", { type: "module" });
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => dispose(), 360000);
      const finish = (fn, value) => {
        clearTimeout(timer);
        pending = null;
        fn(value);
      };
      pending = (err) => finish(reject, err);
      worker.onerror = () => {
        pending?.(
          new Error(
            "Could not start the model. Use the guide or check your browser.",
          ),
        );
        dispose();
      };
      worker.onmessage = ({ data: part }) => {
        if (part.kind === "failed") {
          pending?.(
            new Error(
              "Could not run Device AI. Check connectivity and memory, or select Study guide.",
            ),
          );
          dispose();
        } else if (part.kind === "progress") {
          status(
            `Loading model · ${Math.round(part.loaded / 1000000)} of ${Math.round(part.total / 1000000)} MB`,
          );
        } else if (part.kind === "ready") {
          ready = true;
          if (!payload.question) finish(resolve, "");
          else status("Writing on this device…");
        } else if (part.kind === "delta") {
          if ($("#stream")) {
            $("#stream").textContent += part.text;
            scroll();
          }
        } else if (part.kind === "answer") finish(resolve, part.text);
      };
      worker.postMessage(payload);
    });
  }
  function info() {
    if (mode === "device")
      return ready
        ? "Qwen is ready. Answers run on this device and may contain mistakes. Check important steps against the lesson."
        : "Optional download of about 550 MB from Hugging Face and jsDelivr. Use a recent browser with spare memory. The model runs on your device.";
    if (mode === "gemini")
      return "Sends your question, a matching lesson note and up to two prior Gemini exchanges to Google. Omit personal details. Provider fees may apply.";
    return "Works immediately with class notes, topic matching and checked calculations. Choose Device AI for open-ended questions.";
  }
  function bubbles() {
    if (!log.length)
      return `<div class="welcome"><span class="seal" aria-hidden="true">✦</span><h2>What are you <em>curious about?</em></h2><p>Ask about a concept, solve an equation or plan a revision session.</p></div>`;
    return log
      .map(
        (m) =>
          `<article class="bubble ${m.role}"><small>${e(m.source)}</small><div>${e(m.content)}</div>${m.index >= 0 ? `<button class="link" data-lesson="${m.index}">Practise ${e(book[m.index].topic)} →</button>` : ""}</article>`,
      )
      .join("");
  }
  function practice(index) {
    if (!drill || index !== drill.index)
      drill = { ...window.practiceDrill(index), index };
    return `<form class="panel stack" id="drill">
       <small>Extra practice · Ungraded</small>
       <h2 class="prompt">Try a fresh question</h2>
       <p>${e(drill.question)}</p>
       <details><summary>Show a hint</summary><p>${e(drill.hint)}</p></details>
       <label>Answer in numbers<input name="number" inputmode="numeric" autocomplete="off" maxlength="12" pattern="[0-9]+" required></label>
       <div class="actions"><button class="primary">Check</button><button type="button" id="another">Another question</button></div>
       <output id="feedback" role="status"></output></form>`;
  }
  function panel() {
    const l = book[context] || book[suggestion().index];
    const device =
      typeof Worker !== "undefined" &&
      ["http:", "https:"].includes(location.protocol) &&
      window.isSecureContext;
    const prompts = log.length
      ? ["Show a simpler example", "What should I revise?", "Solve 5x − 7 = 23"]
      : [
          `Explain ${l.topic.toLowerCase()}`,
          "Solve 3x + 4 = 19",
          "Current 12 V 3 ohms",
          "Plan my revision",
        ];
    return `<section class="tutoring"><div class="row subhead"><div><small>Independent study · ${e(pupil().name)}</small><h1 class="quiz-title">Ask <em>Halim.</em></h1></div>
  <button data-act="clear">New conversation</button></div>
  <div class="split">
   <div class="panel stack talk"><div class="row"><label class="provider">Tutor mode
   <select id="provider"><option value="guide" ${mode === "guide" ? "selected" : ""}>Study guide</option>
   ${device ? `<option value="device" ${mode === "device" ? "selected" : ""}>Device AI · Qwen</option>` : ""}
   ${data.gemini && local && !demo ? `<option value="gemini" ${mode === "gemini" ? "selected" : ""}>Gemini · Cloud</option>` : ""}
   </select></label><small>${mode === "device" && !ready ? "Optional download" : mode === "gemini" ? "Online" : "On device"}</small></div>
   <p class="disclosure">${info()} ${device && mode === "guide" ? '<button type="button" class="link" id="try-device">Try Device AI →</button>' : ""}</p>
   ${mode === "device" && !ready ? '<button id="enable" data-act="enable">Load device AI · about 550 MB</button>' : ""}
   <div id="dialog" role="log" aria-label="Tutor conversation" tabindex="0">${bubbles()}<div id="stream"></div></div>
   <div class="suggestions">${prompts.map((q) => `<button data-prompt="${e(q)}">${e(q)}</button>`).join("")}</div>
   <form id="ask"><label for="question" class="label">Your question</label><textarea id="question" rows="2" maxlength="800" required placeholder="Ask a question or follow up…"></textarea>
    <div class="row"><span class="soft" id="ai-status" role="status">Conversation stays in memory until you reload or change learners.</span>
    <button type="submit" class="primary" ${mode === "device" && !ready ? "disabled" : ""}>Send →</button>
    <button type="button" id="stop" hidden>Stop</button></div></form>
   </div>
   <aside class="stack"><div class="panel stack"><small>Reference lesson · ${l.subject}</small><h2 class="prompt">${l.topic}</h2><p>${l.note}</p>
   <details><summary>Worked example</summary><p>${l.example}</p></details>
   <button data-lesson="${book.indexOf(l)}">Start practice →</button></div>
   ${practice(book.indexOf(l))}
   <div class="stack tips"><h2 class="prompt">Try the calculator</h2><p>Enter a linear equation or a one-step calculation. Use these unit formats.</p>
   ${["2x + 8 = 20", "Speed 150 m in 10 s", "Force 3 kg 4 m/s²", "Moles 36 g 18 g/mol"].map((q) => `<button data-prompt="${q}">${q}</button>`).join("")}</div></aside>
  </div></section>`;
  }
  function setPending(on) {
    for (const b of document.querySelectorAll(
      "header button,footer button,#provider,#question,#ask button[type=submit],#enable,#try-device,#drill button,#drill input,button[data-lesson],button[data-prompt],button[data-act=clear]",
    ))
      b.disabled = on;
    if ($("#stop")) $("#stop").hidden = !on;
    if (!on && $("#ask") && mode === "device" && !ready)
      $("#ask button[type=submit]").disabled = true;
  }
  async function ask(loadOnly = false) {
    if (busy) return;
    const question = $("#question").value.trim();
    if (!loadOnly && !question) return notice("Write a question first.");
    if (!loadOnly && mode === "device" && !ready)
      return notice("Load Device AI first.");
    busy = true;
    setPending(true);
    status(loadOnly ? "Starting the model download…" : "Thinking…");
    const previous = log
      .filter((m) => m.mode === mode)
      .slice(-4)
      .map(({ role, content }) => ({ role, content: content.slice(0, 1500) }));
    const match = guide.guidance(question, context, suggestion().index);
    const index = match.index;
    const note = book[index]?.note || "";
    try {
      if (loadOnly) {
        await generate({});
        render();
        $("#question").value = question;
        status("Device AI is ready. Ask a question.");
        return;
      }
      let answer = match.text,
        source = match.source;
      if (mode !== "guide" && source !== "Worked calculation") {
        if (mode === "device") {
          source = "Qwen · on device";
          answer = await generate({ question, note, history: previous });
        } else {
          source = "Gemini · cloud";
          cloud = new AbortController();
          const result = await request(
            {
              action: "ask",
              question,
              history: previous,
              lesson: index >= 0 ? index : null,
            },
            cloud.signal,
          );
          answer = result.answer;
          if (!answer) throw Error("No reply was received.");
        }
      }
      if (index >= 0) context = index;
      log.push(
        { role: "user", content: question, mode, source: "You" },
        { role: "assistant", content: answer, mode, source, index },
      );
      log = log.slice(-24);
      render();
      scroll();
    } catch (err) {
      render();
      if ($("#question")) $("#question").value = question;
      status(err.name === "AbortError" ? "Request cancelled." : err.message);
    } finally {
      busy = false;
      cloud = null;
      setPending(false);
      $("#question")?.focus({ preventScroll: true });
    }
  }
  main.addEventListener("click", (event) => {
    if (event.target.closest("#stop")) dispose();
    if (event.target.id === "try-device" && !busy) {
      $("#provider").value = "device";
      $("#provider").dispatchEvent(new Event("change", { bubbles: true }));
      $("#enable")?.focus();
      return;
    }
    if (event.target.id === "another" && !busy) {
      const last = drill;
      for (let i = 0; i < 5 && drill.question === last.question; i++) {
        drill = { ...window.practiceDrill(last.index), index: last.index };
      }
      $("#drill").outerHTML = practice(last.index);
      $("#drill input").focus({ preventScroll: true });
      return;
    }
    const button = event.target.closest("[data-prompt]");
    if (button && !busy) {
      $("#question").value = button.dataset.prompt;
      $("#question").focus();
    }
  });
  main.addEventListener("change", (event) => {
    if (event.target.id === "provider" && !busy) {
      const draft = $("#question").value;
      mode = event.target.value;
      if (mode !== "device") dispose();
      render();
      $("#question").value = draft;
    }
  });
  main.addEventListener("keydown", (event) => {
    if (
      event.target.id === "question" &&
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.isComposing
    ) {
      event.preventDefault();
      $("#ask").requestSubmit();
    }
  });
  function checkPractice(value) {
    const answer = Number(value);
    $("#feedback").textContent =
      (answer === drill.answer ? "Correct. " : "Check your working. ") +
      drill.steps;
  }
  function topic(index) {
    context = index;
    view = "tutor";
    render();
    $("#question").value = "Explain " + book[index].topic.toLowerCase();
  }
  function review(index, number) {
    const item = book[index],
      [question, options, answer, why] = item.questions[number];
    context = index;
    view = "tutor";
    log.push({
      role: "assistant",
      source: "Quiz review · " + item.topic,
      mode: "review",
      index,
      content: [
        question,
        "Hint · " + item.hints[number],
        why,
        "Answer · " + options[answer],
      ].join("\n\n"),
    });
    log = log.slice(-24);
    render();
    $("#question").value =
      "Explain this " +
      item.topic.toLowerCase() +
      " example in simpler steps. " +
      question +
      " The answer is " +
      options[answer] +
      ".";
    scroll();
  }
  return {
    guide,
    view: panel,
    clear,
    ask,
    scroll,
    topic,
    review,
    checkPractice,
  };
};
