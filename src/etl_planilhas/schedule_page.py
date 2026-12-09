"""Schedule management page for the SheetFlow dashboard."""

import pandas as pd
import streamlit as st

from etl_planilhas.scheduler import (
    add_schedule,
    list_runs,
    list_schedules,
    run_schedule,
    set_enabled,
)


def show_schedule_page() -> None:
    st.subheader("Automations")
    st.caption("Schedule and monitor your spreadsheet processing jobs.")
    st.info(
        "Automatic runs require the local scheduler process to be running. "
        "Start it in a second terminal with: "
        "python -m etl_planilhas.scheduler serve"
    )
    with st.form("create_schedule", clear_on_submit=True):
        st.markdown("**New automation**")
        name = st.text_input("Automation name", value="Daily spreadsheet processing")
        frequency = st.selectbox(
            "Frequency",
            ["daily", "interval"],
            format_func=lambda x: "Every day" if x == "daily" else "Every N minutes",
        )
        daily_time = st.text_input(
            "Daily time (HH:MM, computer local time)", value="09:00"
        )
        interval = st.number_input(
            "Interval in minutes", min_value=1, max_value=10080, value=60, step=1
        )
        submitted = st.form_submit_button("Create automation", type="primary")
        if submitted:
            try:
                add_schedule(name, frequency, daily_time, int(interval))
                st.success("Automation created.")
            except ValueError as exc:
                st.error(str(exc))

    st.divider()
    st.markdown("**Your automations**")
    jobs = list_schedules()
    if not jobs:
        st.info("No automations yet. Create one above.")
    for job in jobs:
        with st.container(border=True):
            left, middle, right = st.columns([3, 2, 1])
            with left:
                st.markdown(f"**{job['name']}**")
                frequency_label = (
                    f"Daily at {job['daily_time']}"
                    if job["frequency"] == "daily"
                    else f"Every {job['interval_minutes']} minutes"
                )
                st.caption(f"{frequency_label} Â· Next: {job['next_run'][:16]}")
            with middle:
                st.write("Active" if job["enabled"] else "Paused")
                if st.button(
                    "Pause" if job["enabled"] else "Resume", key=f"toggle_{job['id']}"
                ):
                    set_enabled(job["id"], not bool(job["enabled"]))
                    st.rerun()
            with right:
                if st.button("Run now", key=f"run_{job['id']}"):
                    with st.spinner("Running ETL pipeline..."):
                        result = run_schedule(job["id"])
                    if result["status"] == "SUCCESS":
                        st.success("Completed successfully.")
                    else:
                        st.error("Execution failed.")
                    with st.expander("Execution details"):
                        st.code(result["details"])

    st.divider()
    st.markdown("**Recent automated runs**")
    if st.button("Refresh history", key="refresh_schedule_history"):
        st.rerun()
    runs = list_runs()
    if runs:
        view = pd.DataFrame(runs).rename(
            columns={
                "name": "Automation",
                "started_at": "Started",
                "finished_at": "Finished",
                "trigger": "Trigger",
                "status": "Status",
                "details": "Output",
            }
        )
        st.dataframe(view, hide_index=True, width="stretch")
    else:
        st.info("No automation runs recorded yet.")
