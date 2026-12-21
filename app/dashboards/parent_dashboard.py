"""Read-only reports. Scope is established in studio.dispatch before rendering."""

import streamlit as st


def show(data, who):
    learner = next(s for s in data["students"] if s["id"] == who)
    attempts = [r for r in data["results"] if r["id"] == who]
    attendance = [r for r in data["attendance"] if r["id"] == who]
    tasks = [r for r in data["assignments"] if r["id"] == who]
    points = sum(r["score"] for r in attempts)
    total = sum(r["total"] for r in attempts)
    st.title("Guardian report")
    st.text(f"{learner['name']} · Class {learner['grade']}{learner['section']}")
    a, b, c = st.columns(3)
    a.metric("Points", f"{points}/{total}" if total else "—")
    b.metric(
        "Present / recorded",
        f"{sum(r['status'] == 'Present' for r in attendance)}/{len(attendance)}"
        if attendance
        else "—",
    )
    c.metric("Open assignments", sum(not t["completed"] for t in tasks))
    lines = ["Halim Nexus · guardian report", learner["name"]]
    for title, items in (
        (
            "Assignments",
            [
                f"{x['topic']} · {'Completed' if x['completed'] else 'Due ' + x['due']} · {x['instruction']}"
                for x in tasks
            ],
        ),
        (
            "Grades",
            [
                f"{r['day']} · {r['topic']} · {r['score']}/{r['total']}"
                for r in attempts
            ],
        ),
        ("Attendance", [f"{a['day']} · {a['status']}" for a in attendance]),
    ):
        st.subheader(title)
        body = "\n".join(items) or "No records yet."
        st.text(body)
        lines.extend(["", title, body])
    st.download_button(
        "Download report",
        "\n".join(lines).encode("utf8"),
        "halim-report.txt",
        mime="text/plain",
    )
