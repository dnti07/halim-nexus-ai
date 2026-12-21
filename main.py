"""Streamlit entry point. Public visitors never open the shared SQLite file."""

import os
import sqlite3

import streamlit as st

import studio
from app.dashboards import student_dashboard, teacher_dashboard, parent_dashboard

PUBLIC = "https://dnti07.github.io/resume/studio/halim.html"
st.set_page_config(page_title="Halim Nexus AI", page_icon="✦", layout="wide")


def sign_out():
    st.session_state.clear()
    st.rerun()


def request(action, **fields):
    result = studio.dispatch(
        dict(fields, action=action, access=st.session_state.get("credential", ""))
    )
    if result.get("locked"):
        sign_out()
    if "error" in result:
        st.error(result["error"])
        st.stop()
    return result


def save(action, message, **fields):
    request(action, **fields)
    st.session_state.flash = message
    st.rerun()


def private_room():
    studio.initialize()
    if not st.session_state.get("credential"):
        st.title("Halim Nexus AI")
        st.caption("Private classroom · Version 3")
        with st.form("unlock", clear_on_submit=True):
            code = st.text_input(
                "Teacher, learner or guardian code", type="password", max_chars=512
            )
            if st.form_submit_button("Open classroom"):
                if studio.dispatch({"action": "load", "access": code.strip()}).get(
                    "locked"
                ):
                    st.error("Check your access code.")
                else:
                    st.session_state.credential = code.strip()
                    st.rerun()
        st.link_button("Open the public AI tutor", PUBLIC + "#tutor")
        return
    data = request("load")
    role = data["role"]
    students = {s["id"]: s for s in data["students"]}
    with st.sidebar:
        st.header("Halim Nexus AI")
        st.caption("Teacher" if role == "owner" else role.title())
        if st.button("Sign out"):
            sign_out()
        if students:
            who = st.selectbox(
                "Learner",
                list(students),
                format_func=lambda k: f"{students[k]['name']} · #{k}",
            )
            if st.session_state.get("last_student") != who:
                st.session_state.pop("conversation", None)
                st.session_state.last_student = who
        else:
            who = None
        if role == "owner" and students:
            role = st.radio("Workspace", ["Teacher", "Student", "Guardian"]).lower()
        st.link_button("Open the browser tutor", PUBLIC + "#tutor")
        st.caption(
            "The public tutor runs separately. Your register stays on this server."
        )
    if message := st.session_state.pop("flash", None):
        st.success(message)
    if role in ("teacher", "owner"):
        teacher_dashboard.show(data, who, request, save)
    elif role == "student":
        student_dashboard.show(data, who, request, save)
    else:
        parent_dashboard.show(data, who)


if os.environ.get("HALIM_TEACHER_CODE"):
    try:
        private_room()
    except (ValueError, KeyError, TypeError):
        st.error(
            "Check the classroom configuration and form fields. Teacher codes need at least 16 characters."
        )
    except (OSError, sqlite3.Error):
        st.error(
            "The register could not be opened or saved. Check the data folder, then retry."
        )
else:
    st.link_button("Open Halim Nexus in a full window ↗", PUBLIC)
    st.iframe(PUBLIC, height=1150, alt="Halim Nexus · browser classroom and AI tutor")
