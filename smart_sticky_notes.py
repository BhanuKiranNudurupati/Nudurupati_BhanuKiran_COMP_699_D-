
######  pip install streamlit plotly pandas numpy

import streamlit as st
import json
import os
import hashlib
import uuid
from datetime import datetime, date, timedelta
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import time

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"

st.set_page_config(
    page_title="Smart Sticky Notes",
    page_icon="",
    layout="wide",
)

USERS_FILE = "ssn_users.json"
TASKS_FILE = "ssn_tasks.json"
RULES_FILE = "ssn_rules.json"

DEFAULT_RULES = {
    "deadline_thresholds": [
        {"days_remaining": 1, "escalation": 50},
        {"days_remaining": 3, "escalation": 35},
        {"days_remaining": 7, "escalation": 20},
        {"days_remaining": 14, "escalation": 10},
        {"days_remaining": 30, "escalation": 5}
    ],
    "category_weights": {
        "Urgent": 40,
        "Work": 30,
        "Academic": 25,
        "Personal": 15
    },
    "aging_params": {
        "threshold_days": 7,
        "increment_per_threshold": 5,
        "max_aging_bonus": 30
    }
}

CATEGORY_COLORS = {
    "Urgent": "#ff4757",
    "Work": "#3742fa",
    "Academic": "#2ed573",
    "Personal": "#ffa502"
}

PRIORITY_COLORS = {
    "High": "#ff4757",
    "Medium": "#ffa502",
    "Low": "#2ed573"
}

def load_json(filepath, default):
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            return json.load(f)
    return default

def save_json(filepath, data):
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2, default=str)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def load_users():
    return load_json(USERS_FILE, {})

def save_users(users):
    save_json(USERS_FILE, users)

def load_tasks():
    return load_json(TASKS_FILE, [])

def save_tasks(tasks):
    save_json(TASKS_FILE, tasks)

def load_rules():
    return load_json(RULES_FILE, DEFAULT_RULES)

def save_rules(rules):
    save_json(RULES_FILE, rules)

def register_user(username, password, role="user"):
    users = load_users()
    if username in users:
        return False, "Username already exists."
    users[username] = {
        "password": hash_password(password),
        "role": role,
        "created_at": str(datetime.now())
    }
    save_users(users)
    return True, "Registration successful."

def authenticate_user(username, password):
    users = load_users()
    if username not in users:
        return False, None
    if users[username]["password"] == hash_password(password):
        return True, users[username]["role"]
    return False, None

def calculate_deadline_score(due_date_str, rules):
    if not due_date_str:
        return 0
    try:
        due = datetime.strptime(str(due_date_str), "%Y-%m-%d").date()
        today = date.today()
        days_remaining = (due - today).days
        thresholds = sorted(rules["deadline_thresholds"], key=lambda x: x["days_remaining"])
        for t in thresholds:
            if days_remaining <= t["days_remaining"]:
                return t["escalation"]
        return 0
    except:
        return 0

def calculate_category_score(category, rules):
    return rules["category_weights"].get(category, 10)

def calculate_aging_score(created_at_str, completed, rules):
    if completed:
        return 0
    try:
        created = datetime.strptime(str(created_at_str)[:19], "%Y-%m-%d %H:%M:%S")
        age_days = (datetime.now() - created).days
        params = rules["aging_params"]
        threshold = params["threshold_days"]
        increment = params["increment_per_threshold"]
        max_bonus = params["max_aging_bonus"]
        if age_days < threshold:
            return 0
        periods = age_days // threshold
        score = min(periods * increment, max_bonus)
        return score
    except:
        return 0

def compute_composite_score(task, rules):
    if task.get("override_active", False):
        mapping = {"High": 85, "Medium": 50, "Low": 20}
        return mapping.get(task.get("override_classification", "Low"), 20)
    base = task.get("user_priority_score", 10)
    deadline_s = calculate_deadline_score(task.get("due_date"), rules)
    category_s = calculate_category_score(task.get("category"), rules)
    aging_s = calculate_aging_score(task.get("created_at"), task.get("completed", False), rules)
    total = base + deadline_s + category_s + aging_s
    return min(total, 100)

def assign_classification(score):
    if score >= 65:
        return "High"
    elif score >= 35:
        return "Medium"
    return "Low"

def recalculate_all_tasks(tasks, rules):
    for task in tasks:
        score = compute_composite_score(task, rules)
        task["composite_score"] = score
        if not task.get("override_active", False):
            task["priority_classification"] = assign_classification(score)
    tasks.sort(key=lambda x: x["composite_score"], reverse=True)
    return tasks

def get_user_tasks(tasks, username):
    return [t for t in tasks if t.get("owner") == username]

def apply_custom_css():
    st.markdown("""
    <style>

    html, body, .stApp {
        background-color: #f5f6f8;
        color: #111827;
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    h1, h2, h3 {
        color: #111827;
        font-weight: 600;
    }

    .stButton > button {
        background: #111827;
        color: white;
        border-radius: 8px;
        border: none;
    }

    .stButton > button:hover {
        background: #374151;
    }

    input, textarea {
        background: white !important;
        color: #111827 !important;
    }

    </style>
    """, unsafe_allow_html=True)

def render_hero_header():
    st.markdown("""
    <div style="
        padding: 2.5rem 2rem 1.5rem 2rem;
        background: linear-gradient(135deg, rgba(124,58,237,0.15) 0%, rgba(0,245,212,0.08) 100%);
        border: 1px solid rgba(124,58,237,0.25);
        border-radius: 16px;
        margin-bottom: 2rem;
        position: relative;
        overflow: hidden;
    ">
        <div style="
            position: absolute;
            top: -40px; right: -40px;
            width: 200px; height: 200px;
            background: radial-gradient(circle, rgba(0,245,212,0.15), transparent 70%);
            border-radius: 50%;
        "></div>
        <div style="
            position: absolute;
            bottom: -60px; left: 10%;
            width: 300px; height: 150px;
            background: radial-gradient(ellipse, rgba(124,58,237,0.12), transparent 70%);
        "></div>
        <div style="font-family: 'Space Mono', monospace; font-size: 0.7rem; color: #00f5d4; letter-spacing: 0.2em; text-transform: uppercase; margin-bottom: 0.5rem;">
            RULE-BASED TASK INTELLIGENCE
        </div>
        <h1 style="font-family: 'Syne', sans-serif; font-size: 2.8rem; font-weight: 800; margin: 0; color: #111827; line-height: 1.1;">
            Smart Sticky Notes
        </h1>
        <p style="font-family: 'Space Mono', monospace; font-size: 0.8rem; color: #4b5563; margin-top: 0.6rem; line-height: 1.6;">
            Dynamic prioritization powered by deadline proximity, category weighting &amp; task aging rules
        </p>
    </div>
    """, unsafe_allow_html=True)

def render_task_card_html(task, idx):
    priority = task.get("priority_classification", "Low")
    score = task.get("composite_score", 0)
    cat = task.get("category", "Personal")
    override = task.get("override_active", False)
    completed = task.get("completed", False)
    due = task.get("due_date", "N/A")
    desc = task.get("description", "")
    title = task.get("title", "Untitled")

    p_color = PRIORITY_COLORS.get(priority, "#2ed573")
    c_color = CATEGORY_COLORS.get(cat, "#4b5563")

    today = date.today()
    days_left = None
    urgency_label = ""
    if due and due != "N/A":
        try:
            d = datetime.strptime(str(due), "%Y-%m-%d").date()
            days_left = (d - today).days
            if days_left < 0:
                urgency_label = "OVERDUE"
            elif days_left == 0:
                urgency_label = "DUE TODAY"
            elif days_left <= 3:
                urgency_label = f"{days_left}D LEFT"
        except:
            pass

    opacity = "0.55" if completed else "1"
    strike = "line-through" if completed else "none"
    override_badge = '<span style="font-family:Space Mono,monospace;font-size:0.6rem;background:rgba(244,63,94,0.2);color:#f43f5e;padding:2px 8px;border-radius:4px;border:1px solid rgba(244,63,94,0.3);margin-left:8px;">OVERRIDDEN</span>' if override else ""
    completed_badge = '<span style="font-family:Space Mono,monospace;font-size:0.6rem;background:rgba(46,213,115,0.15);color:#2ed573;padding:2px 8px;border-radius:4px;border:1px solid rgba(46,213,115,0.3);margin-left:8px;">DONE</span>' if completed else ""
    overdue_badge = f'<span style="font-family:Space Mono,monospace;font-size:0.6rem;background:rgba(255,71,87,0.2);color:#ff4757;padding:2px 8px;border-radius:4px;border:1px solid rgba(255,71,87,0.3);margin-left:8px;">{urgency_label}</span>' if urgency_label and not completed else ""

    score_bar_color = p_color
    score_pct = min(score, 100)

    card_html = f"""
    <div style="
        background: #ffffff;
        border: 1px solid rgba(255,255,255,0.07);
        border-left: 4px solid {p_color};
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        margin-bottom: 0.75rem;
        opacity: {opacity};
        transition: all 0.2s ease;
        position: relative;
        overflow: hidden;
    ">
        <div style="
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 1px;
            background: linear-gradient(90deg, {p_color}44, transparent);
        "></div>
        <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 0.6rem;">
            <div style="flex: 1;">
                <div style="
                    font-family: 'Syne', sans-serif;
                    font-size: 1rem;
                    font-weight: 700;
                    color: #111827;
                    text-decoration: {strike};
                    margin-bottom: 0.2rem;
                    line-height: 1.3;
                ">
                    {title}
                    {override_badge}{completed_badge}{overdue_badge}
                </div>
                <div style="font-family: 'Space Mono', monospace; font-size: 0.75rem; color: #4b5563; line-height: 1.5;">
                    {desc[:120] + ("..." if len(desc) > 120 else "")}
                </div>
            </div>
            <div style="text-align: right; margin-left: 1rem; flex-shrink: 0;">
                <div style="
                    font-family: 'Syne', sans-serif;
                    font-size: 1.6rem;
                    font-weight: 800;
                    color: {p_color};
                    line-height: 1;
                ">{int(score)}</div>
                <div style="font-family: 'Space Mono', monospace; font-size: 0.6rem; color: #6b7280; text-transform: uppercase;">SCORE</div>
            </div>
        </div>
        <div style="display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.8rem; align-items: center;">
            <span style="
                font-family: 'Space Mono', monospace;
                font-size: 0.65rem;
                background: {p_color}22;
                color: {p_color};
                padding: 3px 10px;
                border-radius: 20px;
                border: 1px solid {p_color}44;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                font-weight: 700;
            ">{priority}</span>
            <span style="
                font-family: 'Space Mono', monospace;
                font-size: 0.65rem;
                background: {c_color}22;
                color: {c_color};
                padding: 3px 10px;
                border-radius: 20px;
                border: 1px solid {c_color}44;
                text-transform: uppercase;
                letter-spacing: 0.08em;
            ">{cat}</span>
            <span style="
                font-family: 'Space Mono', monospace;
                font-size: 0.65rem;
                color: #6b7280;
                margin-left: auto;
            ">Due: {due}</span>
        </div>
        <div style="
            height: 4px;
            background: rgba(255,255,255,0.05);
            border-radius: 2px;
            overflow: hidden;
        ">
            <div style="
                height: 100%;
                width: {score_pct}%;
                background: linear-gradient(90deg, {score_bar_color}99, {score_bar_color});
                border-radius: 2px;
                transition: width 0.5s ease;
            "></div>
        </div>
    </div>
    """
    return card_html

def render_stat_card(label, value, sub="", color="#00f5d4"):
    return f"""
    <div style="
        background: #ffffff;
        border: 1px solid rgba(255,255,255,0.07);
        border-top: 3px solid {color};
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        text-align: center;
        height: 100%;
    ">
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#6b7280;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:0.4rem;">{label}</div>
        <div style="font-family:'Syne',sans-serif;font-size:2.2rem;font-weight:800;color:{color};line-height:1;">{value}</div>
        <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#4b5563;margin-top:0.3rem;">{sub}</div>
    </div>
    """

def render_section_title(title, subtitle=""):
    st.markdown(f"""
    <div style="margin: 1.5rem 0 1rem 0;">
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;letter-spacing:0.15em;text-transform:uppercase;margin-bottom:0.2rem;">MODULE</div>
        <h2 style="font-family:'Syne',sans-serif;font-size:1.5rem;font-weight:800;color:#111827;margin:0;">{title}</h2>
        {f'<p style="font-family:Space Mono,monospace;font-size:0.75rem;color:#4b5563;margin-top:0.3rem;">{subtitle}</p>' if subtitle else ''}
    </div>
    """, unsafe_allow_html=True)

def render_divider():
    st.markdown('<hr style="border:none;border-top:1px solid rgba(255,255,255,0.07);margin:1.5rem 0;">', unsafe_allow_html=True)

def login_register_page():

    st.markdown("## Smart Sticky Notes")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Login")
        u = st.text_input("Username", key="login_u")
        p = st.text_input("Password", type="password", key="login_p")

        if st.button("Login", use_container_width=True):
            ok, role = authenticate_user(u, p)
            if ok:
                st.session_state["logged_in"] = True
                st.session_state["username"] = u
                st.session_state["role"] = role
                st.rerun()
            else:
                st.error("Invalid credentials")

    with col2:
        st.markdown("### Register")
        ru = st.text_input("New Username", key="reg_u")
        rp = st.text_input("Password", type="password", key="reg_p")
        rr = st.selectbox("Role", ["user", "rule_manager"])

        if st.button("Create Account", use_container_width=True):
            ok, msg = register_user(ru, rp, rr)
            if ok:
                st.success("Account created. Please login.")
            else:
                st.error(msg)

def dashboard_page():
    render_section_title("Dashboard", "Real-time overview of your task intelligence system")

    username = st.session_state["username"]
    rules = load_rules()
    all_tasks = load_tasks()
    all_tasks = recalculate_all_tasks(all_tasks, rules)
    save_tasks(all_tasks)
    tasks = get_user_tasks(all_tasks, username)

    total = len(tasks)
    high = sum(1 for t in tasks if t.get("priority_classification") == "High")
    medium = sum(1 for t in tasks if t.get("priority_classification") == "Medium")
    low = sum(1 for t in tasks if t.get("priority_classification") == "Low")
    completed = sum(1 for t in tasks if t.get("completed", False))
    overdue = 0
    for t in tasks:
        if t.get("due_date") and not t.get("completed"):
            try:
                d = datetime.strptime(str(t["due_date"]), "%Y-%m-%d").date()
                if d < date.today():
                    overdue += 1
            except:
                pass

    col1, col2, col3, col4, col5 = st.columns(5)
    stats = [
        (col1, "Total Tasks", str(total), "all categories", "#00f5d4"),
        (col2, "High Priority", str(high), "need attention", "#ff4757"),
        (col3, "Medium", str(medium), "on track", "#ffa502"),
        (col4, "Completed", str(completed), "finished tasks", "#2ed573"),
        (col5, "Overdue", str(overdue), "past deadline", "#f43f5e"),
    ]
    for col, label, val, sub, color in stats:
        with col:
            st.markdown(render_stat_card(label, val, sub, color), unsafe_allow_html=True)

    render_divider()

    col_left, col_right = st.columns([3, 2])

    with col_left:
        render_section_title("Priority Distribution", "Score spread across all your tasks")
        if tasks:
            scores = [t.get("composite_score", 0) for t in tasks]
            labels = [t.get("title", "Untitled")[:20] for t in tasks]
            classifications = [t.get("priority_classification", "Low") for t in tasks]
            color_map = {"High": "#ff4757", "Medium": "#ffa502", "Low": "#2ed573"}
            bar_colors = [color_map.get(c, "#2ed573") for c in classifications]

            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=labels,
                y=scores,
                marker=dict(
                    color=bar_colors,
                    line=dict(width=0),
                    opacity=0.85
                ),
                hovertemplate="<b>%{x}</b><br>Score: %{y}<extra></extra>",
            ))
            fig.add_hline(y=65, line_dash="dot", line_color="rgba(255,71,87,0.3)", annotation_text="High threshold", annotation_font_color="#ff4757", annotation_font_size=10)
            fig.add_hline(y=35, line_dash="dot", line_color="rgba(255,71,87,0.3)", annotation_text="Medium threshold", annotation_font_color="#ffa502", annotation_font_size=10)
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(22,22,31,0.6)",
                font_family="Space Mono",
                font_color="#4b5563",
                xaxis=dict(showgrid=False, tickfont=dict(size=9), title=""),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", range=[0, 105], title="Composite Score"),
                margin=dict(t=10, b=10, l=40, r=10),
                height=280,
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.markdown("""
            <div style="
                text-align:center;
                padding:3rem;
                background:#ffffff;
                border:1px solid rgba(255,255,255,0.07);
                border-radius:12px;
                color:#6b7280;
                font-family:Space Mono,monospace;
                font-size:0.75rem;
            ">
                No tasks yet. Create your first task.
            </div>
            """, unsafe_allow_html=True)

    with col_right:
        render_section_title("By Category", "Task count per category")
        if tasks:
            cats = {}
            for t in tasks:
                c = t.get("category", "Personal")
                cats[c] = cats.get(c, 0) + 1
            labels_c = list(cats.keys())
            vals_c = list(cats.values())
            colors_c = [CATEGORY_COLORS.get(l, "#4b5563") for l in labels_c]

            fig2 = go.Figure(go.Pie(
                labels=labels_c,
                values=vals_c,
                hole=0.6,
                marker=dict(colors=colors_c, line=dict(color="#0a0a0f", width=3)),
                textfont=dict(family="Space Mono", size=10),
                hovertemplate="<b>%{label}</b><br>%{value} tasks<extra></extra>",
            ))
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Space Mono",
                font_color="#4b5563",
                legend=dict(font=dict(size=10), bgcolor="rgba(0,0,0,0)"),
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                annotations=[dict(
                    text=f"<b>{total}</b><br>tasks",
                    x=0.5, y=0.5,
                    font=dict(size=14, color="#111827", family="Syne"),
                    showarrow=False
                )]
            )
            st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
        else:
            st.markdown("""
            <div style="
                text-align:center;padding:3rem;
                background:#ffffff;border:1px solid rgba(255,255,255,0.07);
                border-radius:12px;color:#6b7280;
                font-family:Space Mono,monospace;font-size:0.75rem;
            ">No tasks yet.</div>
            """, unsafe_allow_html=True)

    render_divider()
    render_section_title("Top Priority Tasks", "Your most urgent tasks right now")
    high_tasks = [t for t in tasks if t.get("priority_classification") == "High" and not t.get("completed")]
    high_tasks = sorted(high_tasks, key=lambda x: x.get("composite_score", 0), reverse=True)[:5]
    if high_tasks:
        for t in high_tasks:
            st.markdown(render_task_card_html(t, 0), unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="
            text-align:center;padding:2rem;
            background:#ffffff;border:1px solid rgba(255,255,255,0.07);
            border-radius:12px;color:#6b7280;
            font-family:Space Mono,monospace;font-size:0.75rem;
        ">
            No high-priority tasks. You are on top of things.
        </div>
        """, unsafe_allow_html=True)

def my_tasks_page():
    render_section_title("My Tasks", "Full task list with priority management")

    username = st.session_state["username"]
    rules = load_rules()
    all_tasks = load_tasks()
    all_tasks = recalculate_all_tasks(all_tasks, rules)
    save_tasks(all_tasks)
    tasks = get_user_tasks(all_tasks, username)

    col_f1, col_f2, col_f3, col_f4 = st.columns(4)
    with col_f1:
        filter_priority = st.selectbox("Priority Filter", ["All", "High", "Medium", "Low"], key="filter_pri")
    with col_f2:
        filter_cat = st.selectbox("Category Filter", ["All", "Urgent", "Work", "Academic", "Personal"], key="filter_cat")
    with col_f3:
        filter_status = st.selectbox("Status Filter", ["All", "Pending", "Completed", "Overdue", "Overridden"], key="filter_stat")
    with col_f4:
        sort_by = st.selectbox("Sort By", ["Score (High-Low)", "Score (Low-High)", "Due Date", "Created Date", "Category"], key="sort_by")

    filtered = tasks[:]
    if filter_priority != "All":
        filtered = [t for t in filtered if t.get("priority_classification") == filter_priority]
    if filter_cat != "All":
        filtered = [t for t in filtered if t.get("category") == filter_cat]
    if filter_status == "Pending":
        filtered = [t for t in filtered if not t.get("completed", False)]
    elif filter_status == "Completed":
        filtered = [t for t in filtered if t.get("completed", False)]
    elif filter_status == "Overdue":
        filtered_ov = []
        for t in filtered:
            if t.get("due_date") and not t.get("completed"):
                try:
                    d = datetime.strptime(str(t["due_date"]), "%Y-%m-%d").date()
                    if d < date.today():
                        filtered_ov.append(t)
                except:
                    pass
        filtered = filtered_ov
    elif filter_status == "Overridden":
        filtered = [t for t in filtered if t.get("override_active", False)]

    if sort_by == "Score (High-Low)":
        filtered.sort(key=lambda x: x.get("composite_score", 0), reverse=True)
    elif sort_by == "Score (Low-High)":
        filtered.sort(key=lambda x: x.get("composite_score", 0))
    elif sort_by == "Due Date":
        filtered.sort(key=lambda x: str(x.get("due_date", "9999-12-31")))
    elif sort_by == "Created Date":
        filtered.sort(key=lambda x: str(x.get("created_at", "")), reverse=True)
    elif sort_by == "Category":
        filtered.sort(key=lambda x: x.get("category", ""))

    st.markdown(f"""
    <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#6b7280;margin:0.5rem 0 1rem 0;">
        Showing {len(filtered)} of {len(tasks)} tasks
    </div>
    """, unsafe_allow_html=True)

    if not filtered:
        st.markdown("""
        <div style="
            text-align:center;padding:3rem;
            background:#ffffff;border:1px solid rgba(255,255,255,0.07);
            border-radius:12px;color:#6b7280;
            font-family:Space Mono,monospace;font-size:0.75rem;
        ">
            No tasks match the current filters.
        </div>
        """, unsafe_allow_html=True)
        return

    for i, task in enumerate(filtered):
        st.markdown(render_task_card_html(task, i), unsafe_allow_html=True)

        tid = task["id"]
        with st.expander(f"Manage: {task.get('title','')[:40]}", expanded=False):
            tab_view, tab_edit, tab_override, tab_delete = st.tabs(["DETAILS", "EDIT", "PRIORITY", "DELETE"])

            with tab_view:
                score_components = {}
                if not task.get("override_active"):
                    score_components["User Priority"] = task.get("user_priority_score", 10)
                    score_components["Deadline"] = calculate_deadline_score(task.get("due_date"), rules)
                    score_components["Category"] = calculate_category_score(task.get("category"), rules)
                    score_components["Aging"] = calculate_aging_score(task.get("created_at"), task.get("completed"), rules)

                    fig_score = go.Figure(go.Bar(
                        x=list(score_components.values()),
                        y=list(score_components.keys()),
                        orientation="h",
                        marker=dict(
                            color=["#7c3aed", "#ff4757", "#3b82f6", "#ffa502"],
                            opacity=0.8
                        ),
                        hovertemplate="%{y}: %{x}<extra></extra>"
                    ))
                    fig_score.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="white",
                        font_family="Space Mono",
                        font_color="#4b5563",
                        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", range=[0, 55]),
                        yaxis=dict(showgrid=False),
                        margin=dict(t=5, b=5, l=80, r=10),
                        height=160,
                        showlegend=False,
                    )
                    st.plotly_chart(fig_score, use_container_width=True, config={"displayModeBar": False})

                dc1, dc2, dc3 = st.columns(3)
                with dc1:
                    st.markdown(f"""
                    <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#6b7280;">CREATED</div>
                    <div style="font-family:'Syne',sans-serif;font-size:0.85rem;color:#111827;">{str(task.get('created_at',''))[:16]}</div>
                    """, unsafe_allow_html=True)
                with dc2:
                    st.markdown(f"""
                    <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#6b7280;">USER PRIORITY</div>
                    <div style="font-family:'Syne',sans-serif;font-size:0.85rem;color:#111827;">{task.get('user_priority_score', 10)}</div>
                    """, unsafe_allow_html=True)
                with dc3:
                    st.markdown(f"""
                    <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#6b7280;">OVERRIDE ACTIVE</div>
                    <div style="font-family:'Syne',sans-serif;font-size:0.85rem;color:{'#f43f5e' if task.get('override_active') else '#2ed573'};">{"Yes" if task.get('override_active') else "No"}</div>
                    """, unsafe_allow_html=True)

                completed_val = task.get("completed", False)
                toggle_label = "Mark as Pending" if completed_val else "Mark as Completed"
                if st.button(toggle_label, key=f"toggle_{tid}"):
                    all_tasks_upd = load_tasks()
                    for t in all_tasks_upd:
                        if t["id"] == tid:
                            t["completed"] = not t.get("completed", False)
                    save_tasks(all_tasks_upd)
                    st.success("Task status updated.")
                    st.rerun()

            with tab_edit:
                all_tasks_local = load_tasks()
                task_local = next((t for t in all_tasks_local if t["id"] == tid), None)
                if task_local:
                    e_title = st.text_input("Title", value=task_local.get("title", ""), key=f"e_title_{tid}")
                    e_desc = st.text_area("Description", value=task_local.get("description", ""), key=f"e_desc_{tid}", height=80)
                    e_due = st.date_input("Due Date", value=datetime.strptime(str(task_local.get("due_date", date.today())), "%Y-%m-%d").date(), key=f"e_due_{tid}")
                    e_cat = st.selectbox("Category", ["Work", "Academic", "Personal", "Urgent"], index=["Work", "Academic", "Personal", "Urgent"].index(task_local.get("category", "Work")), key=f"e_cat_{tid}")
                    e_pri = st.slider("User Priority (1-30)", 1, 30, task_local.get("user_priority_score", 10), key=f"e_pri_{tid}")
                    if st.button("Save Changes", key=f"save_{tid}"):
                        if e_title.strip():
                            for t in all_tasks_local:
                                if t["id"] == tid:
                                    t["title"] = e_title.strip()
                                    t["description"] = e_desc.strip()
                                    t["due_date"] = str(e_due)
                                    t["category"] = e_cat
                                    t["user_priority_score"] = e_pri
                            save_tasks(all_tasks_local)
                            st.success("Task updated.")
                            st.rerun()
                        else:
                            st.error("Title cannot be empty.")

            with tab_override:
                st.markdown("""
                <div style="font-family:'Space Mono',monospace;font-size:0.72rem;color:#4b5563;margin-bottom:0.8rem;line-height:1.6;">
                    Override disables automatic recalculation for this task.
                    Use this when you want to manually control its priority classification.
                </div>
                """, unsafe_allow_html=True)
                all_tasks_local = load_tasks()
                task_local = next((t for t in all_tasks_local if t["id"] == tid), None)
                if task_local:
                    if not task_local.get("override_active", False):
                        ov_class = st.selectbox("Manual Classification", ["High", "Medium", "Low"], key=f"ov_sel_{tid}")
                        if st.button("Apply Override", key=f"apply_ov_{tid}"):
                            for t in all_tasks_local:
                                if t["id"] == tid:
                                    t["override_active"] = True
                                    t["override_classification"] = ov_class
                                    t["priority_classification"] = ov_class
                            save_tasks(all_tasks_local)
                            st.success("Override applied.")
                            st.rerun()
                    else:
                        st.info(f"Override active: {task_local.get('override_classification')}")
                        if st.button("Reset Override", key=f"reset_ov_{tid}"):
                            for t in all_tasks_local:
                                if t["id"] == tid:
                                    t["override_active"] = False
                                    t["override_classification"] = None
                            save_tasks(all_tasks_local)
                            st.success("Override reset. Auto-prioritization restored.")
                            st.rerun()

            with tab_delete:
                st.markdown(f"""
                <div style="
                    background:rgba(255,71,87,0.08);
                    border:1px solid rgba(255,71,87,0.2);
                    border-radius:8px;
                    padding:1rem;
                    font-family:'Space Mono',monospace;
                    font-size:0.75rem;
                    color:#ff4757;
                ">
                    Permanently delete <b>"{task.get('title','')}"</b>? This cannot be undone.
                </div>
                """, unsafe_allow_html=True)
                st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
                confirm_del = st.checkbox("I confirm deletion", key=f"confirm_del_{tid}")
                if st.button("Delete Task", key=f"del_{tid}"):
                    if confirm_del:
                        all_tasks_upd = load_tasks()
                        all_tasks_upd = [t for t in all_tasks_upd if t["id"] != tid]
                        save_tasks(all_tasks_upd)
                        st.success("Task deleted.")
                        st.rerun()
                    else:
                        st.warning("Please confirm deletion first.")

def create_task_page():
    render_section_title("Create Task", "Add a new sticky note to your task board")

    username = st.session_state["username"]

    col_form, col_preview = st.columns([3, 2])

    with col_form:
        st.markdown("""
        <div style="
            background:#ffffff;
            border:1px solid rgba(255,255,255,0.07);
            border-radius:14px;
            padding:1.5rem;
            margin-bottom:1rem;
        ">
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:1rem;">Task Details</div>
        """, unsafe_allow_html=True)

        c_title = st.text_input("Task Title *", placeholder="Enter a clear task title", key="c_title")
        c_desc = st.text_area("Description", placeholder="Describe the task in detail...", key="c_desc", height=100)
        c_due = st.date_input("Due Date *", value=date.today() + timedelta(days=7), min_value=date.today(), key="c_due")
        c_cat = st.selectbox("Category *", ["Work", "Academic", "Personal", "Urgent"], key="c_cat")

        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#4b5563;margin-top:0.5rem;">
            User Priority Score (1 = lowest, 30 = highest)
        </div>
        """, unsafe_allow_html=True)
        c_pri = st.slider("User Priority", 1, 30, 10, key="c_pri", label_visibility="collapsed")

        st.markdown("""
        <div style="display:flex;gap:0.5rem;margin-top:0.5rem;">
        """, unsafe_allow_html=True)

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            submit = st.button("Create Task", key="btn_create_task", use_container_width=True)
        with col_b2:
            if st.button("Clear Form", key="btn_clear_form", use_container_width=True):
                for k in ["c_title", "c_desc", "c_cat", "c_pri"]:
                    if k in st.session_state:
                        del st.session_state[k]
                st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

        if submit:
            if not c_title.strip():
                st.error("Task title is required.")
            else:
                rules = load_rules()
                new_task = {
                    "id": str(uuid.uuid4()),
                    "owner": username,
                    "title": c_title.strip(),
                    "description": c_desc.strip(),
                    "due_date": str(c_due),
                    "category": c_cat,
                    "user_priority_score": c_pri,
                    "created_at": str(datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    "completed": False,
                    "override_active": False,
                    "override_classification": None,
                    "composite_score": 0,
                    "priority_classification": "Low"
                }
                score = compute_composite_score(new_task, rules)
                new_task["composite_score"] = score
                new_task["priority_classification"] = assign_classification(score)

                all_tasks = load_tasks()
                all_tasks.append(new_task)
                save_tasks(all_tasks)
                st.success(f"Task created with score {int(score)} — {new_task['priority_classification']} priority.")
                st.balloons()
                time.sleep(1)
                st.rerun()

        st.markdown("</div>", unsafe_allow_html=True)

    with col_preview:
        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:0.8rem;">Live Preview</div>
        """, unsafe_allow_html=True)

        rules = load_rules()
        preview_task = {
            "id": "preview",
            "title": st.session_state.get("c_title", "Your Task Title"),
            "description": st.session_state.get("c_desc", "Task description will appear here..."),
            "due_date": str(st.session_state.get("c_due", date.today() + timedelta(days=7))),
            "category": st.session_state.get("c_cat", "Work"),
            "user_priority_score": st.session_state.get("c_pri", 10),
            "completed": False,
            "override_active": False,
            "created_at": str(datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        }
        preview_score = compute_composite_score(preview_task, rules)
        preview_task["composite_score"] = preview_score
        preview_task["priority_classification"] = assign_classification(preview_score)

        st.markdown(render_task_card_html(preview_task, 0), unsafe_allow_html=True)

        deadline_s = calculate_deadline_score(preview_task.get("due_date"), rules)
        category_s = calculate_category_score(preview_task.get("category"), rules)
        aging_s = 0
        user_s = preview_task.get("user_priority_score", 10)

        st.markdown("""
        <div style="
            background:#ffffff;
            border:1px solid rgba(255,255,255,0.07);
            border-radius:12px;
            padding:1.2rem;
            margin-top:0.5rem;
        ">
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:0.8rem;">Score Breakdown</div>
        """, unsafe_allow_html=True)

        components = [
            ("User Priority", user_s, "#7c3aed"),
            ("Deadline Factor", deadline_s, "#ff4757"),
            ("Category Weight", category_s, "#3b82f6"),
            ("Aging Factor", aging_s, "#ffa502"),
        ]
        for comp_name, comp_val, comp_color in components:
            st.markdown(f"""
            <div style="margin-bottom:0.6rem;">
                <div style="display:flex;justify-content:space-between;margin-bottom:0.2rem;">
                    <span style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#4b5563;">{comp_name}</span>
                    <span style="font-family:'Syne',sans-serif;font-size:0.8rem;font-weight:700;color:{comp_color};">{comp_val}</span>
                </div>
                <div style="height:3px;background:rgba(255,255,255,0.05);border-radius:2px;">
                    <div style="height:100%;width:{min(comp_val/50*100,100)}%;background:{comp_color};border-radius:2px;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        p_color = PRIORITY_COLORS.get(preview_task["priority_classification"], "#2ed573")
        st.markdown(f"""
        <div style="
            display:flex;justify-content:space-between;align-items:center;
            border-top:1px solid rgba(255,255,255,0.07);
            padding-top:0.8rem;margin-top:0.5rem;
        ">
            <span style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#6b7280;">TOTAL SCORE</span>
            <span style="font-family:'Syne',sans-serif;font-size:1.4rem;font-weight:800;color:{p_color};">{int(preview_score)}</span>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

def analytics_page():
    render_section_title("Analytics", "Deep insights into your task patterns and prioritization")

    username = st.session_state["username"]
    rules = load_rules()
    all_tasks = load_tasks()
    all_tasks = recalculate_all_tasks(all_tasks, rules)
    tasks = get_user_tasks(all_tasks, username)

    if not tasks:
        st.markdown("""
        <div style="
            text-align:center;padding:4rem;
            background:#ffffff;border:1px solid rgba(255,255,255,0.07);
            border-radius:14px;color:#6b7280;
            font-family:Space Mono,monospace;font-size:0.8rem;
        ">
            No task data available yet. Create tasks to see analytics.
        </div>
        """, unsafe_allow_html=True)
        return

    tab1, tab2, tab3, tab4 = st.tabs(["OVERVIEW", "TIMELINE", "SCORE ANALYSIS", "COMPLETION RATE"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            cats = {}
            for t in tasks:
                c = t.get("category", "Personal")
                cats[c] = cats.get(c, 0) + 1

            fig_cat = go.Figure()
            for cat, count in cats.items():
                color = CATEGORY_COLORS.get(cat, "#4b5563")
                high_c = sum(1 for t in tasks if t.get("category") == cat and t.get("priority_classification") == "High")
                med_c = sum(1 for t in tasks if t.get("category") == cat and t.get("priority_classification") == "Medium")
                low_c = sum(1 for t in tasks if t.get("category") == cat and t.get("priority_classification") == "Low")

            categories_list = list(cats.keys())
            high_counts = [sum(1 for t in tasks if t.get("category") == c and t.get("priority_classification") == "High") for c in categories_list]
            med_counts = [sum(1 for t in tasks if t.get("category") == c and t.get("priority_classification") == "Medium") for c in categories_list]
            low_counts = [sum(1 for t in tasks if t.get("category") == c and t.get("priority_classification") == "Low") for c in categories_list]

            fig_stacked = go.Figure()
            fig_stacked.add_trace(go.Bar(name="High", x=categories_list, y=high_counts, marker_color="#ff4757", marker_opacity=0.85))
            fig_stacked.add_trace(go.Bar(name="Medium", x=categories_list, y=med_counts, marker_color="#ffa502", marker_opacity=0.85))
            fig_stacked.add_trace(go.Bar(name="Low", x=categories_list, y=low_counts, marker_color="#2ed573", marker_opacity=0.85))
            fig_stacked.update_layout(
                barmode="stack",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="white",
                font_family="Space Mono",
                font_color="#4b5563",
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)"),
                legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
                margin=dict(t=10, b=10, l=30, r=10),
                height=300,
                title=dict(text="Priority by Category", font=dict(color="#111827", size=12, family="Syne")),
            )
            st.plotly_chart(fig_stacked, use_container_width=True, config={"displayModeBar": False})

        with col2:
            scores_data = [t.get("composite_score", 0) for t in tasks]
            fig_hist = go.Figure(go.Histogram(
                x=scores_data,
                nbinsx=15,
                marker=dict(
                    color=scores_data,
                    colorscale=[[0, "#2ed573"], [0.5, "#ffa502"], [1.0, "#ff4757"]],
                    line=dict(width=0)
                ),
                opacity=0.85,
                hovertemplate="Score range: %{x}<br>Count: %{y}<extra></extra>"
            ))
            fig_hist.add_vline(x=65, line_dash="dot", line_color="rgba(255,71,87,0.3)", annotation_text="High", annotation_font_color="#ff4757", annotation_font_size=9)
            fig_hist.add_vline(x=35, line_dash="dot", line_color="rgba(255,71,87,0.3)", annotation_text="Medium", annotation_font_color="#ffa502", annotation_font_size=9)
            fig_hist.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="white",
                font_family="Space Mono",
                font_color="#4b5563",
                xaxis=dict(showgrid=False, title="Composite Score"),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Task Count"),
                margin=dict(t=30, b=10, l=40, r=10),
                height=300,
                title=dict(text="Score Distribution", font=dict(color="#111827", size=12, family="Syne")),
                showlegend=False,
            )
            st.plotly_chart(fig_hist, use_container_width=True, config={"displayModeBar": False})

        col3, col4 = st.columns(2)
        with col3:
            overridden = sum(1 for t in tasks if t.get("override_active"))
            auto = len(tasks) - overridden
            fig_pie2 = go.Figure(go.Pie(
                labels=["Auto Prioritized", "User Overridden"],
                values=[auto, overridden],
                hole=0.55,
                marker=dict(colors=["#7c3aed", "#f43f5e"], line=dict(color="#0a0a0f", width=3)),
                textfont=dict(family="Space Mono", size=9),
            ))
            fig_pie2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Space Mono",
                font_color="#4b5563",
                legend=dict(font=dict(size=9), bgcolor="rgba(0,0,0,0)"),
                margin=dict(t=30, b=10, l=10, r=10),
                height=260,
                title=dict(text="Auto vs Manual Priority", font=dict(color="#111827", size=12, family="Syne")),
            )
            st.plotly_chart(fig_pie2, use_container_width=True, config={"displayModeBar": False})

        with col4:
            completed_c = sum(1 for t in tasks if t.get("completed"))
            pending_c = len(tasks) - completed_c
            fig_pie3 = go.Figure(go.Pie(
                labels=["Pending", "Completed"],
                values=[pending_c, completed_c],
                hole=0.55,
                marker=dict(colors=["#3b82f6", "#2ed573"], line=dict(color="#0a0a0f", width=3)),
                textfont=dict(family="Space Mono", size=9),
            ))
            fig_pie3.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Space Mono",
                font_color="#4b5563",
                legend=dict(font=dict(size=9), bgcolor="rgba(0,0,0,0)"),
                margin=dict(t=30, b=10, l=10, r=10),
                height=260,
                title=dict(text="Task Completion Status", font=dict(color="#111827", size=12, family="Syne")),
            )
            st.plotly_chart(fig_pie3, use_container_width=True, config={"displayModeBar": False})

    with tab2:
        valid_tasks = [t for t in tasks if t.get("due_date")]
        if valid_tasks:
            df_time = pd.DataFrame([{
                "title": t.get("title", "")[:20],
                "due_date": t.get("due_date"),
                "priority": t.get("priority_classification", "Low"),
                "score": t.get("composite_score", 0),
                "category": t.get("category", "Personal"),
                "completed": t.get("completed", False)
            } for t in valid_tasks])
            df_time["due_date"] = pd.to_datetime(df_time["due_date"])
            df_time = df_time.sort_values("due_date")

            color_seq = {"High": "#ff4757", "Medium": "#ffa502", "Low": "#2ed573"}
            fig_timeline = go.Figure()

            for pri in ["High", "Medium", "Low"]:
                sub = df_time[df_time["priority"] == pri]
                if not sub.empty:
                    fig_timeline.add_trace(go.Scatter(
                        x=sub["due_date"],
                        y=sub["score"],
                        mode="markers+text",
                        name=pri,
                        marker=dict(
                            size=sub["score"] / 5 + 8,
                            color=color_seq[pri],
                            opacity=0.8,
                            line=dict(width=1, color="#0a0a0f")
                        ),
                        text=sub["title"],
                        textposition="top center",
                        textfont=dict(size=8, family="Space Mono", color="#4b5563"),
                        hovertemplate="<b>%{text}</b><br>Due: %{x|%Y-%m-%d}<br>Score: %{y}<extra></extra>"
                    ))

            today_line = pd.to_datetime(date.today())

            fig_timeline.add_shape(
                type="line",
                x0=today_line,
                x1=today_line,
                y0=0,
                y1=1,
                xref="x",
                yref="paper",
                line=dict(
                    color="rgba(255,71,87,0.3)",
                    width=2,
                    dash="dash"
                )
            )

            fig_timeline.add_annotation(
                x=today_line,
                y=1,
                xref="x",
                yref="paper",
                text="Today",
                showarrow=False,
                font=dict(size=10, color="#111827"),
                yshift=10
            )

            fig_timeline.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="white",
                font_family="Space Mono",
                font_color="#4b5563",
                xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Due Date"),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Composite Score", range=[0, 110]),
                legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
                margin=dict(t=20, b=20, l=40, r=20),
                height=380,
            )
            st.plotly_chart(fig_timeline, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Add due dates to tasks to see the timeline.")

    with tab3:
        if tasks:
            radar_cats = ["Work", "Academic", "Personal", "Urgent"]
            avg_scores = []
            for cat in radar_cats:
                cat_tasks = [t for t in tasks if t.get("category") == cat]
                avg = np.mean([t.get("composite_score", 0) for t in cat_tasks]) if cat_tasks else 0
                avg_scores.append(avg)

            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=avg_scores + [avg_scores[0]],
                theta=radar_cats + [radar_cats[0]],
                fill="toself",
                fillcolor="rgba(124,58,237,0.2)",
                line=dict(color="#7c3aed", width=2),
                name="Avg Score",
                hovertemplate="%{theta}: %{r:.1f}<extra></extra>"
            ))
            fig_radar.update_layout(
                polar=dict(
                    bgcolor="rgba(22,22,31,0.5)",
                    radialaxis=dict(
                        visible=True,
                        range=[0, 100],
                        gridcolor="rgba(255,255,255,0.07)",
                        tickfont=dict(size=8, color="#6b7280"),
                        tickcolor="rgba(255,255,255,0.1)"
                    ),
                    angularaxis=dict(
                        gridcolor="rgba(255,255,255,0.07)",
                        tickfont=dict(size=10, family="Space Mono", color="#4b5563"),
                    )
                ),
                paper_bgcolor="rgba(0,0,0,0)",
                font_family="Space Mono",
                font_color="#4b5563",
                margin=dict(t=20, b=20, l=40, r=40),
                height=380,
                showlegend=False,
                title=dict(text="Average Score by Category (Radar)", font=dict(color="#111827", size=12, family="Syne"))
            )
            st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})

            col_a, col_b = st.columns(2)
            with col_a:
                deadline_scores = [calculate_deadline_score(t.get("due_date"), rules) for t in tasks]
                aging_scores = [calculate_aging_score(t.get("created_at"), t.get("completed"), rules) for t in tasks]
                cat_scores = [calculate_category_score(t.get("category"), rules) for t in tasks]
                user_scores = [t.get("user_priority_score", 10) for t in tasks]

                fig_box = go.Figure()
                for label, data, color in [
                    ("User Priority", user_scores, "#7c3aed"),
                    ("Deadline", deadline_scores, "#ff4757"),
                    ("Category", cat_scores, "#3b82f6"),
                    ("Aging", aging_scores, "#ffa502"),
                ]:
                    fig_box.add_trace(go.Box(
                        y=data,
                        name=label,
                        marker_color=color,
                        fillcolor="rgba(124,58,237,0.2)",
                        line_color=color,
                        boxpoints="all",
                        jitter=0.4,
                        pointpos=-1.8,
                        marker=dict(size=4, opacity=0.6),
                    ))
                fig_box.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="white",
                    font_family="Space Mono",
                    font_color="#4b5563",
                    xaxis=dict(showgrid=False),
                    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Score"),
                    margin=dict(t=30, b=10, l=40, r=10),
                    height=300,
                    showlegend=False,
                    title=dict(text="Score Component Distribution", font=dict(color="#111827", size=12, family="Syne")),
                )
                st.plotly_chart(fig_box, use_container_width=True, config={"displayModeBar": False})

            with col_b:
                x_deadline = [calculate_deadline_score(t.get("due_date"), rules) for t in tasks]
                y_composite = [t.get("composite_score", 0) for t in tasks]
                cat_labels = [t.get("category", "Personal") for t in tasks]
                cat_c_list = [CATEGORY_COLORS.get(c, "#4b5563") for c in cat_labels]

                fig_scatter = go.Figure(go.Scatter(
                    x=x_deadline,
                    y=y_composite,
                    mode="markers",
                    marker=dict(
                        size=10,
                        color=cat_c_list,
                        opacity=0.8,
                        line=dict(width=1, color="#0a0a0f")
                    ),
                    text=[t.get("title", "")[:20] for t in tasks],
                    hovertemplate="<b>%{text}</b><br>Deadline: %{x}<br>Total: %{y}<extra></extra>"
                ))
                fig_scatter.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="white",
                    font_family="Space Mono",
                    font_color="#4b5563",
                    xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Deadline Score"),
                    yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Composite Score"),
                    margin=dict(t=30, b=10, l=40, r=10),
                    height=300,
                    title=dict(text="Deadline Score vs Composite Score", font=dict(color="#111827", size=12, family="Syne")),
                )
                st.plotly_chart(fig_scatter, use_container_width=True, config={"displayModeBar": False})

    with tab4:
        total_t = len(tasks)
        completed_t = sum(1 for t in tasks if t.get("completed"))
        rate = (completed_t / total_t * 100) if total_t > 0 else 0

        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=rate,
            delta={"reference": 50, "valueformat": ".1f", "suffix": "%"},
            number={"suffix": "%", "font": {"size": 40, "family": "Syne", "color": "#111827"}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#6b7280", "tickfont": {"family": "Space Mono", "size": 9}},
                "bar": {"color": "#00f5d4", "thickness": 0.25},
                "bgcolor": "rgba(22,22,31,0.5)",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 33], "color": "rgba(255,71,87,0.15)"},
                    {"range": [33, 66], "color": "rgba(255,165,2,0.15)"},
                    {"range": [66, 100], "color": "rgba(46,213,115,0.15)"},
                ],
                "threshold": {"line": {"color": "#7c3aed", "width": 3}, "thickness": 0.8, "value": 70}
            },
            title={"text": "Overall Completion Rate", "font": {"size": 13, "family": "Syne", "color": "#4b5563"}},
        ))
        fig_gauge.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font_family="Space Mono",
            height=320,
            margin=dict(t=40, b=20, l=30, r=30),
        )
        st.plotly_chart(fig_gauge, use_container_width=True, config={"displayModeBar": False})

        cat_comp_rates = {}
        for cat in ["Work", "Academic", "Personal", "Urgent"]:
            cat_tasks = [t for t in tasks if t.get("category") == cat]
            if cat_tasks:
                comp = sum(1 for t in cat_tasks if t.get("completed"))
                cat_comp_rates[cat] = round(comp / len(cat_tasks) * 100, 1)

        if cat_comp_rates:
            fig_comp_bar = go.Figure(go.Bar(
                x=list(cat_comp_rates.keys()),
                y=list(cat_comp_rates.values()),
                marker=dict(
                    color=[CATEGORY_COLORS.get(c, "#4b5563") for c in cat_comp_rates.keys()],
                    opacity=0.85
                ),
                text=[f"{v}%" for v in cat_comp_rates.values()],
                textposition="outside",
                textfont=dict(family="Space Mono", size=10, color="#4b5563"),
                hovertemplate="%{x}: %{y:.1f}%<extra></extra>"
            ))
            fig_comp_bar.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="white",
                font_family="Space Mono",
                font_color="#4b5563",
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", range=[0, 120], title="Completion %"),
                margin=dict(t=10, b=10, l=40, r=10),
                height=280,
                showlegend=False,
                title=dict(text="Completion Rate by Category", font=dict(color="#111827", size=12, family="Syne")),
            )
            st.plotly_chart(fig_comp_bar, use_container_width=True, config={"displayModeBar": False})

def rule_config_page():
    render_section_title("Rule Configuration", "Configure prioritization logic — Rule Manager access required")

    rules = load_rules()

    tab_deadline, tab_category, tab_aging, tab_preview = st.tabs(["DEADLINE RULES", "CATEGORY RULES", "AGING RULES", "RULE PREVIEW"])

    with tab_deadline:
        st.markdown("""
        <div style="
            background:rgba(255,71,87,0.06);
            border:1px solid rgba(255,71,87,0.15);
            border-radius:10px;
            padding:1rem 1.2rem;
            margin-bottom:1rem;
            font-family:'Space Mono',monospace;
            font-size:0.72rem;
            color:#4b5563;
            line-height:1.6;
        ">
            Deadline escalation thresholds define how much to boost a task's priority score as its due date approaches.
            Lower days = higher escalation boost. Thresholds are evaluated in ascending order.
        </div>
        """, unsafe_allow_html=True)

        thresholds = rules.get("deadline_thresholds", [])
        thresholds = sorted(thresholds, key=lambda x: x["days_remaining"])

        updated_thresholds = []
        for idx, threshold in enumerate(thresholds):
            col_d, col_e, col_del = st.columns([2, 2, 1])
            with col_d:
                d_days = st.number_input(f"Days Remaining (Rule {idx+1})", min_value=0, max_value=365, value=threshold["days_remaining"], key=f"dl_days_{idx}")
            with col_e:
                d_esc = st.number_input(f"Escalation Score (Rule {idx+1})", min_value=0, max_value=100, value=threshold["escalation"], key=f"dl_esc_{idx}")
            with col_del:
                st.markdown("<div style='height:1.8rem'></div>", unsafe_allow_html=True)
                if st.button("Remove", key=f"dl_del_{idx}"):
                    thresholds.pop(idx)
                    rules["deadline_thresholds"] = thresholds
                    save_rules(rules)
                    st.rerun()
            updated_thresholds.append({"days_remaining": d_days, "escalation": d_esc})

        col_add, col_save = st.columns(2)
        with col_add:
            if st.button("Add Threshold", key="dl_add"):
                rules["deadline_thresholds"].append({"days_remaining": 60, "escalation": 3})
                save_rules(rules)
                st.rerun()
        with col_save:
            if st.button("Save Deadline Rules", key="dl_save"):
                seen_days = [t["days_remaining"] for t in updated_thresholds]
                if len(seen_days) != len(set(seen_days)):
                    st.error("Threshold day values must be unique.")
                else:
                    rules["deadline_thresholds"] = updated_thresholds
                    save_rules(rules)
                    st.success("Deadline rules saved.")

        if updated_thresholds:
            render_divider()
            sorted_t = sorted(updated_thresholds, key=lambda x: x["days_remaining"])
            fig_esc = go.Figure(go.Scatter(
                x=[t["days_remaining"] for t in sorted_t],
                y=[t["escalation"] for t in sorted_t],
                mode="lines+markers",
                line=dict(color="#ff4757", width=2),
                marker=dict(size=10, color="#ff4757", line=dict(width=2, color="#0a0a0f")),
                fill="tozeroy",
                fillcolor="rgba(255,71,87,0.1)",
                hovertemplate="Days Left: %{x}<br>Escalation: %{y}<extra></extra>"
            ))
            fig_esc.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="white",
                font_family="Space Mono",
                font_color="#4b5563",
                xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Days Remaining", autorange="reversed"),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Escalation Score"),
                margin=dict(t=10, b=10, l=40, r=10),
                height=250,
                title=dict(text="Deadline Escalation Curve", font=dict(color="#111827", size=12, family="Syne")),
            )
            st.plotly_chart(fig_esc, use_container_width=True, config={"displayModeBar": False})

    with tab_category:
        st.markdown("""
        <div style="
            background:rgba(59,130,246,0.06);
            border:1px solid rgba(59,130,246,0.15);
            border-radius:10px;
            padding:1rem 1.2rem;
            margin-bottom:1rem;
            font-family:'Space Mono',monospace;
            font-size:0.72rem;
            color:#4b5563;
            line-height:1.6;
        ">
            Category weights add a fixed bonus score based on the task's category.
            Higher weight = higher baseline priority for tasks in that category.
        </div>
        """, unsafe_allow_html=True)

        cat_weights = rules.get("category_weights", {})
        updated_weights = {}

        cats_list = ["Urgent", "Work", "Academic", "Personal"]
        cols_cat = st.columns(2)
        for i, cat in enumerate(cats_list):
            with cols_cat[i % 2]:
                c_color = CATEGORY_COLORS.get(cat, "#4b5563")
                st.markdown(f"""
                <div style="
                    background:{c_color}11;
                    border:1px solid {c_color}33;
                    border-radius:8px;
                    padding:0.8rem 1rem;
                    margin-bottom:0.5rem;
                ">
                <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:{c_color};text-transform:uppercase;letter-spacing:0.1em;margin-bottom:0.4rem;">{cat}</div>
                """, unsafe_allow_html=True)
                w_val = st.slider(f"Weight for {cat}", 0, 60, cat_weights.get(cat, 20), key=f"cw_{cat}")
                updated_weights[cat] = w_val
                st.markdown("</div>", unsafe_allow_html=True)

        if st.button("Save Category Rules", key="cat_save"):
            rules["category_weights"] = updated_weights
            save_rules(rules)
            st.success("Category weights saved.")

        render_divider()
        fig_cat_w = go.Figure(go.Bar(
            x=cats_list,
            y=[updated_weights.get(c, 0) for c in cats_list],
            marker=dict(
                color=[CATEGORY_COLORS.get(c, "#4b5563") for c in cats_list],
                opacity=0.85
            ),
            text=[str(updated_weights.get(c, 0)) for c in cats_list],
            textposition="outside",
            textfont=dict(family="Space Mono", size=11),
        ))
        fig_cat_w.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="white",
            font_family="Space Mono",
            font_color="#4b5563",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", range=[0, 70], title="Weight Score"),
            margin=dict(t=10, b=10, l=40, r=10),
            height=250,
            showlegend=False,
            title=dict(text="Category Weight Comparison", font=dict(color="#111827", size=12, family="Syne")),
        )
        st.plotly_chart(fig_cat_w, use_container_width=True, config={"displayModeBar": False})

    with tab_aging:
        st.markdown("""
        <div style="
            background:rgba(255,165,2,0.06);
            border:1px solid rgba(255,165,2,0.15);
            border-radius:10px;
            padding:1rem 1.2rem;
            margin-bottom:1rem;
            font-family:'Space Mono',monospace;
            font-size:0.72rem;
            color:#4b5563;
            line-height:1.6;
        ">
            Aging rules gradually increase priority for incomplete tasks that have been sitting for a long time.
            The score grows incrementally every N days until it hits the maximum cap.
        </div>
        """, unsafe_allow_html=True)

        aging = rules.get("aging_params", DEFAULT_RULES["aging_params"])

        a_thresh = st.slider("Threshold Days (interval for score increment)", 1, 30, aging.get("threshold_days", 7), key="ag_thresh")
        a_inc = st.slider("Score Increment per Period", 1, 20, aging.get("increment_per_threshold", 5), key="ag_inc")
        a_max = st.slider("Maximum Aging Bonus", 5, 60, aging.get("max_aging_bonus", 30), key="ag_max")

        days_sim = list(range(0, 121))
        aging_scores_sim = []
        for d in days_sim:
            if d < a_thresh:
                aging_scores_sim.append(0)
            else:
                periods = d // a_thresh
                score = min(periods * a_inc, a_max)
                aging_scores_sim.append(score)

        fig_aging = go.Figure(go.Scatter(
            x=days_sim,
            y=aging_scores_sim,
            mode="lines",
            line=dict(color="#ffa502", width=2.5),
            fill="tozeroy",
            fillcolor="rgba(255,165,2,0.08)",
            hovertemplate="Day %{x}: +%{y} score<extra></extra>"
        ))
        fig_aging.add_hline(y=a_max, line_dash="dot", line_color="rgba(255,71,87,0.3)", annotation_text=f"Max: {a_max}", annotation_font_color="#ffa502", annotation_font_size=9)
        fig_aging.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="white",
            font_family="Space Mono",
            font_color="#4b5563",
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Task Age (days)"),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.04)", title="Aging Bonus Score"),
            margin=dict(t=10, b=10, l=40, r=10),
            height=280,
            title=dict(text="Aging Score Simulation", font=dict(color="#111827", size=12, family="Syne")),
        )
        st.plotly_chart(fig_aging, use_container_width=True, config={"displayModeBar": False})

        if st.button("Save Aging Rules", key="ag_save"):
            rules["aging_params"] = {
                "threshold_days": a_thresh,
                "increment_per_threshold": a_inc,
                "max_aging_bonus": a_max
            }
            save_rules(rules)
            st.success("Aging parameters saved.")

    with tab_preview:
        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:0.72rem;color:#4b5563;margin-bottom:1rem;line-height:1.6;">
            Simulate how a hypothetical task would be scored under the current rule configuration.
        </div>
        """, unsafe_allow_html=True)

        col_sim1, col_sim2 = st.columns(2)
        with col_sim1:
            sim_cat = st.selectbox("Simulated Category", ["Work", "Academic", "Personal", "Urgent"], key="sim_cat")
            sim_pri = st.slider("Simulated User Priority", 1, 30, 10, key="sim_pri")
            sim_due = st.date_input("Simulated Due Date", value=date.today() + timedelta(days=5), key="sim_due")
            sim_age = st.slider("Simulated Task Age (days)", 0, 120, 14, key="sim_age")

        with col_sim2:
            rules_current = load_rules()
            sim_deadline = calculate_deadline_score(str(sim_due), rules_current)
            sim_category = calculate_category_score(sim_cat, rules_current)
            sim_aging_val = 0
            aging_params = rules_current.get("aging_params", {})
            thr = aging_params.get("threshold_days", 7)
            inc = aging_params.get("increment_per_threshold", 5)
            max_b = aging_params.get("max_aging_bonus", 30)
            if sim_age >= thr:
                sim_aging_val = min((sim_age // thr) * inc, max_b)

            sim_total = sim_pri + sim_deadline + sim_category + sim_aging_val
            sim_class = assign_classification(sim_total)
            s_color = PRIORITY_COLORS.get(sim_class, "#2ed573")

            st.markdown(f"""
            <div style="
                background:#ffffff;
                border:1px solid rgba(255,255,255,0.07);
                border-left:4px solid {s_color};
                border-radius:12px;
                padding:1.5rem;
            ">
                <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#6b7280;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:0.8rem;">Simulation Result</div>
                <div style="font-family:'Syne',sans-serif;font-size:2.5rem;font-weight:800;color:{s_color};">{int(sim_total)}</div>
                <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#4b5563;margin-bottom:1rem;">Composite Score</div>
                <div style="
                    display:inline-block;
                    background:{s_color}22;
                    color:{s_color};
                    padding:4px 14px;
                    border-radius:20px;
                    border:1px solid {s_color}44;
                    font-family:'Space Mono',monospace;
                    font-size:0.7rem;
                    text-transform:uppercase;
                    letter-spacing:0.1em;
                    font-weight:700;
                    margin-bottom:1.2rem;
                ">{sim_class} Priority</div>
                <div style="font-family:'Space Mono',monospace;font-size:0.7rem;color:#6b7280;margin-bottom:0.3rem;">Score Breakdown</div>
            """, unsafe_allow_html=True)

            for comp_label, comp_val, comp_color in [
                ("User Priority", sim_pri, "#7c3aed"),
                ("Deadline Factor", sim_deadline, "#ff4757"),
                ("Category Weight", sim_category, "#3b82f6"),
                ("Aging Factor", sim_aging_val, "#ffa502"),
            ]:
                st.markdown(f"""
                <div style="margin-bottom:0.5rem;">
                    <div style="display:flex;justify-content:space-between;margin-bottom:0.2rem;">
                        <span style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#4b5563;">{comp_label}</span>
                        <span style="font-family:'Syne',sans-serif;font-size:0.8rem;font-weight:700;color:{comp_color};">+{comp_val}</span>
                    </div>
                    <div style="height:3px;background:rgba(255,255,255,0.05);border-radius:2px;">
                        <div style="height:100%;width:{min(comp_val/55*100,100)}%;background:{comp_color};border-radius:2px;"></div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

            st.markdown("</div>", unsafe_allow_html=True)

def settings_page():
    render_section_title("Settings", "Account management and data tools")

    username = st.session_state["username"]
    role = st.session_state.get("role", "user")

    tab_acct, tab_data, tab_about = st.tabs(["ACCOUNT", "DATA MANAGEMENT", "ABOUT"])

    with tab_acct:
        st.markdown(f"""
        <div style="
            background:#ffffff;
            border:1px solid rgba(255,255,255,0.07);
            border-radius:12px;
            padding:1.5rem;
            margin-bottom:1rem;
        ">
            <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:1rem;">Account Info</div>
            <table style="font-family:'Space Mono',monospace;font-size:0.8rem;color:#4b5563;width:100%;border-collapse:collapse;">
                <tr>
                    <td style="padding:0.5rem 0;color:#6b7280;width:140px;">Username</td>
                    <td style="padding:0.5rem 0;color:#111827;">{username}</td>
                </tr>
                <tr>
                    <td style="padding:0.5rem 0;color:#6b7280;">Role</td>
                    <td style="padding:0.5rem 0;color:{'#f43f5e' if role == 'rule_manager' else '#3b82f6'};">{"Rule Manager" if role == "rule_manager" else "User"}</td>
                </tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:0.6rem;">Change Password</div>
        """, unsafe_allow_html=True)

        old_pass = st.text_input("Current Password", type="password", key="old_pass")
        new_pass = st.text_input("New Password", type="password", key="new_pass")
        new_pass2 = st.text_input("Confirm New Password", type="password", key="new_pass2")
        if st.button("Update Password", key="btn_change_pass"):
            if old_pass and new_pass and new_pass2:
                ok, _ = authenticate_user(username, old_pass)
                if not ok:
                    st.error("Current password is incorrect.")
                elif new_pass != new_pass2:
                    st.error("New passwords do not match.")
                elif len(new_pass) < 4:
                    st.error("Password must be at least 4 characters.")
                else:
                    users = load_users()
                    users[username]["password"] = hash_password(new_pass)
                    save_users(users)
                    st.success("Password updated.")
            else:
                st.warning("Please fill all password fields.")

    with tab_data:
        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:0.72rem;color:#4b5563;margin-bottom:1rem;line-height:1.6;">
            Export your tasks as JSON or CSV. You can also import tasks from a JSON file, or reset your tasks.
        </div>
        """, unsafe_allow_html=True)

        rules = load_rules()
        all_tasks = load_tasks()
        user_tasks = get_user_tasks(all_tasks, username)

        col_exp1, col_exp2 = st.columns(2)
        with col_exp1:
            if user_tasks:
                json_str = json.dumps(user_tasks, indent=2, default=str)
                st.download_button(
                    label="Export Tasks as JSON",
                    data=json_str,
                    file_name=f"tasks_{username}_{date.today()}.json",
                    mime="application/json",
                    key="export_json",
                    use_container_width=True
                )
            else:
                st.info("No tasks to export.")
        with col_exp2:
            if user_tasks:
                df_export = pd.DataFrame([{
                    "id": t["id"],
                    "title": t.get("title", ""),
                    "description": t.get("description", ""),
                    "due_date": t.get("due_date", ""),
                    "category": t.get("category", ""),
                    "user_priority": t.get("user_priority_score", 10),
                    "composite_score": t.get("composite_score", 0),
                    "priority_classification": t.get("priority_classification", "Low"),
                    "completed": t.get("completed", False),
                    "override_active": t.get("override_active", False),
                    "created_at": t.get("created_at", ""),
                } for t in user_tasks])
                csv_str = df_export.to_csv(index=False)
                st.download_button(
                    label="Export Tasks as CSV",
                    data=csv_str,
                    file_name=f"tasks_{username}_{date.today()}.csv",
                    mime="text/csv",
                    key="export_csv",
                    use_container_width=True
                )
            else:
                st.info("No tasks to export.")

        render_divider()
        st.markdown("""
        <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:0.6rem;">Import Tasks (JSON)</div>
        """, unsafe_allow_html=True)
        uploaded = st.file_uploader("Upload JSON task file", type=["json"], key="import_json")
        if uploaded:
            try:
                imported = json.load(uploaded)
                if isinstance(imported, list):
                    st.info(f"Found {len(imported)} tasks in file.")
                    if st.button("Import Tasks", key="btn_import"):
                        all_tasks_upd = load_tasks()
                        existing_ids = {t["id"] for t in all_tasks_upd}
                        added = 0
                        for task in imported:
                            task["owner"] = username
                            if task.get("id", "") in existing_ids:
                                task["id"] = str(uuid.uuid4())
                            all_tasks_upd.append(task)
                            added += 1
                        save_tasks(all_tasks_upd)
                        st.success(f"Imported {added} tasks.")
                        st.rerun()
                else:
                    st.error("Invalid format. JSON must be a list of task objects.")
            except Exception as e:
                st.error(f"Failed to parse file: {e}")

        render_divider()
        st.markdown("""
        <div style="
            background:rgba(255,71,87,0.06);
            border:1px solid rgba(255,71,87,0.15);
            border-radius:10px;
            padding:1rem 1.2rem;
            margin-bottom:0.8rem;
        ">
            <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#ff4757;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:0.4rem;">Danger Zone</div>
            <div style="font-family:'Space Mono',monospace;font-size:0.72rem;color:#4b5563;">
                Permanently delete all your tasks. This action cannot be undone.
            </div>
        </div>
        """, unsafe_allow_html=True)
        confirm_reset = st.checkbox("I understand all my tasks will be deleted", key="confirm_reset_tasks")
        if st.button("Delete All My Tasks", key="btn_delete_all"):
            if confirm_reset:
                all_tasks_upd = load_tasks()
                all_tasks_upd = [t for t in all_tasks_upd if t.get("owner") != username]
                save_tasks(all_tasks_upd)
                st.success("All your tasks have been deleted.")
                st.rerun()
            else:
                st.warning("Please confirm before deleting.")

    with tab_about:
        st.markdown("""
        <div style="
            background:#ffffff;
            border:1px solid rgba(255,255,255,0.07);
            border-radius:14px;
            padding:2rem;
        ">
            <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#00f5d4;text-transform:uppercase;letter-spacing:0.15em;margin-bottom:0.4rem;">System</div>
            <h2 style="font-family:'Syne',sans-serif;font-size:1.8rem;font-weight:800;color:#111827;margin:0 0 0.5rem 0;">Smart Sticky Notes</h2>
            <div style="font-family:'Space Mono',monospace;font-size:0.75rem;color:#4b5563;margin-bottom:1.5rem;">
                A rule-based task intelligence system for COMP-699-D
            </div>

            <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#6b7280;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:0.8rem;">System Capabilities</div>

            <div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;margin-bottom:1.5rem;">
        """, unsafe_allow_html=True)

        features = [
            ("Task Management", "Create, edit, delete tasks with full attribute control"),
            ("Dynamic Prioritization", "Composite score from 4 independent rule components"),
            ("Deadline Rules", "Escalation thresholds boost score as deadline approaches"),
            ("Category Weighting", "Fixed bonus per category type, configurable per rule"),
            ("Aging Rules", "Incomplete tasks gain score incrementally over time"),
            ("Priority Override", "Manual classification with automatic recalc suspension"),
            ("Rule Configuration", "Rule Manager role controls all prioritization logic"),
            ("Analytics Dashboard", "Radar, bar, scatter, gauge, histogram visualizations"),
            ("Data Export", "Export tasks as JSON or CSV files"),
            ("Multi-User Support", "Role-based access control — User and Rule Manager"),
        ]
        for feat_name, feat_desc in features:
            st.markdown(f"""
            <div style="
                background:rgba(0,245,212,0.04);
                border:1px solid rgba(0,245,212,0.1);
                border-radius:8px;
                padding:0.8rem 1rem;
            ">
                <div style="font-family:'Syne',sans-serif;font-size:0.8rem;font-weight:700;color:#111827;">{feat_name}</div>
                <div style="font-family:'Space Mono',monospace;font-size:0.65rem;color:#6b7280;margin-top:0.2rem;line-height:1.4;">{feat_desc}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("""
            </div>

            <div style="
                border-top:1px solid rgba(255,255,255,0.07);
                padding-top:1rem;
                font-family:'Space Mono',monospace;
                font-size:0.65rem;
                color:#2a2a3a;
                text-align:center;
                letter-spacing:0.1em;
            ">
                BHANU KIRAN NUDURUPATI &nbsp; &middot; &nbsp; SYSTEMS ANALYST &nbsp; &middot; &nbsp; COMP-699-D &nbsp; &middot; &nbsp; SPRING 2026
            </div>
        </div>
        """, unsafe_allow_html=True)

def main():

    apply_custom_css()

    if not st.session_state.logged_in:
        login_register_page()
        return

    st.markdown("## Smart Sticky Notes")

    col1, col2, col3, col4, col5, col6 = st.columns(6)

    if col1.button("Dashboard", use_container_width=True):
        st.session_state.page = "Dashboard"

    if col2.button("Tasks", use_container_width=True):
        st.session_state.page = "Tasks"

    if col3.button("Create", use_container_width=True):
        st.session_state.page = "Create"

    if col4.button("Analytics", use_container_width=True):
        st.session_state.page = "Analytics"

    if col5.button("Rules", use_container_width=True):
        st.session_state.page = "Rules"

    if col6.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.session_state.role = None
        st.session_state.page = "Dashboard"
        st.rerun()

    page = st.session_state.get("page", "Dashboard")

    if page == "Dashboard":
        dashboard_page()

    elif page == "Tasks":
        my_tasks_page()

    elif page == "Create":
        create_task_page()

    elif page == "Analytics":
        analytics_page()

    elif page == "Rules":
        if st.session_state.get("role") == "rule_manager":
            rule_config_page()
        else:
            st.error("Access denied")

if __name__ == "__main__":
    main()