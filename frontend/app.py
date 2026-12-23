import os
from pathlib import Path
from datetime import datetime
import json
import requests
import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_BASE_URL = os.getenv(
    "INFRAMATE_API_URL",
    "http://127.0.0.1:8000"
)

st.set_page_config(
    page_title="InfraMate",
    page_icon="",
    layout="wide"
)


# --------------------------------------------------
# INFRAMATE PREMIUM DESIGN SYSTEM
# --------------------------------------------------

st.markdown("""
<style>

/* Premium incident tables */
[data-testid="stDataFrame"] {
    background: #122137;
    border: 1px solid #344d6b;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.16);
}

/* Premium section containers */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(20, 36, 58, 0.55);
    border: 1px solid #304762;
    border-radius: 14px;
}

/* Premium form styling */
[data-testid="stForm"] {
    background: rgba(20, 36, 58, 0.65);
    border: 1px solid #304762;
    border-radius: 14px;
    padding: 20px;
}

.stApp {
    background:
        radial-gradient(ellipse at top left, #172c4a 0%, transparent 42%),
        linear-gradient(135deg, #080f1c 0%, #0d1728 55%, #101d30 100%);
    color: #e6edf7;
}

[data-testid="stAppViewContainer"] {
    background: transparent;
}

.main .block-container {
    max-width: 1550px;
    padding: 2rem 2.5rem 3rem;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #101b2d, #0b1422);
    border-right: 1px solid #263a55;
}

[data-testid="stSidebar"] > div:first-child {
    background: transparent;
}

h1 {
    color: #f0f6ff !important;
    font-size: 2.35rem !important;
    font-weight: 800 !important;
    letter-spacing: -1px;
}

h2, h3 {
    color: #e1edff !important;
    font-weight: 700 !important;
    letter-spacing: -0.3px;
}

p, label, .stMarkdown {
    color: #c2d0e2;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #192b43, #122137);
    border: 1px solid #304762;
    border-radius: 16px;
    padding: 22px 20px;
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.18);
    transition: all 0.2s ease;
}

[data-testid="stMetric"]:hover {
    border-color: #3998e8;
    transform: translateY(-2px);
}

[data-testid="stMetricLabel"] {
    color: #a9bdd5 !important;
    font-size: 0.9rem;
}

[data-testid="stMetricValue"] {
    color: #75c2ff !important;
    font-size: 2rem;
    font-weight: 800;
}

.stButton > button,
.stFormSubmitButton > button {
    background: linear-gradient(110deg, #1976d2, #168fc5);
    color: #ffffff;
    border: 1px solid #328fd5;
    border-radius: 10px;
    padding: 0.55rem 1.2rem;
    font-weight: 650;
    transition: all 0.2s ease;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: linear-gradient(110deg, #258eea, #20a6d9);
    color: white;
    border-color: #66bdff;
    transform: translateY(-1px);
}

input, textarea {
    background-color: #14243a !important;
    color: #eaf3ff !important;
    border-radius: 9px !important;
}

[data-baseweb="select"] > div {
    background-color: #14243a;
    border-color: #304762;
    border-radius: 9px;
}

[data-testid="stDataFrame"] {
    border: 1px solid #304762;
    border-radius: 12px;
    overflow: hidden;
}

[data-testid="stAlert"] {
    border-radius: 12px;
    border: 1px solid #304762;
}

[data-testid="stExpander"] {
    background: #14243a;
    border: 1px solid #304762;
    border-radius: 12px;
}

[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, #168bd2, #4bc7ed);
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1 {
    color: #75c2ff !important;
    font-size: 1.8rem !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 8px 10px;
    border-radius: 9px;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: #1c3049;
}

hr {
    border-color: #304762;
}

::selection {
    background: #1976d2;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# API FUNCTIONS
# --------------------------------------------------

def api_get(endpoint):
    try:
        response = requests.get(
            f"{API_BASE_URL}{endpoint}",
            timeout=15
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"API request failed: {error}")
        return None


def api_post(endpoint, payload=None):
    try:
        response = requests.post(
            f"{API_BASE_URL}{endpoint}",
            json=payload,
            timeout=180
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"API request failed: {error}")
        if getattr(error, "response", None) is not None:
            st.error(error.response.text)
        return None


def api_patch(endpoint, payload):
    try:
        response = requests.patch(
            f"{API_BASE_URL}{endpoint}",
            json=payload,
            timeout=15
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"API request failed: {error}")
        if getattr(error, "response", None) is not None:
            st.error(error.response.text)
        return None


# --------------------------------------------------
# HEADER
# --------------------------------------------------

# --------------------------------------------------
# PROFESSIONAL DASHBOARD HEADER
# --------------------------------------------------

header_left, header_right = st.columns([3, 1])

with header_left:
    st.title("InfraMate")
    st.caption("AI-POWERED INFRASTRUCTURE OPERATIONS PLATFORM")
    st.markdown("**DETECT  |  INVESTIGATE  |  APPROVE  |  RESOLVE**")

with header_right:
    st.markdown("### System Status")
    health = api_get("/health")

    if health:
        st.success("● Backend Connected")
    else:
        st.error("● Backend Disconnected")

st.divider()

# --------------------------------------------------
# LOAD INCIDENTS
# --------------------------------------------------

incident_response = api_get("/incidents")

if incident_response:
    incidents = incident_response.get("incidents", [])
else:
    incidents = []

incident_lookup = {
    item["incident_id"]: item
    for item in incidents
    if "incident_id" in item
}

# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

st.sidebar.markdown(
    """
    <div style="padding:18px 8px 22px 8px;">
        <div style="font-size:27px;font-weight:850;color:#75c2ff;">
            ◈ InfraMate
        </div>
        <div style="font-size:11px;letter-spacing:2px;color:#91a9c5;">
            INTELLIGENT OPERATIONS
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.divider()
st.sidebar.markdown("### WORKSPACE")

navigation_options = {
    "◈  Overview": "Overview",
    "⚡  Incident Management": "Incident Management",
    "✦  Investigation Centre": "Investigation Centre",
    "✓  Approval Centre": "Approval Centre",
    "⚙  Remediation Centre": "Remediation Centre",
    "▤  Incident History": "Incident History",
    "●  Notification Centre": "Notification Centre",
}

selected_navigation = st.sidebar.radio(
    "Navigate",
    list(navigation_options.keys()),
    label_visibility="collapsed"
)

section = navigation_options[selected_navigation]

st.sidebar.divider()

st.sidebar.markdown(
    """
    <div style="background:#172b43;padding:15px;border-radius:12px;
                border:1px solid #304762;">
        <div style="color:#75c2ff;font-weight:700;">
            INFRASTRUCTURE AI
        </div>
        <div style="font-size:12px;color:#a9bdd5;margin-top:6px;">
            Version 1.0<br>
            Detect. Investigate.<br>
            Approve. Resolve.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# HEALTH HISTORY STORAGE
# --------------------------------------------------

HEALTH_HISTORY_FILE = Path(__file__).resolve().parent / "health_history.json"


def save_health_snapshot(health):
    from datetime import datetime, timezone

    history = []

    if HEALTH_HISTORY_FILE.exists():
        try:
            history = json.loads(HEALTH_HISTORY_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            history = []

    history.append({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "availability": round(
            sum(health.values()) / len(health) * 100, 1
        ) if health else 0
    })

    history = history[-288:]
    HEALTH_HISTORY_FILE.write_text(json.dumps(history, indent=2))

# --------------------------------------------------
# LIVE INFRASTRUCTURE HEALTH
# --------------------------------------------------

def check_service_health():
    services = {
        "FastAPI Backend": f"{API_BASE_URL}/health",
        "Prometheus": "http://127.0.0.1:9092/-/healthy",
        "Grafana": "http://127.0.0.1:3002/api/health",
        "Node Exporter": "http://127.0.0.1:9101/metrics",
        "Blackbox Exporter": "http://127.0.0.1:9115/-/healthy",
        "Alertmanager": "http://127.0.0.1:9093/-/healthy",
    }

    results = {}

    for name, url in services.items():
        try:
            response = requests.get(url, timeout=3)
            results[name] = response.status_code == 200
        except requests.RequestException:
            results[name] = False

    return results


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if section == "Overview":
    st_autorefresh(interval=30000, key="inframate_refresh")

    st.header("Operations Overview")
    st.caption(
        "Real-time visibility into infrastructure incidents, "
        "operational health, and response activity."
    )

    st.divider()
    st.subheader("Live Infrastructure Health")
    st.caption("Live connectivity checks for InfraMate services.")

    health = check_service_health()
    save_health_snapshot(health)

    operational = sum(health.values())
    unavailable = len(health) - operational
    availability = (operational / len(health) * 100) if health else 0

    st.markdown("#### Service Availability Summary")

    metric1, metric2, metric3 = st.columns(3)

    with metric1:
        st.metric("Availability", f"{availability:.1f}%")

    with metric2:
        st.metric("Operational Services", operational)

    with metric3:
        st.metric("Unavailable Services", unavailable)

    st.caption(
        f"Last health check: {datetime.now().strftime('%d %b %Y, %I:%M:%S %p')}"
    )

    st.divider()
    st.subheader("Infrastructure Availability Trend")
    st.caption("Historical service availability from recorded health checks.")

    try:
        history = json.loads(HEALTH_HISTORY_FILE.read_text())

        if history:
            history_df = pd.DataFrame(history)
            history_df["timestamp"] = pd.to_datetime(
                history_df["timestamp"]
            )
            history_df = history_df.set_index("timestamp")

            last_24h = history_df[
                history_df.index >= (
                    pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=24)
                )
            ]

            if not last_24h.empty:
                avg_availability = last_24h["availability"].mean()
                lowest_availability = last_24h["availability"].min()
                total_checks = len(last_24h)

                st.markdown("#### Last 24 Hours")

                m1, m2, m3 = st.columns(3)

                with m1:
                    st.metric("Average Availability",
                              f"{avg_availability:.1f}%")

                with m2:
                    st.metric("Lowest Availability",
                              f"{lowest_availability:.1f}%")

                with m3:
                    st.metric("Health Checks", total_checks)

                st.line_chart(
                    last_24h[["availability"]],
                    y="availability",
                    height=220
                )
            else:
                st.info("24-hour history is building. Keep the dashboard running.")
        else:
            st.info("Availability history will appear after health checks.")
    except (OSError, ValueError, KeyError):
        st.info("Availability history is not available yet.")

    health_columns = st.columns(3)

    for index, (service, is_healthy) in enumerate(health.items()):
        with health_columns[index % 3]:
            with st.container(border=True):
                if is_healthy:
                    st.markdown(f"###  {service}")
                    st.success("Operational")
                else:
                    st.markdown(f"###  {service}")
                    st.error("Unavailable")

    st.caption(
        f"{sum(health.values())}/{len(health)} services operational"
    )

    total = len(incidents)

    open_count = sum(
        1 for item in incidents
        if item.get("status") == "open"
    )

    investigating_count = sum(
        1 for item in incidents
        if item.get("status") == "investigating"
    )

    approved_count = sum(
        1 for item in incidents
        if item.get("status") == "approved"
    )

    resolved_count = sum(
        1 for item in incidents
        if item.get("status") == "resolved"
    )

    rejected_count = sum(
        1 for item in incidents
        if item.get("status") == "rejected"
    )

    st.markdown("### Operational Snapshot")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Incidents", total)

    with col2:
        st.metric("Open Incidents", open_count)

    with col3:
        st.metric("Investigating", investigating_count)

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    col4, col5, col6 = st.columns(3)

    with col4:
        st.metric("Approved", approved_count)

    with col5:
        st.metric("Resolved", resolved_count)

    with col6:
        st.metric("Rejected", rejected_count)


    st.divider()
    st.subheader("Incident Performance KPIs")

    total_kpi = len(incidents)
    resolved_kpi = sum(
        1 for item in incidents if item.get("status") == "resolved"
    )
    active_kpi = sum(
        1 for item in incidents
        if item.get("status") in ("open", "investigating")
    )
    critical_kpi = sum(
        1 for item in incidents
        if item.get("severity", "").lower() == "high"
    )

    resolution_rate = (
        resolved_kpi / total_kpi * 100 if total_kpi else 0
    )

    resolution_times = []
    for item in incidents:
        if item.get("created_at") and item.get("resolved_at"):
            created = pd.to_datetime(
                item["created_at"], utc=True, errors="coerce"
            )
            resolved = pd.to_datetime(
                item["resolved_at"], utc=True, errors="coerce"
            )

            if pd.notna(created) and pd.notna(resolved):
                minutes = (resolved - created).total_seconds() / 60
                if minutes >= 0:
                    resolution_times.append(minutes)

    mttr = (
        sum(resolution_times) / len(resolution_times)
        if resolution_times else None
    )

    k1, k2, k3, k4, k5 = st.columns(5)

    with k1:
        st.metric("Resolution Rate", f"{resolution_rate:.1f}%")

    with k2:
        st.metric("Resolved Incidents", resolved_kpi)

    with k3:
        st.metric("Active Incidents", active_kpi)

    with k4:
        st.metric("High-Severity Incidents", critical_kpi)

    with k5:
        st.metric(
            "Mean Time to Resolve",
            f"{mttr:.1f} min" if mttr is not None else "N/A"
        )
        st.caption(
            f"Based on {len(resolution_times)} timestamped incidents"
        )

    st.divider()
    st.subheader("Incident Trend Analysis")
    st.caption("Incident activity based on recorded incident data.")

    if incidents:
        incident_df = pd.DataFrame(incidents)

        incident_df["created_at"] = pd.to_datetime(
            incident_df["created_at"], utc=True, errors="coerce"
        )
        incident_df = incident_df.dropna(subset=["created_at"])

        trend_col, severity_col = st.columns(2)

        with trend_col:
            with st.container(border=True):
                st.markdown("#### Daily Incident Creation")

                if not incident_df.empty:
                    daily_incidents = (
                        incident_df
                        .set_index("created_at")
                        .resample("D")
                        .size()
                        .rename("Incidents")
                    )
                    st.bar_chart(daily_incidents)

        with severity_col:
            with st.container(border=True):
                st.markdown("#### Severity Distribution")
                severity_counts = (
                    incident_df["severity"]
                    .fillna("unknown")
                    .str.title()
                    .value_counts()
                )
                st.bar_chart(severity_counts)

        st.markdown("#### Incident Status Summary")

        status_counts = (
            incident_df["status"]
            .fillna("unknown")
            .str.title()
            .value_counts()
        )
        st.bar_chart(status_counts)

    else:
        st.info("No incidents available for trend analysis yet.")

    st.divider()
    st.subheader("Performance & Analytics")
    st.caption("Incident distribution across operational categories.")

    metrics = api_get("/metrics") or {}

    status_data = metrics.get("status_breakdown", {})
    severity_data = metrics.get("severity_breakdown", {})

    chart1, chart2 = st.columns(2)

    with chart1:
        with st.container(border=True):
            st.markdown("#### Incident Status")
            st.caption("Current incident lifecycle distribution")

            if status_data:
                st.bar_chart(
                    pd.Series(status_data, name="Incidents"),
                    height=260
                )
            else:
                st.info("No status analytics available.")

    with chart2:
        with st.container(border=True):
            st.markdown("#### Incident Severity")
            st.caption("Distribution by severity level")

            if severity_data:
                st.bar_chart(
                    pd.Series(severity_data, name="Incidents"),
                    height=260
                )
            else:
                st.info("No severity analytics available.")

    st.divider()

    st.subheader("Recent Incidents")

    if incidents:
        st.dataframe(
            pd.DataFrame(incidents),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No incidents available.")

    if st.button("Refresh Dashboard"):
        st.rerun()


# --------------------------------------------------
# INCIDENT MANAGEMENT
# --------------------------------------------------

elif section == "Incident Management":

    st.header("Incident Management")
    st.caption(
        "Centralized incident operations: create, track, "
        "and manage infrastructure events."
    )

    st.subheader("Create New Incident")
    st.caption("Register a new infrastructure incident for investigation.")

    with st.form("create_incident_form"):

        title = st.text_input("Incident Title")

        description = st.text_area(
            "Incident Description"
        )

        severity = st.selectbox(
            "Severity",
            ["low", "medium", "high", "critical"]
        )

        source = st.text_input(
            "Incident Source",
            value="manual"
        )

        submitted = st.form_submit_button(
            "Create Incident"
        )

        if submitted:

            if not title.strip() or not description.strip():
                st.warning(
                    "Please enter both title and description."
                )
            else:
                result = api_post(
                    "/incidents",
                    {
                        "title": title,
                        "description": description,
                        "severity": severity,
                        "source": source,
                    }
                )

                if result:
                    st.success("Incident created successfully.")
                    st.json(result)
                    st.rerun()

    st.divider()

    st.subheader("All Incidents")

    if incidents:
        st.dataframe(
            pd.DataFrame(incidents),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No incidents found.")


# --------------------------------------------------
# INVESTIGATION CENTRE
# --------------------------------------------------

elif section == "Investigation Centre":

    st.header("AI Investigation Centre")

    if not incident_lookup:
        st.info("No incidents available for investigation.")

    else:

        selected_id = st.selectbox(
            "Select Incident",
            list(incident_lookup.keys()),
            format_func=lambda x: (
                f"{x} - {incident_lookup[x].get('title', '')}"
            )
        )

        selected = incident_lookup[selected_id]

        st.info(
            f"Selected incident: {selected.get('title', '')}"
        )

        st.write(
            f"Description: {selected.get('description', '')}"
        )

        st.write(
            f"Current status: {selected.get('status', '')}"
        )

        if st.button(
            "Investigate Incident",
            type="primary"
        ):

            with st.spinner(
                "Collecting evidence and analysing with local AI..."
            ):

                result = api_post(
                    f"/incidents/{selected_id}/investigate"
                )

            if result:
                st.success("Investigation completed.")

                st.subheader("AI Investigation Confidence")

                score = result.get("confidence_score")
                level = result.get("confidence_level", "Unknown")
                basis = result.get("confidence_basis", "Not available")

                if score is not None:
                    col1, col2 = st.columns(2)

                    col1.metric(
                        "Confidence Score",
                        f"{score}%"
                    )

                    col2.metric(
                        "Confidence Level",
                        level
                    )

                    st.progress(
                        max(0, min(100, int(score))) / 100
                    )

                    st.caption(f"Confidence basis: {basis}")
                else:
                    st.warning(
                        "Confidence score is unavailable for this investigation."
                    )

                st.subheader("Investigation Results")
                st.json(result)

        st.divider()

        st.subheader("Existing Investigation")

        if st.button("Load Latest Incident Details"):

            details = api_get(
                f"/incidents/{selected_id}"
            )

            if details:
                st.json(details)


# --------------------------------------------------
# APPROVAL CENTRE
# --------------------------------------------------

elif section == "Approval Centre":

    st.header("Human Approval Centre")

    pending = [
        item for item in incidents
        if item.get("status") in ["open", "investigating"]
    ]

    if not pending:
        st.info("No incidents currently awaiting approval.")

    for item in pending:

        incident_id = item["incident_id"]

        with st.expander(
            f"{item.get('title', '')} | {incident_id}"
        ):

            st.write(
                f"Severity: {item.get('severity', '')}"
            )

            st.write(
                f"Description: {item.get('description', '')}"
            )

            st.write(
                f"Current status: {item.get('status', '')}"
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "Approve",
                    key=f"approve_{incident_id}"
                ):

                    result = api_patch(
                        f"/incidents/{incident_id}/status",
                        {"status": "approved"}
                    )

                    if result:
                        st.success("Incident approved.")
                        st.rerun()

            with col2:

                if st.button(
                    "Reject",
                    key=f"reject_{incident_id}"
                ):

                    result = api_patch(
                        f"/incidents/{incident_id}/status",
                        {"status": "rejected"}
                    )

                    if result:
                        st.warning("Incident rejected.")
                        st.rerun()


# --------------------------------------------------
# REMEDIATION CENTRE
# --------------------------------------------------

elif section == "Remediation Centre":

    st.header("Remediation Centre")
    st.caption(
        "Controlled infrastructure remediation with "
        "approval-based execution."
    )

    st.markdown(
        """
        <div style="
            background:linear-gradient(110deg,#182d43,#24364b);
            border:1px solid #45617e;
            border-radius:14px;
            padding:16px 20px;
            margin-bottom:18px;
        ">
            <div style="font-size:18px;font-weight:750;color:#8bd0ff;">
                ⚙ Safe Remediation Operations
            </div>
            <div style="font-size:13px;color:#c1d5e9;margin-top:6px;">
                Approved incidents, explicit execution confirmation,
                and auditable remediation history.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.warning(
        "Remediation requires an approved incident and "
        "explicit execution confirmation."
    )

    approved = [
        item for item in incidents
        if item.get("status") == "approved"
    ]

    if not approved:

        st.info("No approved incidents available.")

    else:

        incident_ids = [
            item["incident_id"]
            for item in approved
        ]

        selected_id = st.selectbox(
            "Select Approved Incident",
            incident_ids,
            format_func=lambda x: (
                f"{x} - {incident_lookup[x].get('title', '')}"
            )
        )

        st.subheader("Available Remediation")

        selected_incident = incident_lookup[selected_id]
        incident_text = (
            selected_incident.get("title", "") + " " +
            selected_incident.get("description", "")
        ).lower()

        playbook_options = []

        if "disk" in incident_text:
            playbook_options.append("cleanup_demo_logs")

        if "nginx" in incident_text:
            playbook_options.append("check_nginx")

        if not playbook_options:
            playbook_options = ["No compatible playbook"]

        playbook = st.selectbox(
            "Select Playbook",
            playbook_options,
            key=f"remediation_playbook_{selected_id}"
        )

        if playbook == "cleanup_demo_logs":
            st.info(
                "Disk incident: cleans files only inside the "
                "InfraMate demo-logs directory."
            )
        elif playbook == "check_nginx":
            st.info(
                "Nginx incident: performs read-only service "
                "and configuration checks."
            )
        else:
            st.warning(
                "No approved remediation playbook matches this incident."
            )

        confirmation = st.text_input(
            "Type EXECUTE to confirm remediation"
        )

        if st.button(
            "Execute Approved Remediation",
            type="primary",
            disabled=playbook not in (
                "cleanup_demo_logs",
                "check_nginx"
            )
        ):

            if confirmation != "EXECUTE":

                st.error(
                    "Please type EXECUTE to confirm."
                )

            else:

                with st.spinner(
                    "Running Ansible remediation and verification..."
                ):

                    result = api_post(
                        f"/incidents/{selected_id}/remediate",
                        {
                            "playbook_name": playbook,
                            "confirmation": confirmation
                        }
                    )

                if result:
                    st.success(
                        "Remediation request completed."
                    )
                    st.json(result)

        st.divider()

        st.subheader("Remediation Execution History")

        history_response = api_get(
            f"/incidents/{selected_id}/remediation-history"
        )

        if history_response:

            history = history_response.get("history", [])

            if history:

                st.caption(
                    f"{len(history)} recorded remediation execution(s)"
                )

                for execution in history:

                    status = execution.get(
                        "execution_status", "unknown"
                    ).lower()

                    verification = execution.get(
                        "verification_status", "UNKNOWN"
                    )

                    status_color = (
                        "green" if status == "success"
                        else "red" if status in ("failed", "timeout")
                        else "orange"
                    )

                    with st.container(border=True):

                        col1, col2 = st.columns([3, 1])

                        with col1:
                            st.markdown(
                                f"**Execution #{execution.get('execution_id', 'N/A')}**"
                            )
                            st.caption(
                                execution.get("executed_at", "Timestamp unavailable")
                            )

                        with col2:
                            st.markdown(
                                f":{status_color}[{status.upper()}]"
                            )

                        st.write(
                            f"**Playbook:** `{execution.get('playbook_name', 'Unknown')}`"
                        )

                        st.write(
                            f"**Verification:** {verification}"
                        )

                        with st.expander("View Ansible execution logs"):
                            st.code(
                                execution.get("output", "No output recorded."),
                                language="text"
                            )

            else:

                st.info(
                    "No remediation executions recorded yet."
                )


# --------------------------------------------------
# INCIDENT HISTORY
# --------------------------------------------------

elif section == "Incident History":

    st.header("Incident History")
    st.caption(
        "Review incident lifecycle changes, historical records, "
        "and downloadable incident reports."
    )

    st.markdown(
        """
        <div style="
            background:linear-gradient(110deg,#142b47,#183957);
            border:1px solid #34709c;
            border-radius:14px;
            padding:16px 20px;
            margin-bottom:18px;
        ">
            <div style="font-size:18px;font-weight:750;color:#8bd0ff;">
                ▤ Incident Audit & Timeline
            </div>
            <div style="font-size:13px;color:#c1d5e9;margin-top:6px;">
                Track incident status transitions and preserve
                operational history.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if not incident_lookup:

        st.info("No incidents available.")

    else:

        selected_id = st.selectbox(
            "Select Incident",
            list(incident_lookup.keys()),
            format_func=lambda x: (
                f"{x} - {incident_lookup[x].get('title', '')}"
            )
        )

        st.subheader("Status Change History")

        history_response = api_get(
            f"/incidents/{selected_id}/history"
        )

        if history_response:

            history = history_response.get("history", [])

            if history:

                st.dataframe(
                    pd.DataFrame(history),
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.info(
                    "No status changes recorded yet."
                )

# --------------------------------------------------
    # PDF REPORT DOWNLOAD
    # --------------------------------------------------

    st.divider()
    st.subheader("Download Incident Report")

    if incident_lookup:

        report_id = st.selectbox(
            "Choose incident for PDF report",
            list(incident_lookup.keys()),
            key="pdf_report_incident"
        )

        if st.button("Generate PDF Report"):

            try:
                response = requests.get(
                    f"{API_BASE_URL}/incidents/{report_id}/report",
                    timeout=180
                )
                response.raise_for_status()

                st.download_button(
                    "Download Incident PDF",
                    data=response.content,
                    file_name=f"{report_id}_report.pdf",
                    mime="application/pdf"
                )

            except requests.RequestException as error:
                st.error(f"Report generation failed: {error}")


# --------------------------------------------------
elif section == "Notification Centre":

    st.header("Notification Centre")
    st.caption(
        "Centralized infrastructure alerts, incident updates, "
        "and operational notifications."
    )

    st.markdown(
        """
        <div style="
            background:linear-gradient(110deg,#142b47,#183957);
            border:1px solid #34709c;
            border-radius:14px;
            padding:16px 20px;
            margin-bottom:18px;
        ">
            <div style="font-size:18px;font-weight:750;color:#8bd0ff;">
                ◉ Operations Notification Feed
            </div>
            <div style="font-size:13px;color:#c1d5e9;margin-top:6px;">
                Monitor infrastructure alerts and incident activity
                from one unified workspace.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.caption(
        "Centralized infrastructure alerts, incident updates, "
        "and operational notifications."
    )

    st.markdown(
        """
        <div style="
            background:linear-gradient(110deg,#142b47,#183957);
            border:1px solid #34709c;
            border-radius:14px;
            padding:16px 20px;
            margin-bottom:18px;
        ">
            <div style="font-size:18px;font-weight:750;color:#8bd0ff;">
                ◉ Operations Notification Feed
            </div>
            <div style="font-size:13px;color:#c1d5e9;margin-top:6px;">
                Monitor infrastructure alerts and incident activity
                from one unified workspace.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.caption("Infrastructure alerts and incident updates")

    col_refresh, col_read_all = st.columns(2)

    if col_refresh.button("Refresh Notifications"):
        st.rerun()

    if col_read_all.button("Mark All as Read"):
        try:
            response = requests.patch(
                f"{API_BASE_URL}/notifications/read-all",
                timeout=15
            )
            response.raise_for_status()
            st.success("All notifications marked as read.")
            st.rerun()
        except requests.RequestException as error:
            st.error(f"Update failed: {error}")

    try:
        response = requests.get(
            f"{API_BASE_URL}/notifications",
            timeout=15
        )
        response.raise_for_status()
        notifications = response.json()

        unread = sum(
            1 for item in notifications
            if not item.get("is_read")
        )

        read_count = len(notifications) - unread

        incident_count = sum(
            1 for item in notifications
            if item.get("notification_type") == "incident"
        )

        alert_count = sum(
            1 for item in notifications
            if item.get("notification_type") == "alert"
        )

        resolution_count = sum(
            1 for item in notifications
            if item.get("notification_type") == "resolution"
        )

        read_percentage = (
            round((read_count / len(notifications)) * 100, 1)
            if notifications else 0
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Notifications", len(notifications))
        col2.metric("Unread Notifications", unread)
        col3.metric("Read Percentage", f"{read_percentage}%")

        col4, col5, col6 = st.columns(3)
        col4.metric("Incident Notifications", incident_count)
        col5.metric("Prometheus Alerts", alert_count)
        col6.metric("Resolution Notifications", resolution_count)

        st.divider()

        col1, col2 = st.columns(2)

        status_filter = col1.selectbox(
            "Filter by Status",
            ["All", "Unread Only", "Read Only"]
        )

        type_filter = col2.selectbox(
            "Filter by Type",
            ["All", "Incident", "Alert", "Resolution"]
        )

        filtered_notifications = notifications

        if status_filter == "Unread Only":
            filtered_notifications = [
                item for item in filtered_notifications
                if not item.get("is_read")
            ]
        elif status_filter == "Read Only":
            filtered_notifications = [
                item for item in filtered_notifications
                if item.get("is_read")
            ]

        if type_filter != "All":
            filtered_notifications = [
                item for item in filtered_notifications
                if item.get("notification_type", "").lower()
                == type_filter.lower()
            ]

        if filtered_notifications:
            for item in filtered_notifications:
                notification_id = item["notification_id"]
                status = "Read" if item.get("is_read") else "Unread"

                with st.container(border=True):
                    st.subheader(item["title"])
                    st.write(item["message"])
                    st.caption(
                        f"Type: {item['notification_type']} | "
                        f"Status: {status} | "
                        f"Created: {item['created_at']}"
                    )

                    if not item.get("is_read"):
                        if st.button(
                            "Mark as Read",
                            key=f"read_{notification_id}"
                        ):
                            read_response = requests.patch(
                                f"{API_BASE_URL}/notifications/"
                                f"{notification_id}/read",
                                timeout=15
                            )
                            read_response.raise_for_status()
                            st.rerun()
        else:
            st.info("No notifications match the selected filters.")

    except requests.RequestException as error:
        st.error(f"Unable to load notifications: {error}")


# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "InfraMate | AI-powered Infrastructure Operations Assistant | "
    "Local AI | Evidence-based Investigation | Human Approval"
)
