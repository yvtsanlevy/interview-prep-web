import streamlit as st
from data.content import CONTENT
import ai_trainer

st.set_page_config(
    page_title="Drone SW Interview Prep",
    page_icon="🚁",
    layout="wide",
    initial_sidebar_state="expanded"
)

TOPICS = [
    {"id": "memory",       "title": "Memory & RAII",        "icon": "🧠", "days": "Day 1–2"},
    {"id": "threading",    "title": "Multithreading",        "icon": "🔀", "days": "Day 3–4"},
    {"id": "realtime",     "title": "Real-Time Patterns",    "icon": "⚡", "days": "Day 5–6"},
    {"id": "linux",        "title": "Linux & Debugging",     "icon": "🐧", "days": "Day 7"},
    {"id": "statemachine", "title": "State Machines",        "icon": "🔄", "days": "Day 8–9"},
    {"id": "pid",          "title": "PID Control",           "icon": "🎯", "days": "Day 8–9"},
    {"id": "mavlink",      "title": "MAVLink & PX4",         "icon": "🛸", "days": "Day 10"},
    {"id": "sysdesign",    "title": "System Design",         "icon": "🏗️", "days": "Day 11–12"},
    {"id": "behavioral",   "title": "Behavioral Q&A",        "icon": "💬", "days": "Day 13–14"},
]

DIFF_LABELS = {
    1: "⭐ 1 — Basic recall",
    2: "⭐⭐ 2 — Applied knowledge",
    3: "⭐⭐⭐ 3 — Production depth",
    4: "⭐⭐⭐⭐ 4 — Senior tradeoffs",
    5: "⭐⭐⭐⭐⭐ 5 — Expert deep-dive",
}

# ── Session state ─────────────────────────────────────────────────────────────

def init():
    if "page"       not in st.session_state: st.session_state.page       = "dashboard"
    if "ai_state"   not in st.session_state: st.session_state.ai_state   = {}
    if "learn_chat" not in st.session_state: st.session_state.learn_chat = {}
    if "code_ex"    not in st.session_state: st.session_state.code_ex    = {}

def _init_code_state(tid):
    if tid not in st.session_state.code_ex:
        st.session_state.code_ex[tid] = {
            "difficulty":        3,
            "exercise":          None,
            "exercise_idx":      0,       # increments per new exercise → fresh widget keys
            "hint_index":        0,
            "hint_text":         "",
            "evaluation":        "",
            "completed_titles":  [],
        }

def _init_ai_state(tid):
    if tid not in st.session_state.ai_state:
        st.session_state.ai_state[tid] = {
            "difficulty":    3,
            "total":         0,
            "correct":       0,
            "streak":        0,
            "wrong_streak":  0,
            "wrong_concepts":[],
            "asked_q_texts": [],
            "current_q":     None,
            "selected":      None,
            "submitted":     False,
            "feedback":      "",
            "chat_history":  [],
            "auto_adapt":    True,
        }

def _init_learn_state(tid):
    if tid not in st.session_state.learn_chat:
        st.session_state.learn_chat[tid] = {
            "messages":    [],
            "suggestions": [],
            "started":     False,
        }

# ── Helpers ───────────────────────────────────────────────────────────────────

def nav(page):
    st.session_state.page = page
    st.rerun()

def ai_badge(tid):
    s = st.session_state.ai_state.get(tid, {})
    t = s.get("total", 0)
    if t == 0:
        return ""
    pct  = int(s["correct"] / t * 100)
    icon = "✅" if pct >= 80 else "🟡" if pct >= 60 else "🔴"
    return f"{icon} {pct}%"

# ── Sidebar ───────────────────────────────────────────────────────────────────

def render_sidebar():
    with st.sidebar:
        st.markdown("## 🚁 Interview Prep")
        st.divider()

        # API key
        key = st.text_input("🔑 Anthropic API Key", value=st.session_state.get("api_key",""),
                            type="password", placeholder="sk-ant-...",
                            help="Get yours at console.anthropic.com")
        if key:
            st.session_state["api_key"] = key
            ai_trainer.set_api_key(key)
            st.caption("✅ Key set")
        else:
            st.caption("⚠️ Enter key to use AI features")

        st.divider()

        ai_correct = sum(s.get("correct",0) for s in st.session_state.ai_state.values())
        ai_total   = sum(s.get("total",  0) for s in st.session_state.ai_state.values())
        overall    = int(ai_correct / ai_total * 100) if ai_total > 0 else 0

        st.progress(overall / 100)
        st.caption(f"Overall: **{overall}%** | {ai_total} questions answered")
        st.divider()

        if st.button("🏠 Dashboard", use_container_width=True,
                     type="primary" if st.session_state.page == "dashboard" else "secondary"):
            nav("dashboard")

        for t in TOPICS:
            badge = ai_badge(t["id"])
            label = f"{t['icon']} {t['title']}"
            if badge:
                label += f"  {badge}"
            if st.button(label, use_container_width=True,
                         type="primary" if st.session_state.page == t["id"] else "secondary",
                         key=f"nav_{t['id']}"):
                nav(t["id"])

# ── Dashboard ─────────────────────────────────────────────────────────────────

def render_dashboard():
    st.title("🚁 Drone SW Interview Prep")
    st.markdown("AI-powered personal trainer. Two modes per topic: **Learn** (AI tutor) and **AI Trainer** (adaptive quiz).")
    st.divider()

    ai_correct = sum(s.get("correct",0) for s in st.session_state.ai_state.values())
    ai_total   = sum(s.get("total",  0) for s in st.session_state.ai_state.values())
    overall    = int(ai_correct / ai_total * 100) if ai_total > 0 else 0
    started    = sum(1 for t in TOPICS
                     if st.session_state.ai_state.get(t["id"],{}).get("total",0) > 0
                     or st.session_state.learn_chat.get(t["id"],{}).get("started", False))

    c1, c2, c3 = st.columns(3)
    c1.metric("Overall Quiz Score", f"{overall}%")
    c2.metric("Topics Active",      f"{started} / {len(TOPICS)}")
    c3.metric("Questions Answered", ai_total)

    st.divider()
    st.markdown("### Topic Progress")

    for t in TOPICS:
        s      = st.session_state.ai_state.get(t["id"], {})
        total  = s.get("total", 0)
        pct    = int(s["correct"] / total * 100) if total > 0 else 0
        diff   = s.get("difficulty", 3)
        lc     = st.session_state.learn_chat.get(t["id"], {})
        msgs   = len(lc.get("messages", []))

        c_icon, c_name, c_bar, c_score, c_info = st.columns([1, 3, 5, 2, 2])
        c_icon.write(t["icon"])
        c_name.write(f"**{t['title']}**")
        c_bar.progress(pct / 100)
        c_score.write(f"{'✅' if pct>=80 else '🟡' if pct>=60 else ('🔴' if total>0 else '⬜')} {pct if total>0 else '—'}{'%' if total>0 else ''}")
        info_parts = []
        if total > 0:
            info_parts.append(f"🧪 {total}q lvl{diff}")
        if msgs > 0:
            info_parts.append(f"📚 {msgs//2} exchanges")
        c_info.caption(" · ".join(info_parts) if info_parts else "not started")

    st.divider()
    st.markdown("### 2-Week Schedule")
    for day, label in [
        ("Day 1–2",   "🧠 Memory & RAII"),
        ("Day 3–4",   "🔀 Multithreading"),
        ("Day 5–6",   "⚡ Real-Time Patterns"),
        ("Day 7",     "🐧 Linux & Debugging"),
        ("Day 8–9",   "🔄 State Machines  +  🎯 PID Control"),
        ("Day 10",    "🛸 MAVLink & PX4"),
        ("Day 11–12", "🏗️ System Design"),
        ("Day 13–14", "💬 Behavioral Q&A"),
    ]:
        a, b = st.columns([2, 8])
        a.markdown(f"`{day}`")
        b.write(label)

# ── Learn Agent ───────────────────────────────────────────────────────────────

def render_learn_agent(topic):
    tid   = topic["id"]
    notes = CONTENT.get(tid, "")
    _init_learn_state(tid)
    lc = st.session_state.learn_chat[tid]

    # Quick-reference notes (collapsible)
    with st.expander("📋 Quick Reference Notes", expanded=not lc["started"]):
        st.markdown(notes)

    st.divider()
    st.markdown("### 🎓 AI Tutor")
    st.caption("Ask anything. The tutor will explain, give drone examples, suggest YouTube videos, and guide you deeper.")

    # Reset button
    if lc["started"]:
        if st.button("🔄 Reset conversation", key=f"learn_reset_{tid}"):
            st.session_state.learn_chat[tid] = {"messages": [], "suggestions": [], "started": False}
            st.rerun()

    # ── Not started yet ──
    if not lc["started"]:
        if st.button("🚀 Start Learning", type="primary", key=f"learn_start_{tid}"):
            lc["started"] = True
            # Show a user-side trigger message (invisible in UI, just to start the chain)
            lc["messages"] = [{"role": "user", "content": "__intro__"}]
            st.rerun()
        return

    # ── Display existing chat history (skip the hidden __intro__ trigger) ──
    visible = [m for m in lc["messages"] if m["content"] != "__intro__"]
    for msg in visible:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # ── Generate response if last message is from user ──
    if lc["messages"] and lc["messages"][-1]["role"] == "user":
        last_msg = lc["messages"][-1]["content"]

        with st.chat_message("assistant"):
            if last_msg == "__intro__":
                def _gen():
                    yield from ai_trainer.stream_tutor_intro(topic["title"], notes)
                response = st.write_stream(_gen())
            else:
                history_for_api = [m for m in lc["messages"][:-1] if m["content"] != "__intro__"]
                def _gen():
                    yield from ai_trainer.stream_tutor_response(
                        last_msg, topic["title"], history_for_api, notes)
                response = st.write_stream(_gen())

        lc["messages"].append({"role": "assistant", "content": response})

        # Fetch suggestion buttons (non-streaming, quick call)
        with st.spinner(""):
            lc["suggestions"] = ai_trainer.get_suggestions(topic["title"], response)

    # ── Suggestion buttons ──
    if lc["suggestions"] and (not lc["messages"] or lc["messages"][-1]["role"] == "assistant"):
        st.markdown("**Explore next:**")
        cols = st.columns(len(lc["suggestions"]))
        for i, (col, sugg) in enumerate(zip(cols, lc["suggestions"])):
            if col.button(sugg, key=f"sugg_{tid}_{len(lc['messages'])}_{i}"):
                lc["messages"].append({"role": "user", "content": sugg})
                lc["suggestions"] = []
                st.rerun()

    # ── Free chat input ──
    user_input = st.chat_input("Ask a question or say 'go deeper on X'…",
                               key=f"learn_input_{tid}")
    if user_input:
        lc["messages"].append({"role": "user", "content": user_input})
        lc["suggestions"] = []
        st.rerun()

# ── AI Trainer (Quiz) ─────────────────────────────────────────────────────────

def render_ai_trainer(topic):
    tid = topic["id"]
    _init_ai_state(tid)
    state = st.session_state.ai_state[tid]

    # Stats
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Questions", state["total"])
    pct = int(state["correct"] / state["total"] * 100) if state["total"] > 0 else 0
    c2.metric("Score", f"{pct}%")
    c3.metric("Difficulty", DIFF_LABELS[state["difficulty"]].split(" — ")[0])
    c4.metric("Streak", f"{'🔥' * min(state['streak'],5)} {state['streak']}")

    # Difficulty controls
    st.divider()
    col_diff, col_auto = st.columns([3, 2])
    with col_diff:
        chosen = st.select_slider(
            "Difficulty", options=[1,2,3,4,5],
            value=state["difficulty"],
            format_func=lambda x: DIFF_LABELS[x],
            key=f"diff_{tid}",
        )
    with col_auto:
        st.markdown("")
        auto = st.checkbox("Auto-adapt", value=state["auto_adapt"],
                           key=f"auto_{tid}",
                           help="Rises after 3 correct, drops after 2 wrong")
        state["auto_adapt"] = auto

    if not auto or state["current_q"] is None:
        if chosen != state["difficulty"]:
            state["difficulty"] = chosen
            if state["current_q"] is not None:
                state.update({"current_q": None, "submitted": False,
                               "selected": None, "feedback": ""})
                st.rerun()

    st.divider()

    # No question yet
    if state["current_q"] is None:
        st.markdown("Unlimited AI-generated questions that adapt to your level.")
        if st.button("🚀 Start AI Training", type="primary", key=f"start_{tid}"):
            with st.spinner("Generating question…"):
                try:
                    state["current_q"] = ai_trainer.generate_question(
                        topic["title"], state["difficulty"],
                        state["wrong_concepts"], state["asked_q_texts"])
                    state.update({"submitted": False, "selected": None, "feedback": ""})
                except Exception as e:
                    st.error(f"API error: {e}")
                    return
            st.rerun()
        return

    q = state["current_q"]

    # Question phase
    if not state["submitted"]:
        st.markdown(f"### Q{state['total']+1}")
        st.markdown(f"**{q['question']}**")
        st.markdown("")
        selected = st.radio("Choose your answer:", q["options"], index=None,
                            key=f"radio_{tid}_{state['total']}")
        st.markdown("")
        if st.button("Submit Answer", type="primary",
                     disabled=(selected is None), key=f"sub_{tid}"):
            is_correct = selected == q["options"][q["correct"]]
            state["selected"]  = selected
            state["submitted"] = True
            state["total"]    += 1

            if is_correct:
                state["correct"]     += 1
                state["streak"]      += 1
                state["wrong_streak"] = 0
                if state["auto_adapt"] and state["streak"] >= 3 and state["difficulty"] < 5:
                    state["difficulty"] += 1
                    state["streak"]      = 0
                    st.toast(f"Level up → difficulty {state['difficulty']}/5 🚀", icon="⬆️")
            else:
                state["streak"]        = 0
                state["wrong_streak"] += 1
                if q.get("concept"):
                    state["wrong_concepts"].append(q["concept"])
                if state["auto_adapt"] and state["wrong_streak"] >= 2 and state["difficulty"] > 1:
                    state["difficulty"]   -= 1
                    state["wrong_streak"]  = 0
                    st.toast(f"Difficulty stepped down to {state['difficulty']}/5", icon="⬇️")

            state["asked_q_texts"].append(q["question"])
            st.rerun()

    # Feedback phase
    else:
        is_correct  = state["selected"] == q["options"][q["correct"]]
        correct_ans = q["options"][q["correct"]]

        if is_correct:
            st.success(f"✅ Correct! **{correct_ans}**")
        else:
            st.error(f"❌ Wrong. You chose: *{state['selected']}*")
            st.success(f"Correct answer: **{correct_ans}**")

        st.markdown("")

        if not state["feedback"]:
            with st.chat_message("assistant"):
                feedback = st.write_stream(
                    ai_trainer.stream_feedback(
                        q["question"], state["selected"],
                        correct_ans, is_correct, topic["title"]))
            state["feedback"] = feedback
        else:
            with st.chat_message("assistant"):
                st.markdown(state["feedback"])

        if not is_correct and state["wrong_streak"] == 0 and len(state["wrong_concepts"]) >= 2:
            with st.expander("📚 Quick lesson on your weak spots"):
                st.write_stream(
                    ai_trainer.stream_weak_area_lesson(
                        state["wrong_concepts"], topic["title"]))

        st.divider()
        if st.button("Next Question →", type="primary",
                     key=f"next_{tid}_{state['total']}"):
            with st.spinner("Generating next question…"):
                try:
                    state["current_q"] = ai_trainer.generate_question(
                        topic["title"], state["difficulty"],
                        state["wrong_concepts"], state["asked_q_texts"])
                    state.update({"submitted": False, "selected": None, "feedback": ""})
                except Exception as e:
                    st.error(f"API error: {e}")
                    return
            st.rerun()

        # Quiz follow-up chat
        st.divider()
        st.markdown("#### 💬 Ask a follow-up question")
        for msg in state["chat_history"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        # Stream response if last message is from user (separate render from input detection)
        if state["chat_history"] and state["chat_history"][-1]["role"] == "user":
            perf = (f"{state['correct']}/{state['total']} correct, "
                    f"difficulty {state['difficulty']}/5")
            with st.chat_message("assistant"):
                resp = st.write_stream(
                    ai_trainer.stream_chat(
                        state["chat_history"][-1]["content"],
                        topic["title"],
                        state["chat_history"][:-1],
                        perf))
            state["chat_history"].append({"role": "assistant", "content": resp or ""})

        user_msg = st.chat_input("e.g. 'explain this with a drone example'",
                                 key=f"quiz_chat_{tid}")
        if user_msg:
            state["chat_history"].append({"role": "user", "content": user_msg})
            st.rerun()

# ── Code Exercise ─────────────────────────────────────────────────────────────

_CODE_DIFF_LABELS = {
    1: "⭐ 1 — Fill in one method",
    2: "⭐⭐ 2 — Fill in 2-3 methods",
    3: "⭐⭐⭐ 3 — Implement full class",
    4: "⭐⭐⭐⭐ 4 — Design + implement",
    5: "⭐⭐⭐⭐⭐ 5 — Multi-class system",
}

def render_code_exercise(topic):
    tid = topic["id"]
    _init_code_state(tid)
    s = st.session_state.code_ex[tid]

    # ── Difficulty + Generate ──────────────────────────────────────────────────
    col_diff, col_btn = st.columns([4, 2])
    with col_diff:
        chosen = st.select_slider(
            "Difficulty",
            options=[1, 2, 3, 4, 5],
            value=s["difficulty"],
            format_func=lambda x: _CODE_DIFF_LABELS[x],
            key=f"code_diff_{tid}",
        )
        s["difficulty"] = chosen

    with col_btn:
        st.markdown("&nbsp;", unsafe_allow_html=True)
        gen_label = "🎲 New Exercise" if s["exercise"] else "🚀 Generate Exercise"
        if st.button(gen_label, type="primary", key=f"gen_{tid}"):
            with st.spinner("Generating exercise…"):
                try:
                    ex = ai_trainer.generate_exercise(
                        topic["title"], s["difficulty"], s["completed_titles"])
                    s["exercise"]     = ex
                    s["exercise_idx"] += 1
                    s["hint_index"]   = 0
                    s["hint_text"]    = ""
                    s["evaluation"]   = ""
                    # Clear previous editor contents
                    h_key   = f"code_h_{tid}_{s['exercise_idx']}"
                    cpp_key = f"code_cpp_{tid}_{s['exercise_idx']}"
                    st.session_state[h_key]   = ex["h_file"]
                    st.session_state[cpp_key] = ex["cpp_file"]
                except Exception as e:
                    st.error(f"API error: {e}")
                    return
            st.rerun()

    if s["exercise"] is None:
        st.info("Click **Generate Exercise** to get a coding task tailored to this topic and difficulty.")
        return

    ex  = s["exercise"]
    idx = s["exercise_idx"]

    # ── Task description ───────────────────────────────────────────────────────
    st.divider()
    st.markdown(f"### 📋 {ex['title']}")
    st.markdown(ex["description"])

    if ex.get("requirements"):
        st.markdown("**Requirements:**")
        for r in ex["requirements"]:
            st.markdown(f"- {r}")

    if ex.get("test_description"):
        st.caption(f"✅ How to verify: {ex['test_description']}")

    # ── Code editors ──────────────────────────────────────────────────────────
    st.divider()

    h_key   = f"code_h_{tid}_{idx}"
    cpp_key = f"code_cpp_{tid}_{idx}"

    # Initialise editor content if not already set
    if h_key not in st.session_state:
        st.session_state[h_key]   = ex["h_file"]
    if cpp_key not in st.session_state:
        st.session_state[cpp_key] = ex["cpp_file"]

    fname = ex.get("filename", "solution")
    col_h, col_cpp = st.columns(2)

    with col_h:
        st.markdown(f"**`{fname}.h`**")
        st.text_area("h_editor", key=h_key, height=460,
                     label_visibility="collapsed")

    with col_cpp:
        st.markdown(f"**`{fname}.cpp`**")
        st.text_area("cpp_editor", key=cpp_key, height=460,
                     label_visibility="collapsed")

    # ── Action buttons ─────────────────────────────────────────────────────────
    st.divider()
    b1, b2, b3 = st.columns(3)

    check_clicked = b1.button("✅ Check My Code", type="primary",  key=f"check_{tid}_{idx}")
    hint_clicked  = b2.button("💡 Get a Hint",                     key=f"hint_{tid}_{idx}")
    reset_clicked = b3.button("↩️ Reset to Skeleton",              key=f"reset_{tid}_{idx}")

    if reset_clicked:
        st.session_state[h_key]   = ex["h_file"]
        st.session_state[cpp_key] = ex["cpp_file"]
        s["evaluation"] = ""
        st.rerun()

    if hint_clicked:
        with st.spinner("Thinking of a hint…"):
            hint = ""
            placeholder = st.empty()
            for chunk in ai_trainer.stream_hint(
                    ex,
                    st.session_state[h_key],
                    st.session_state[cpp_key],
                    s["hint_index"]):
                hint += chunk
                placeholder.info(f"💡 **Hint {s['hint_index']+1}:** {hint}")
            s["hint_text"]  = hint
            s["hint_index"] = s["hint_index"] + 1

    elif s["hint_text"]:
        st.info(f"💡 **Last hint:** {s['hint_text']}")

    if check_clicked:
        s["evaluation"] = ""
        st.markdown("### 📊 Code Review")
        eval_text = st.write_stream(
            ai_trainer.stream_evaluate_code(
                ex,
                st.session_state[h_key],
                st.session_state[cpp_key],
                topic["title"],
            )
        )
        s["evaluation"] = eval_text
        if ex["title"] not in s["completed_titles"]:
            s["completed_titles"].append(ex["title"])

    elif s["evaluation"]:
        st.markdown("### 📊 Code Review")
        st.markdown(s["evaluation"])

    # Completed count
    if s["completed_titles"]:
        st.caption(f"Exercises completed this session: {len(s['completed_titles'])}")


# ── Topic page ────────────────────────────────────────────────────────────────

def render_topic(topic):
    st.title(f"{topic['icon']} {topic['title']}")
    st.caption(f"Scheduled: {topic['days']}")
    st.divider()

    tab_learn, tab_trainer, tab_code = st.tabs(["📚 Learn", "🤖 AI Trainer", "💻 Code"])
    with tab_learn:
        render_learn_agent(topic)
    with tab_trainer:
        render_ai_trainer(topic)
    with tab_code:
        render_code_exercise(topic)

# ── Main ──────────────────────────────────────────────────────────────────────

init()

if st.session_state.get("api_key"):
    ai_trainer.set_api_key(st.session_state["api_key"])

render_sidebar()

page = st.session_state.page
if page == "dashboard":
    render_dashboard()
else:
    topic = next((t for t in TOPICS if t["id"] == page), None)
    render_topic(topic) if topic else render_dashboard()
