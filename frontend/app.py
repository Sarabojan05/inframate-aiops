import os
import json
import requests
import pandas as pd
import streamlit as st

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

st.title("InfraMate")
st.caption(
    "AI-powered Infrastructure Operations Assistant"
)

st.markdown(
    "**Detect. Investigate. Approve. Resolve.**"
)

health = api_get("/health")

if health:
    st.success("Backend API connected")
else:
    st.error("Backend API disconnected")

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

section = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Incident Management",
        "Investigation Centre",
        "Approval Centre",
        "Remediation Centre",
        "Incident History",
        "Notification Centre",
    ]
)

st.sidebar.divider()
st.sidebar.caption("InfraMate | Version 1.0")

# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if section == "Overview":

    st.header("Operations Overview")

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

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Incidents", total)
    col2.metric("Open Incidents", open_count)
    col3.metric("Investigating", investigating_count)

    col4, col5, col6 = st.columns(3)

    col4.metric("Approved", approved_count)
    col5.metric("Resolved", resolved_count)
    col6.metric("Rejected", rejected_count)


    st.subheader("Incident Analytics")

    metrics = api_get("/metrics") or {}

    status_data = metrics.get("status_breakdown", {})
    severity_data = metrics.get("severity_breakdown", {})

    chart1, chart2 = st.columns(2)

    with chart1:
        st.markdown("**Incidents by Status**")
        if status_data:
            st.bar_chart(pd.Series(status_data, name="Incidents"))
        else:
            st.info("No status analytics available.")

    with chart2:
        st.markdown("**Incidents by Severity**")
        if severity_data:
            st.bar_chart(pd.Series(severity_data, name="Incidents"))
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

    st.subheader("Create New Incident")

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

        playbook = st.selectbox(
            "Select Playbook",
            ["cleanup_demo_logs"]
        )

        st.write(
            "This playbook is restricted to the InfraMate "
            "demo-logs directory."
        )

        confirmation = st.text_input(
            "Type EXECUTE to confirm remediation"
        )

        if st.button(
            "Execute Approved Remediation",
            type="primary"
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

                st.dataframe(
                    pd.DataFrame(history),
                    use_container_width=True,
                    hide_index=True
                )

                latest = history[0]

                st.write(
                    "Latest verification status:",
                    latest.get("verification_status", "Unknown")
                )

                with st.expander("Latest Ansible Output"):

                    st.code(
                        latest.get("output", ""),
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
