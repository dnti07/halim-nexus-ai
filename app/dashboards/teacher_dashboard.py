"""Protected Streamlit controls using the same permission checks as the desk."""

from datetime import date, timedelta

import streamlit as st

from studio import BOOK, STATUSES


def show(data, who, request, save):
    st.title("Class register")
    with st.expander("Register a learner", expanded=who is None):
        with st.form("add", clear_on_submit=True):
            name = st.text_input("Name or alias", max_chars=70)
            grade = st.text_input("Class", value="12", max_chars=16)
            section = st.text_input("Section", value="A", max_chars=12)
            if st.form_submit_button("Add learner"):
                save(
                    "add",
                    "Learner registered.",
                    name=name,
                    grade=grade,
                    section=section,
                )
    if who is None:
        return
    progress = []
    for learner in data["students"]:
        sid = learner["id"]
        rows = [r for r in data["results"] if r["id"] == sid]
        total = sum(r["total"] for r in rows)
        score = sum(r["score"] for r in rows)
        progress.append(
            {
                "Learner": learner["name"],
                "Attempts": len(rows),
                "Score": f"{score}/{total}" if total else "—",
                "Open work": sum(
                    1
                    for t in data["assignments"]
                    if t["id"] == sid and not t["completed"]
                ),
            }
        )
    st.dataframe(progress, hide_index=True)
    st.caption("Use the sidebar to choose a learner before making changes.")
    left, right = st.columns(2)
    with left:
        st.subheader("Attendance")
        day = st.date_input("Date", max_value=date.today()).isoformat()
        status = next(
            (
                row["status"]
                for row in data["attendance"]
                if row["id"] == who and row["day"] == day
            ),
            None,
        )
        selected = st.selectbox(
            "Status",
            STATUSES,
            index=STATUSES.index(status) if status else None,
            key=f"record-{who}-{day}",
        )
        if st.button("Save attendance", disabled=not selected):
            save("record", "Attendance saved.", id=who, day=day, status=selected)
        st.subheader("Access codes")
        role = st.selectbox("Role", ["student", "guardian"])
        confirm = st.checkbox(
            "Replace or revoke this learner’s previous code",
            key=f"confirm-{who}-{role}",
        )
        if st.button("Create code", disabled=not confirm):
            code = request("issue", id=who, role=role)["code"]
            st.caption("Copy it privately. It appears only once.")
            st.code(code, language=None)
        if st.button("Revoke code", disabled=not confirm):
            save("revoke", "Access revoked.", id=who, role=role)
    with right:
        st.subheader("Assignments")
        with st.form(f"task-{who}"):
            lesson = st.selectbox(
                "Topic", range(len(BOOK)), format_func=lambda i: BOOK[i]["topic"]
            )
            due = st.date_input(
                "Due", value=date.today() + timedelta(days=3), min_value=date.today()
            )
            note = st.text_area(
                "Instructions",
                "Try all three questions and review your mistakes.",
                max_chars=240,
            )
            if st.form_submit_button("Assign practice"):
                save(
                    "assign",
                    "Practice assigned.",
                    id=who,
                    lesson=lesson,
                    due=due.isoformat(),
                    instruction=note,
                )
        for task in data["assignments"]:
            if task["id"] == who and not task["completed"]:
                st.text(f"{task['topic']} · due {task['due']}\n{task['instruction']}")
                if st.button("Cancel assignment", key=f"cancel-{task['task']}"):
                    save("cancel", "Assignment cancelled.", id=who, task=task["task"])
        if data.get("channels"):
            st.subheader("Update a guardian")
            st.caption(
                "Send a generic reminder to check the report. No marks or names are included. Provider fees may apply."
            )
            with st.form(f"contact-{who}", clear_on_submit=True):
                channel = st.selectbox("Channel", data["channels"])
                recipient = st.text_input(
                    "Email address or full phone number including + and country code",
                    max_chars=254,
                )
                confirmed = st.checkbox(
                    "I verified the recipient and have permission to send this reminder."
                )
                if st.form_submit_button("Send reminder"):
                    request(
                        "notify",
                        id=who,
                        recipient=recipient,
                        channel=channel,
                        confirmed=confirmed,
                    )
                    st.success(
                        "The provider accepted the reminder. Delivery is unconfirmed."
                    )
