import streamlit as st

from agent import StudyPlannerAgent
from memory import (
    get_tasks_from_memory,
    clear_memory
)


# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="Study Planner Agent",
    page_icon="🎓",
    layout="wide"
)


# =========================================================
# CSS
# =========================================================

st.markdown(
    """
    <style>

    .title {
        font-size: 42px;
        font-weight: bold;
    }

    .subtitle {
        font-size: 18px;
        color: #777;
        margin-bottom: 25px;
    }

    .task {
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #ddd;
        margin-bottom: 10px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# =========================================================
# HEADER
# =========================================================

st.markdown(
    '<div class="title">🎓 Study Planner Agent</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'AI Agent for planning study tasks around deadlines'
    '</div>',
    unsafe_allow_html=True
)


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.header("⚙️ Controls")

    if st.button(
        "🗑️ Clear Memory",
        use_container_width=True
    ):

        clear_memory()

        st.success("Memory cleared.")

        st.rerun()

    st.divider()

    st.subheader("Agent Process")

    st.write("""
    🧠 Understand request

    ↓

    📋 Read memory

    ↓

    🤖 Decide next action

    ↓

    🔧 Call tool

    ↓

    👀 Observe result

    ↓

    🤖 Decide again
    """)


# =========================================================
# MEMORY
# =========================================================

tasks = get_tasks_from_memory()


# =========================================================
# DASHBOARD
# =========================================================

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "📚 Total Tasks",
        len(tasks)
    )

with col2:

    high_priority = 0

    for task in tasks:

        # Simple display count
        if task.get("status") == "pending":
            high_priority += 1

    st.metric(
        "⏳ Pending",
        high_priority
    )

with col3:

    st.metric(
        "🧠 Memory",
        f"{len(tasks)} tasks"
    )


st.divider()


# =========================================================
# CHAT WITH AGENT
# =========================================================

st.header("🤖 Ask Your Study Agent")

user_request = st.text_area(
    "What do you need help with?",

    placeholder=(
        "Example: I have a C++ exam on 2026-08-27 "
        "and an AI assignment due on 2026-08-26. "
        "Create a study plan."
    ),

    height=120
)


if st.button(
    "🚀 Run Study Agent",
    use_container_width=True
):

    if not user_request.strip():

        st.warning(
            "Please enter a request."
        )

    else:

        try:

            agent = StudyPlannerAgent()

            result = agent.run(
                user_request
            )

            st.session_state[
                "answer"
            ] = result["answer"]

            st.session_state[
                "trace"
            ] = result["trace"]

        except Exception as error:

            st.error(
                "The agent could not complete that request. "
                "Please check the task format and try again."
            )


# =========================================================
# AGENT ANSWER
# =========================================================

if "answer" in st.session_state:

    st.divider()

    st.header("💡 Agent Response")

    st.markdown(
        st.session_state["answer"]
    )


# =========================================================
# AGENT TRACE
# =========================================================

if "trace" in st.session_state:

    st.divider()

    st.header("🔍 Agent Activity")

    for step in st.session_state["trace"]:

        st.write(step)


# =========================================================
# MEMORY DISPLAY
# =========================================================

st.divider()

st.header("🧠 Current Agent Memory")

tasks = get_tasks_from_memory()

if not tasks:

    st.info(
        "No tasks stored in memory."
    )

else:

    for task in tasks:

        st.markdown(
            f"""
            <div class="task">

            <b>📚 {task['name']}</b>

            <br>

            📅 Deadline: {task['due']}

            <br>

            📌 Status: {task['status']}

            </div>
            """,
            unsafe_allow_html=True
        )