"""Student view for a protected Streamlit classroom."""

import streamlit as st

from studio import BOOK


def show(data, who, request, save):
    st.title("Study desk")
    open_tasks = [
        t
        for t in data["assignments"]
        if t["id"] == who and not t["completed"] and t["lesson"] >= 0
    ]
    attempts = [r for r in data["results"] if r["id"] == who]
    if open_tasks:
        st.subheader("Your assignments")
        for task in open_tasks:
            st.text(f"{task['topic']} · due {task['due']}\n{task['instruction']}")
    if attempts:
        last = attempts[0]
        st.subheader(f"Latest result · {last['score']}/{last['total']}")
        for item in last["review"]:
            with st.expander(
                ("Correct · " if item["correct"] else "Review · ") + item["question"]
            ):
                st.text(
                    f"You chose {item['chosen']}. The answer is {item['answer']}.\n{item['why']}"
                )
    lesson = st.selectbox(
        "Lesson",
        range(len(BOOK)),
        index=open_tasks[0]["lesson"] if open_tasks else 0,
        format_func=lambda i: BOOK[i]["topic"],
        key=f"topic-{who}",
    )
    entry = BOOK[lesson]
    st.subheader(entry["topic"])
    st.text(entry["note"])
    with st.expander("Worked example"):
        st.text(entry["example"])
    practice, tutor = st.tabs(["Practice", "AI tutor"])
    with practice:
        with st.form(f"quiz-{who}-{lesson}", clear_on_submit=True):
            answers = []
            for n, (question, options, _, _) in enumerate(entry["questions"]):
                answers.append(
                    st.radio(
                        question,
                        range(len(options)),
                        format_func=options.__getitem__,
                        key=f"{who}-{lesson}-{n}",
                        index=None,
                    )
                )
                with st.expander(f"Hint {n + 1}"):
                    st.text(entry["hints"][n])
            if st.form_submit_button("Submit quiz"):
                if None in answers:
                    st.error("Choose an answer for every question.")
                else:
                    save(
                        "submit",
                        "Graded. Open your review above.",
                        id=who,
                        lesson=lesson,
                        answers=answers,
                    )
    with tutor:
        st.link_button(
            "Open Device AI and the calculator",
            "https://dnti07.github.io/resume/studio/halim.html#tutor",
        )
        if not data["gemini"]:
            st.caption(
                "Use the browser tutor without an API key. Private classroom records stay here."
            )
            return
        st.caption(
            "Gemini sends your question, the selected lesson note and up to two previous exchanges to Google. Omit personal details. Answers can be wrong and provider fees may apply."
        )
        chat = st.session_state.setdefault("conversation", [])
        if st.button("Clear conversation"):
            chat.clear()
        for item in chat:
            with st.chat_message(item["role"]):
                st.text(item["content"])
        with st.form("ask", clear_on_submit=True):
            question = st.text_area("Question", max_chars=800)
            if st.form_submit_button("Ask Gemini") and question.strip():
                history = [
                    dict(role=t["role"], content=t["content"][:1500]) for t in chat[-4:]
                ]
                with st.spinner("Asking Gemini…"):
                    result = request(
                        "ask", question=question, lesson=lesson, history=history
                    )
                chat.extend(
                    [
                        dict(role="user", content=question),
                        dict(role="assistant", content=result["answer"]),
                    ]
                )
                del chat[:-24]
                st.rerun()
