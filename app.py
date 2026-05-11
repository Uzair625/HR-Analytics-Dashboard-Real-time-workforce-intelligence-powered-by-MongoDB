"""
app.py — HR Analytics Dashboard
MongoDB + Python + Streamlit
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pymongo.errors import ConnectionFailure

import database as db

# ── Page Config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="HR Analytics | MongoDB",
    page_icon="👥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom Theme CSS ───────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #0f172a;
    border-right: 1px solid #1e293b;
}
section[data-testid="stSidebar"] * {
    color: #94a3b8 !important;
}
section[data-testid="stSidebar"] h1, 
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #f1f5f9 !important;
}

/* Main background */
.main .block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1400px;
}

/* KPI Cards */
.kpi-card {
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    text-align: center;
    transition: transform 0.2s, border-color 0.2s;
}
.kpi-card:hover {
    transform: translateY(-2px);
    border-color: #10b981;
}
.kpi-value {
    font-size: 2rem;
    font-weight: 600;
    color: #10b981;
    font-family: 'DM Mono', monospace;
    line-height: 1.2;
}
.kpi-label {
    font-size: 0.75rem;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-top: 0.3rem;
}
.kpi-delta {
    font-size: 0.7rem;
    color: #34d399;
    margin-top: 0.2rem;
}

/* Section headers */
.section-title {
    font-size: 0.75rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #64748b;
    border-bottom: 1px solid #1e293b;
    padding-bottom: 0.5rem;
    margin-bottom: 1rem;
    margin-top: 1.5rem;
}

/* Status badges */
.badge-active     { background:#064e3b; color:#34d399; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:500; }
.badge-resigned   { background:#450a0a; color:#fca5a5; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:500; }
.badge-terminated { background:#431407; color:#fdba74; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:500; }
.badge-retired    { background:#1e1b4b; color:#a5b4fc; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:500; }

/* DB status pill */
.db-online  { background:#064e3b; color:#34d399; padding:4px 12px; border-radius:20px; font-size:0.75rem; font-weight:500; }
.db-offline { background:#450a0a; color:#fca5a5; padding:4px 12px; border-radius:20px; font-size:0.75rem; font-weight:500; }

/* Plotly chart borders */
.js-plotly-plot { border-radius: 10px; }

/* Dataframe */
.stDataFrame { border-radius: 10px; overflow: hidden; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    background: transparent;
}
.stTabs [data-baseweb="tab"] {
    padding: 8px 20px;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 500;
}
</style>
""", unsafe_allow_html=True)

# ── Plotly Dark Theme Defaults ─────────────────────────────────────────────
CHART_THEME = {
    "paper_bgcolor": "#0f172a",
    "plot_bgcolor":  "#0f172a",
    "font":          {"color": "#94a3b8", "family": "DM Sans"},
    "gridcolor":     "#1e293b",
}
COLORS = ["#10b981","#3b82f6","#f59e0b","#ef4444","#8b5cf6","#06b6d4","#ec4899"]


def apply_dark(fig, height=300):
    fig.update_layout(
        paper_bgcolor=CHART_THEME["paper_bgcolor"],
        plot_bgcolor=CHART_THEME["plot_bgcolor"],
        font=CHART_THEME["font"],
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(bgcolor="rgba(0,0,0,0)", font_size=11),
    )
    fig.update_xaxes(gridcolor=CHART_THEME["gridcolor"], linecolor="#1e293b", tickfont_size=11)
    fig.update_yaxes(gridcolor=CHART_THEME["gridcolor"], linecolor="#1e293b", tickfont_size=11)
    return fig


# ── Connection Check ────────────────────────────────────────────────────────
@st.cache_resource
def init_connection():
    try:
        client = db.get_client()
        return client, True
    except ConnectionFailure:
        return None, False


# ── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 👥 HR Analytics")
    # st.markdown("**MongoDB + Streamlit**")
    st.divider()

    # DB status
    client, connected = init_connection()
    if connected:
        st.markdown('<span class="db-online">● MongoDB Connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="db-offline">✕ MongoDB Offline</span>', unsafe_allow_html=True)
        st.error("Could not connect to MongoDB.\n\nUpdate `.env` with your `MONGO_URI` and restart.")
        st.stop()

    st.divider()

    # Seed data button
    col = db.get_collection()
    total_docs = col.count_documents({})
    st.caption(f"Records in DB: **{total_docs:,}**")

    if st.button("🌱 Seed 1,000 Employees", use_container_width=True):
        with st.spinner("Seeding database..."):
            n = db.seed_database(1000, force=True)
        st.success(f"✅ Inserted {n:,} records")
        st.cache_data.clear()
        st.rerun()

    if total_docs == 0:
        st.warning("No data found. Click **Seed** above.")
        st.stop()

    st.divider()
    st.markdown("### 🔍 Filters")

    depts = ["All"] + sorted(db.get_collection().distinct("department"))
    dept_filter = st.selectbox("Department", depts)

    positions = ["All"] + ["Junior", "Mid", "Senior", "Manager", "Director"]
    pos_filter = st.selectbox("Position", positions)

    statuses = ["All", "Active", "Resigned", "Terminated", "Retired"]
    status_filter = st.selectbox("Status", statuses)

    genders = ["All", "Male", "Female"]
    gender_filter = st.selectbox("Gender", genders)

    sal_min, sal_max = 30000, 200000
    salary_range = st.slider("Salary Range ($)", sal_min, sal_max, (sal_min, sal_max), step=5000,
                             format="$%d")

    FILTERS = {
        "department":   dept_filter,
        "position":     pos_filter,
        "status":       status_filter,
        "gender":       gender_filter,
        "salary_range": salary_range,
    }

    st.divider()
    st.caption("Built by Uzair • MongoDB Atlas")


# ── Main Content ─────────────────────────────────────────────────────────────
st.markdown("# HR Analytics Dashboard")
st.markdown('<p style="color:#64748b;margin-top:-0.5rem;margin-bottom:1.5rem">Real-time workforce intelligence powered by MongoDB</p>', unsafe_allow_html=True)


# ── KPIs ───────────────────────────────────────────────────────────────────
@st.cache_data(ttl=30)
def load_kpis(filters_key):
    return db.get_kpis(FILTERS)

kpis = load_kpis(str(FILTERS))

if kpis:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    for col_obj, val, label in zip(
        [c1, c2, c3, c4, c5, c6],
        [
            f"{kpis.get('total', 0):,}",
            f"{kpis.get('attrition_rate', 0)}%",
            f"${kpis.get('avg_salary', 0):,.0f}",
            f"{kpis.get('avg_perf', 0):.2f}",
            f"{kpis.get('avg_tenure', 0):.1f} yrs",
            f"{kpis.get('promotion_rate', 0)}%",
        ],
        ["Total Employees", "Attrition Rate", "Avg Salary", "Avg Performance", "Avg Tenure", "Promotion Rate"]
    ):
        col_obj.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-value">{val}</div>
            <div class="kpi-label">{label}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("")

# ── Tabs ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊  Overview", "💰  Salary", "📉  Attrition", "🏆  Performance", "🗂️  Employees"
])

# ── TAB 1: OVERVIEW ────────────────────────────────────────────────────────
with tab1:
    st.markdown('<div class="section-title">Workforce Composition</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=30)
    def load_overview(k):
        return (
            db.get_dept_breakdown(FILTERS),
            db.get_position_breakdown(FILTERS),
            db.get_hiring_trend(FILTERS),
            db.get_age_distribution(FILTERS),
        )

    dept_df, pos_df, hire_df, age_df = load_overview(str(FILTERS))

    col1, col2 = st.columns(2)

    with col1:
        if not dept_df.empty:
            fig = px.bar(dept_df, x="count", y="department", orientation="h",
                         color="count", color_continuous_scale="emrld",
                         title="Headcount by Department")
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    with col2:
        if not pos_df.empty:
            fig = px.pie(pos_df, values="count", names="position",
                         color_discrete_sequence=COLORS,
                         title="Distribution by Position",
                         hole=0.45)
            fig.update_traces(textposition="outside", textfont_size=11)
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        if not hire_df.empty:
            fig = px.area(hire_df, x="year", y="count",
                          color_discrete_sequence=["#10b981"],
                          title="Hiring Trend by Year")
            fig.update_traces(fill="tozeroy", fillcolor="rgba(16,185,129,0.15)",
                              line_color="#10b981", line_width=2)
            st.plotly_chart(apply_dark(fig, 280), use_container_width=True)

    with col4:
        if not age_df.empty:
            fig = px.bar(age_df, x="age_group", y="count",
                         color="count", color_continuous_scale="Blues",
                         title="Age Distribution")
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(apply_dark(fig, 280), use_container_width=True)


# ── TAB 2: SALARY ──────────────────────────────────────────────────────────
with tab2:
    st.markdown('<div class="section-title">Compensation Analysis</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=30)
    def load_salary(k):
        return (
            db.get_dept_breakdown(FILTERS),
            db.get_position_breakdown(FILTERS),
            db.get_gender_salary(FILTERS),
        )

    dept_sal, pos_sal, gender_sal = load_salary(str(FILTERS))

    col1, col2 = st.columns(2)

    with col1:
        if not dept_sal.empty:
            ds = dept_sal.sort_values("avg_salary", ascending=True)
            fig = px.bar(ds, x="avg_salary", y="department", orientation="h",
                         color="avg_salary", color_continuous_scale="teal",
                         title="Average Salary by Department")
            fig.update_coloraxes(showscale=False)
            fig.update_xaxes(tickprefix="$", tickformat=",")
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    with col2:
        if not pos_sal.empty:
            fig = px.bar(pos_sal, x="position", y="avg_salary",
                         color="avg_salary", color_continuous_scale="teal",
                         text="avg_salary", title="Average Salary by Position")
            fig.update_traces(texttemplate="$%{text:,.0f}", textposition="outside",
                              textfont_color="#94a3b8")
            fig.update_coloraxes(showscale=False)
            fig.update_yaxes(tickprefix="$", tickformat=",")
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    if not gender_sal.empty:
        st.markdown('<div class="section-title">Gender Pay Comparison</div>', unsafe_allow_html=True)
        fig = px.bar(gender_sal, x="position", y="avg_salary", color="gender",
                     barmode="group", color_discrete_map={"Male": "#3b82f6", "Female": "#f59e0b"},
                     title="Salary by Position & Gender")
        fig.update_yaxes(tickprefix="$", tickformat=",")
        st.plotly_chart(apply_dark(fig, 300), use_container_width=True)

    # Salary stats table
    if not dept_sal.empty:
        st.markdown('<div class="section-title">Salary Summary by Department</div>', unsafe_allow_html=True)
        display_df = dept_sal[["department","count","avg_salary","avg_perf","attrition_rate"]].copy()
        display_df.columns = ["Department","Headcount","Avg Salary ($)","Avg Performance","Attrition %"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)


# ── TAB 3: ATTRITION ───────────────────────────────────────────────────────
with tab3:
    st.markdown('<div class="section-title">Attrition & Retention Analysis</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=30)
    def load_attrition(k):
        return (
            db.get_status_distribution(FILTERS),
            db.get_dept_breakdown(FILTERS),
            db.get_satisfaction_perf(FILTERS),
        )

    status_df, dept_attr, sat_df = load_attrition(str(FILTERS))

    col1, col2 = st.columns(2)

    with col1:
        if not status_df.empty:
            fig = px.pie(status_df, values="count", names="status",
                         color="status",
                         color_discrete_map={
                             "Active":     "#10b981",
                             "Resigned":   "#ef4444",
                             "Terminated": "#f59e0b",
                             "Retired":    "#8b5cf6",
                         },
                         title="Employment Status Distribution",
                         hole=0.5)
            fig.update_traces(textposition="outside")
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    with col2:
        if not dept_attr.empty:
            da = dept_attr.sort_values("attrition_rate", ascending=True)
            fig = px.bar(da, x="attrition_rate", y="department", orientation="h",
                         color="attrition_rate",
                         color_continuous_scale=["#064e3b","#10b981","#f59e0b","#ef4444"],
                         title="Attrition Rate by Department (%)")
            fig.update_coloraxes(showscale=False)
            fig.update_xaxes(ticksuffix="%")
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        if not sat_df.empty:
            fig = px.bar(sat_df, x="satisfaction", y="attrition_rate",
                         color="attrition_rate",
                         color_continuous_scale=["#10b981","#f59e0b","#ef4444"],
                         title="Attrition Rate by Job Satisfaction (%)")
            fig.update_coloraxes(showscale=False)
            fig.update_yaxes(ticksuffix="%")
            st.plotly_chart(apply_dark(fig, 280), use_container_width=True)

    with col4:
        if not sat_df.empty:
            fig = px.bar(sat_df, x="satisfaction", y="count",
                         color_discrete_sequence=["#3b82f6"],
                         title="Headcount by Job Satisfaction")
            st.plotly_chart(apply_dark(fig, 280), use_container_width=True)


# ── TAB 4: PERFORMANCE ─────────────────────────────────────────────────────
with tab4:
    st.markdown('<div class="section-title">Performance & Training Analysis</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=30)
    def load_performance(k):
        return (
            db.get_dept_breakdown(FILTERS),
            db.get_position_breakdown(FILTERS),
            db.get_satisfaction_perf(FILTERS),
        )

    dept_perf, pos_perf, sat_perf = load_performance(str(FILTERS))

    col1, col2 = st.columns(2)

    with col1:
        if not dept_perf.empty:
            dp = dept_perf.sort_values("avg_perf", ascending=True)
            fig = px.bar(dp, x="avg_perf", y="department", orientation="h",
                         color="avg_perf", color_continuous_scale="Plasma",
                         title="Average Performance Score by Department")
            fig.update_coloraxes(showscale=False)
            fig.update_xaxes(range=[0, 5])
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    with col2:
        if not sat_perf.empty:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=sat_perf["satisfaction"], y=sat_perf["avg_perf"],
                name="Avg Performance",
                marker_color=COLORS[0],
            ))
            fig.add_trace(go.Scatter(
                x=sat_perf["satisfaction"], y=sat_perf["attrition_rate"],
                name="Attrition %", yaxis="y2",
                mode="lines+markers",
                marker=dict(color="#ef4444", size=8),
                line=dict(color="#ef4444", width=2),
            ))
            fig.update_layout(
                title="Performance & Attrition vs Satisfaction",
                yaxis=dict(title="Avg Score", range=[0, 5]),
                yaxis2=dict(title="Attrition %", overlaying="y", side="right", ticksuffix="%"),
                legend=dict(orientation="h", y=1.15),
            )
            st.plotly_chart(apply_dark(fig, 320), use_container_width=True)

    if not pos_perf.empty:
        col3, col4 = st.columns(2)
        with col3:
            fig = px.bar(pos_perf, x="position", y="avg_perf",
                         color="avg_perf", color_continuous_scale="Plasma",
                         title="Avg Performance by Position",
                         text="avg_perf")
            fig.update_traces(texttemplate="%{text:.2f}", textposition="outside",
                              textfont_color="#94a3b8")
            fig.update_coloraxes(showscale=False)
            fig.update_yaxes(range=[0, 5.5])
            st.plotly_chart(apply_dark(fig, 280), use_container_width=True)
        with col4:
            fig = px.bar(pos_perf, x="position", y="avg_salary",
                         color="position", color_discrete_sequence=COLORS,
                         title="Avg Salary by Position")
            fig.update_yaxes(tickprefix="$", tickformat=",")
            fig.update_layout(showlegend=False)
            st.plotly_chart(apply_dark(fig, 280), use_container_width=True)


# ── TAB 5: EMPLOYEES ───────────────────────────────────────────────────────
with tab5:
    st.markdown('<div class="section-title">Employee Records</div>', unsafe_allow_html=True)

    inner_tabs = st.tabs(["📋 Browse", "➕ Add Employee", "✏️ Update / Delete"])

    # ── Browse ──────────────────────────────────────────────────────────────
    with inner_tabs[0]:
        search = st.text_input("🔍 Search by Employee ID (e.g. EMP0042)", "")
        limit  = st.slider("Max records to display", 10, 500, 100, step=10)

        @st.cache_data(ttl=15)
        def load_table(k, lim):
            return db.get_employees_table(FILTERS, lim)

        emp_df = load_table(str(FILTERS), limit)

        if search:
            emp_df = emp_df[emp_df["employee_id"].str.contains(search.upper(), na=False)]

        if not emp_df.empty:
            # Style the status column
            def style_status(val):
                colors = {
                    "Active":     "color:#34d399;font-weight:500",
                    "Resigned":   "color:#fca5a5;font-weight:500",
                    "Terminated": "color:#fdba74;font-weight:500",
                    "Retired":    "color:#a5b4fc;font-weight:500",
                }
                return colors.get(val, "")

            styled = emp_df.style.applymap(style_status, subset=["status"])
            st.dataframe(styled, use_container_width=True, hide_index=True)
            st.caption(f"Showing {len(emp_df)} records")
        else:
            st.info("No employees match current filters.")

    # ── Add Employee ────────────────────────────────────────────────────────
    with inner_tabs[1]:
        st.markdown("#### Add New Employee")
        with st.form("add_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            with c1:
                dept     = st.selectbox("Department", db.DEPARTMENTS)
                position = st.selectbox("Position",   db.POSITIONS)
                gender   = st.selectbox("Gender",     db.GENDERS)
            with c2:
                education = st.selectbox("Education", db.EDUCATIONS)
                status    = st.selectbox("Status",    db.STATUSES)
                sat       = st.selectbox("Job Satisfaction", db.SATISFACTIONS)
            with c3:
                age       = st.number_input("Age",          min_value=18, max_value=70, value=30)
                salary    = st.number_input("Salary ($)",   min_value=20000, max_value=250000, value=60000, step=1000)
                tenure    = st.number_input("Tenure (yrs)", min_value=0, max_value=40, value=2)

            c4, c5 = st.columns(2)
            with c4:
                perf     = st.slider("Performance Score", 1.0, 5.0, 3.0, step=0.1)
                promoted = st.selectbox("Promoted", ["Yes", "No"])
            with c5:
                overtime  = st.selectbox("Overtime", ["Yes", "No"])
                hire_year = st.number_input("Hire Year", min_value=2000, max_value=2024, value=2023)

            submitted = st.form_submit_button("➕ Add Employee", use_container_width=True)
            if submitted:
                from datetime import datetime
                new_emp = {
                    "department": dept, "position": position, "gender": gender,
                    "education": education, "status": status, "job_satisfaction": sat,
                    "age": age, "salary": salary, "tenure_years": tenure,
                    "performance_score": perf, "promoted": promoted,
                    "overtime": overtime, "hire_year": hire_year,
                    "experience_years": max(0, age - 22),
                    "absent_days": 0, "training_hours": 0,
                    "hire_date": datetime(hire_year, 1, 1),
                }
                emp_id = db.add_employee(new_emp)
                st.success(f"✅ Employee **{emp_id}** added successfully!")
                st.cache_data.clear()

    # ── Update / Delete ─────────────────────────────────────────────────────
    with inner_tabs[2]:
        st.markdown("#### Update or Delete an Employee")
        emp_id_input = st.text_input("Enter Employee ID (e.g. EMP0042)").upper()

        if emp_id_input:
            # Find employee
            found = list(db.get_collection().find({"employee_id": emp_id_input}, {"_id": 0}))
            if not found:
                st.warning(f"Employee **{emp_id_input}** not found.")
            else:
                emp = found[0]
                st.json(emp)
                st.markdown("---")

                action = st.radio("Action", ["Update Salary", "Update Status", "Delete Employee"])

                if action == "Update Salary":
                    new_sal = st.number_input("New Salary ($)", min_value=20000, max_value=250000,
                                             value=emp.get("salary", 60000), step=1000)
                    if st.button("✅ Update Salary"):
                        n = db.update_employee(emp_id_input, {"salary": new_sal})
                        st.success(f"Updated {n} record(s).") if n else st.error("No changes made.")
                        st.cache_data.clear()

                elif action == "Update Status":
                    new_status = st.selectbox("New Status", db.STATUSES,
                                             index=db.STATUSES.index(emp.get("status","Active")))
                    if st.button("✅ Update Status"):
                        n = db.update_employee(emp_id_input, {"status": new_status})
                        st.success(f"Updated {n} record(s).") if n else st.error("No changes made.")
                        st.cache_data.clear()

                elif action == "Delete Employee":
                    st.error(f"⚠️ This will permanently delete **{emp_id_input}**.")
                    confirm = st.checkbox("I understand this is irreversible")
                    if confirm and st.button("🗑️ Delete Employee", type="primary"):
                        n = db.delete_employee(emp_id_input)
                        st.success(f"Deleted {n} record(s).") if n else st.error("Nothing deleted.")
                        st.cache_data.clear()


# ── Footer ─────────────────────────────────────────────────────────────────
st.divider()
st.markdown(
    '<p style="text-align:center;color:#334155;font-size:0.75rem">'
    'HR Analytics Dashboard • MongoDB + Python + Streamlit • Built by Uzair 2026'
    '</p>',
    unsafe_allow_html=True
)
