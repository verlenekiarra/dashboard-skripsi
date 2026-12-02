from __future__ import annotations

import pandas as pd
import streamlit as st


ALERT_PRIORITIES = {
    "Priority screening": "Both Beneish and Isolation Forest flagged this observation.",
    "Beneish flag": "Beneish M-Score crossed the screening threshold.",
    "Anomaly flag": "Isolation Forest identified an unusual observation.",
}


def _alert_rows(data: pd.DataFrame) -> pd.DataFrame:
    if "ScreeningPriority" not in data.columns:
        return pd.DataFrame()
    alerts = data[data["ScreeningPriority"].isin(ALERT_PRIORITIES)].copy()
    if alerts.empty:
        return alerts
    alerts["Alert reason"] = alerts["ScreeningPriority"].map(ALERT_PRIORITIES)
    alerts["Review level"] = alerts["ScreeningPriority"].map(
        {
            "Priority screening": "Highest review priority",
            "Beneish flag": "Beneish review",
            "Anomaly flag": "Anomaly review",
        }
    )
    return alerts.sort_values(
        ["ScreeningTier", "MScore", "AnomalyScore"],
        ascending=[True, False, False],
        na_position="last",
    )


@st.dialog("Screening alert")
def _show_alert_dialog(alerts: pd.DataFrame) -> None:
    priority_count = int(alerts["ScreeningPriority"].eq("Priority screening").sum())
    st.error(
        f"{len(alerts):,} observation(s) need review. "
        f"{priority_count:,} triggered both independent screening methods."
    )
    st.write("Review flagged observations in Risk Assessment or Company Analysis.")
    st.caption("This alert is an early screening signal, not proof of fraud or financial statement manipulation.")


def render_screening_alerts(data: pd.DataFrame, limit: int = 5) -> None:
    alerts = _alert_rows(data)
    if alerts.empty:
        st.success("No screening alerts in the current filter selection.")
        st.caption("This means no observation crossed the configured screening rules in the selected data.")
        return

    priority_count = int(alerts["ScreeningPriority"].eq("Priority screening").sum())
    alert_signature = tuple(
        alerts[["Ticker", "FiscalYear", "ScreeningPriority"]]
        .astype(str)
        .itertuples(index=False, name=None)
    )
    if st.session_state.get("screening_alert_signature") != alert_signature:
        st.session_state["screening_alert_signature"] = alert_signature
        _show_alert_dialog(alerts)
    st.warning(
        f"{len(alerts):,} observation(s) need review. "
        f"{priority_count:,} triggered both independent screening methods."
    )
    st.caption("An alert is an early screening signal, not proof of fraud or financial statement manipulation.")

    columns = [
        "Ticker", "CompanyName", "FiscalYear", "Review level", "Alert reason",
        "MScore", "AnomalyScore",
    ]
    available = [column for column in columns if column in alerts.columns]
    view = alerts[available].head(limit).rename(
        columns={
            "Ticker": "Ticker",
            "CompanyName": "Company",
            "FiscalYear": "Year",
            "MScore": "M-Score",
            "AnomalyScore": "Anomaly score",
        }
    )
    st.dataframe(
        view,
        width="stretch",
        hide_index=True,
        column_config={
            "M-Score": st.column_config.NumberColumn("M-Score", format="%.4f"),
            "Anomaly score": st.column_config.NumberColumn("Anomaly score", format="%.4f"),
        },
    )
    if len(alerts) > limit:
        st.caption(f"Showing {limit:,} highest-priority alerts. Use filters or Risk Assessment for the full view.")
