import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from scripts.db_connection import get_connection


st.set_page_config(page_title="NYC 311 Analysis", page_icon="🏙️", layout="wide")

PURPLE = "#a78bfa"
BLUE = "#38bdf8"
PALETTE = [BLUE, PURPLE, "#34d399", "#fbbf24", "#fb7185", "#818cf8"]

st.markdown(
    """
    <style>
    .stApp { background: radial-gradient(ellipse at 78% -12%, #24214a 0, #0b1020 44%); color: #eef2ff; }
    [data-testid="stSidebar"] { background: #0a0f1c; border-right: 1px solid #253047; }
    .block-container { max-width: 1480px; padding-top: 2rem; padding-bottom: 3rem; }
    .eyebrow { color: #a78bfa; text-transform: uppercase; letter-spacing: .12em; font-size: .72rem; font-weight: 650; }
    .hero-title { font-size: clamp(2rem, 4vw, 3rem); line-height: 1.08; font-weight: 700; margin: .3rem 0 .5rem; color: #f8fafc; }
    .hero-copy, .muted { color: #a8b3c7; }
    .kpi { background: #141c2d; border: 1px solid #29354c; border-radius: 10px; padding: 17px 19px; min-height: 110px; }
    .kpi-label { color: #a8b3c7; font-size: .82rem; }
    .kpi-value { color: #f8fafc; font-size: 1.8rem; font-weight: 700; margin-top: 7px; }
    .kpi-note { color: #8c9ab2; font-size: .75rem; margin-top: 3px; }
    div[data-testid="stMetric"] { background: #141c2d; border: 1px solid #29354c; border-radius: 10px; padding: 15px 18px; }
    div[data-testid="stMetricLabel"] { color: #a8b3c7; }
    h2, h3 { color: #f1f5f9 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=600, show_spinner=False)
def load_data(query, params=None):
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            columns = [column[0] for column in cursor.description]
        return pd.DataFrame(rows, columns=columns)
    finally:
        connection.close()


def chart_layout(fig, height=380):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#cbd5e1", family="Inter, Segoe UI, sans-serif"),
        margin=dict(l=8, r=12, t=36, b=8),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#182238", bordercolor="#384763", font_color="#f8fafc"),
    )
    fig.update_xaxes(gridcolor="#263148", zerolinecolor="#263148", linecolor="#263148")
    fig.update_yaxes(gridcolor="#263148", zerolinecolor="#263148", linecolor="#263148")
    return fig


def show_chart(fig, key):
    st.plotly_chart(chart_layout(fig), width="stretch", config={"displaylogo": False}, key=key)


with st.sidebar:
    st.markdown("### NYC 311")
    st.caption("Service request analysis · 2025")
    page = st.radio(
        "Page",
        ["Overview", "Geographic Analysis", "Agency Performance", "Resolution Intelligence"],
        label_visibility="collapsed",
    )
    st.divider()
    borough = st.selectbox(
        "Borough",
        ["All boroughs", "BRONX", "BROOKLYN", "MANHATTAN", "QUEENS", "STATEN ISLAND"],
    )
    st.caption("The borough selection filters all sections.")


st.markdown('<div class="eyebrow">2025 DATASET</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-title">NYC 311 Service Requests</div>', unsafe_allow_html=True)
st.write("")

where = " WHERE 1=1" if borough == "All boroughs" else " WHERE borough = %s"
params = () if borough == "All boroughs" else (borough,)

try:
    if page == "Overview":
        overview = load_data(
            f"""SELECT COUNT(*) AS total_requests,
                       COUNT(*) FILTER (WHERE status = 'Closed') AS closed_requests,
                       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'Closed') / NULLIF(COUNT(*), 0), 2) AS closure_rate,
                       COUNT(DISTINCT agency) FILTER (WHERE agency IS NOT NULL) AS agencies
                FROM service_requests{where}""",
            params or None,
        ).iloc[0]
        kpis = st.columns(4)
        cards = [
            ("Requests received", f"{int(overview.total_requests):,}", "Records in the selected scope"),
            ("Marked closed", f"{int(overview.closed_requests):,}", "Status recorded as Closed"),
            ("Closure rate", f"{overview.closure_rate or 0:.2f}%", "Closed status ÷ all requests"),
            ("Agencies involved", f"{int(overview.agencies):,}", "Distinct agency codes"),
        ]
        for col, (label, value, note) in zip(kpis, cards):
            with col:
                st.markdown(
                    f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>',
                    unsafe_allow_html=True,
                )

        monthly = load_data(
            f"""SELECT DATE_TRUNC('month', created_date)::date AS month,
                       COUNT(*) AS total_requests
                FROM service_requests{where}
                GROUP BY DATE_TRUNC('month', created_date)
                ORDER BY DATE_TRUNC('month', created_date)""",
            params or None,
        )
        top_types = load_data(
            f"""SELECT complaint_type, COUNT(*) AS total_requests
                FROM service_requests{where}{' AND' if where else ' WHERE'} complaint_type IS NOT NULL
                GROUP BY complaint_type ORDER BY total_requests DESC LIMIT 10""",
            params or None,
        )
        st.write("")
        left, right = st.columns([1.55, 1])
        with left:
            st.subheader("Request volume through the year")
            st.caption("Monthly intake, ordered chronologically")
            fig = px.line(monthly, x="month", y="total_requests", markers=True)
            fig.update_traces(line_color=BLUE, line_width=3, marker=dict(size=7, color=PURPLE))
            fig.update_xaxes(type="date", dtick="M1", tickformat="%b", title=None)
            fig.update_yaxes(title="Requests", rangemode="tozero")
            show_chart(fig, "overview_monthly")
        with right:
            st.subheader("Most reported issues")
            st.caption("Top complaint types by request count")
            fig = px.bar(top_types.sort_values("total_requests"), x="total_requests", y="complaint_type", orientation="h")
            fig.update_traces(marker_color=PURPLE, marker_line_width=0)
            fig.update_xaxes(title="Requests")
            fig.update_yaxes(title=None)
            show_chart(fig, "overview_types")
        st.caption("Closure rate is based on recorded status and is not adjusted for case mix or service quality.")

    elif page == "Geographic Analysis":
        st.subheader("Requests by location")
        st.caption("Counts use the borough and coordinate fields in the dataset.")
        map_scope = st.selectbox(
            "Map requests",
            ["Closed near 60 days", "All requests"],
            help="The 60-day view uses the exploratory SQL definition: closed within one hour of 1,440 elapsed hours.",
        )
        map_predicate = "latitude BETWEEN 40.49 AND 40.92 AND longitude BETWEEN -74.27 AND -73.68"
        map_params = ()
        if map_scope == "Closed near 60 days":
            map_predicate += (
                " AND status = 'Closed' AND created_date IS NOT NULL"
                " AND closed_date IS NOT NULL AND closed_date >= created_date"
                " AND ABS(EXTRACT(EPOCH FROM (closed_date-created_date))/3600 - 1440) <= 1"
            )
        if borough != "All boroughs":
            map_predicate += " AND borough = %s"
            map_params = (borough,)
        map_precision = 2 if map_scope == "All requests" else 3
        map_limit = "" if map_scope == "All requests" else "LIMIT 3000"
        map_points = load_data(
            f"""SELECT ROUND(latitude::numeric, {map_precision})::double precision AS latitude,
                       ROUND(longitude::numeric, {map_precision})::double precision AS longitude,
                       COALESCE(borough, 'Unspecified') AS borough,
                       COUNT(*) AS requests
                FROM service_requests
                WHERE {map_predicate}
                GROUP BY ROUND(latitude::numeric, {map_precision}), ROUND(longitude::numeric, {map_precision}), COALESCE(borough, 'Unspecified')
                ORDER BY requests DESC
                {map_limit}""",
            map_params or None,
        )
        st.markdown(
            f"**{'Near-60-day closure' if map_scope == 'Closed near 60 days' else 'All request'} hotspots**"
        )
        if map_scope == "All requests":
            st.caption(
                "Markers aggregate requests into roughly 1 km cells so the citywide footprint stays visible. "
                "All 3.6 million geocoded requests in the NYC map extent are represented."
            )
        else:
            st.caption(
                "Markers aggregate requests into roughly 100 m cells. "
                "Only coordinates within the NYC map extent are included; the busiest 3,000 cells are shown."
            )
        if map_points.empty:
            st.info("No geocoded requests matched this selection.")
        else:
            map_fig = px.scatter_map(
                map_points,
                lat="latitude",
                lon="longitude",
                size="requests",
                color="requests",
                hover_name="borough",
                hover_data={"latitude": ":.4f", "longitude": ":.4f", "requests": ":,", "borough": False},
                size_max=15 if map_scope == "All requests" else 22,
                opacity=0.78,
                zoom=9,
                center={"lat": 40.7128, "lon": -73.95},
                color_continuous_scale=["#4338ca", "#6554c0", "#3b82f6", "#67e8f9"],
                map_style="carto-darkmatter",
            )
            map_fig.update_layout(
                height=560,
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#cbd5e1"),
                margin=dict(l=0, r=0, t=8, b=0),
                coloraxis_colorbar=dict(title="Requests"),
            )
            st.plotly_chart(map_fig, width="stretch", config={"displaylogo": False}, key="geo_hotspots")
        if map_scope == "Closed near 60 days":
            st.caption("This shows where near-60-day records are located; it does not establish why they closed around that time.")
        geographic = load_data(
            """SELECT COALESCE(borough, 'Unspecified') AS borough,
                      COUNT(*) AS total_requests,
                      COUNT(DISTINCT complaint_type) AS complaint_types
               FROM service_requests
               GROUP BY COALESCE(borough, 'Unspecified')
               ORDER BY total_requests DESC"""
        )
        if borough != "All boroughs":
            geographic = geographic[geographic.borough == borough]
        left, right = st.columns([1.25, 1])
        with left:
            fig = px.bar(geographic.sort_values("total_requests"), x="total_requests", y="borough", orientation="h", color="total_requests", color_continuous_scale=["#4338ca", BLUE])
            fig.update_layout(coloraxis_showscale=False)
            fig.update_xaxes(title="Requests")
            fig.update_yaxes(title=None)
            show_chart(fig, "geo_borough")
        with right:
            st.caption("Counts are not population-adjusted and should not be read as a direct measure of neighborhood need.")
            st.dataframe(geographic.rename(columns={"borough": "Borough", "total_requests": "Requests", "complaint_types": "Complaint types"}), hide_index=True, width="stretch")
        types_by_borough = load_data(
            """SELECT borough, complaint_type, COUNT(*) AS total_requests
               FROM service_requests
               WHERE borough IS NOT NULL AND complaint_type IS NOT NULL
               GROUP BY borough, complaint_type"""
        )
        if borough != "All boroughs":
            types_by_borough = types_by_borough[types_by_borough.borough == borough]
        types_by_borough = types_by_borough.sort_values("total_requests", ascending=False).groupby("borough", as_index=False).head(5)
        st.subheader("Leading complaint types by borough")
        fig = px.bar(types_by_borough, x="borough", y="total_requests", color="complaint_type", barmode="group", color_discrete_sequence=PALETTE)
        fig.update_xaxes(title=None)
        fig.update_yaxes(title="Requests")
        show_chart(fig, "geo_complaints")

    elif page == "Agency Performance":
        st.subheader("Agency workload and recorded closures")
        st.caption("Top 15 agencies by volume; closure percentage is descriptive and is not adjusted for case mix.")
        agencies = load_data(
            f"""SELECT agency,
                       COUNT(*) AS total_requests,
                       COUNT(*) FILTER (WHERE status = 'Closed') AS closed_requests,
                       ROUND(100.0 * COUNT(*) FILTER (WHERE status = 'Closed') / NULLIF(COUNT(*), 0), 2) AS closure_rate
                FROM service_requests{where}
                GROUP BY agency ORDER BY total_requests DESC LIMIT 15""",
            params or None,
        )
        left, right = st.columns([1.3, 1])
        with left:
            fig = go.Figure()
            fig.add_bar(name="Closed", x=agencies.agency, y=agencies.closed_requests, marker_color=BLUE)
            fig.add_bar(name="Not marked closed", x=agencies.agency, y=agencies.total_requests - agencies.closed_requests, marker_color="#39445d")
            fig.update_layout(barmode="stack", yaxis_title="Requests", xaxis_title=None)
            show_chart(fig, "agency_volume")
        with right:
            fig = px.bar(agencies.sort_values("closure_rate"), x="closure_rate", y="agency", orientation="h", color="closure_rate", color_continuous_scale=[PURPLE, BLUE], range_color=[0, 100])
            fig.update_layout(coloraxis_showscale=False)
            fig.update_xaxes(title="Closed status (%)", range=[0, 100])
            fig.update_yaxes(title=None)
            show_chart(fig, "agency_rate")
        st.dataframe(agencies.rename(columns={"agency": "Agency", "total_requests": "Requests", "closed_requests": "Closed", "closure_rate": "Closure rate (%)"}), hide_index=True, width="stretch")

    else:
        st.subheader("How long do closed requests take?")
        st.caption("Elapsed time uses created_date to closed_date and excludes missing, negative, or non-closed records.")
        resolution_filter = "WHERE status = 'Closed' AND created_date IS NOT NULL AND closed_date IS NOT NULL AND closed_date >= created_date"
        resolution_params = ()
        if borough != "All boroughs":
            resolution_filter += " AND borough = %s"
            resolution_params = (borough,)
        summary = load_data(
            f"""SELECT COUNT(*) AS eligible,
                       ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM (closed_date-created_date))/3600))::numeric, 1) AS median_hours,
                       ROUND((PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM (closed_date-created_date))/3600))::numeric, 1) AS p90_hours,
                       COUNT(*) FILTER (WHERE ABS(EXTRACT(EPOCH FROM (closed_date-created_date))/3600 - 1440) <= 1) AS near_60_days
                FROM service_requests {resolution_filter}""",
            resolution_params or None,
        ).iloc[0]
        k1, k2, k3 = st.columns(3)
        k1.metric("Eligible closed requests", f"{int(summary.eligible):,}")
        k2.metric("Median resolution", f"{summary.median_hours:,.1f} hrs" if pd.notna(summary.median_hours) else "—")
        k3.metric("Closed near 60 days", f"{int(summary.near_60_days):,}", help="Within one hour of exactly 60 days, matching the exploratory SQL definition.")
        bins = load_data(
            f"""WITH elapsed AS (
                     SELECT EXTRACT(EPOCH FROM (closed_date-created_date))/3600 AS hours
                     FROM service_requests {resolution_filter}
                 )
                 SELECT CASE WHEN hours <= 24 THEN 'Under 1 day'
                             WHEN hours <= 72 THEN '1–3 days'
                             WHEN hours <= 168 THEN '3–7 days'
                             WHEN hours <= 720 THEN '7–30 days'
                             WHEN hours <= 1440 THEN '30–60 days'
                             ELSE 'Over 60 days' END AS resolution_band,
                        COUNT(*) AS requests
                 FROM elapsed GROUP BY resolution_band""",
            resolution_params or None,
        )
        band_order = ["Under 1 day", "1–3 days", "3–7 days", "7–30 days", "30–60 days", "Over 60 days"]
        bins["resolution_band"] = pd.Categorical(bins.resolution_band, categories=band_order, ordered=True)
        bins = bins.sort_values("resolution_band")
        fig = px.bar(bins, x="resolution_band", y="requests", color="requests", color_continuous_scale=["#4338ca", BLUE])
        fig.update_layout(coloraxis_showscale=False)
        fig.update_xaxes(title="Elapsed time to recorded closure")
        fig.update_yaxes(title="Requests")
        show_chart(fig, "resolution_bands")
        near = load_data(
            f"""SELECT complaint_type, COUNT(*) AS requests
                FROM service_requests {resolution_filter}
                  AND ABS(EXTRACT(EPOCH FROM (closed_date-created_date))/3600 - 1440) <= 1
                  AND complaint_type IS NOT NULL
                GROUP BY complaint_type HAVING COUNT(*) >= 10
                ORDER BY requests DESC LIMIT 10""",
            resolution_params or None,
        )
        if not near.empty:
            st.subheader("Requests closed near the 60-day mark")
            st.caption("“Near 60 days” means within one hour of 1,440 elapsed hours. The timestamp pattern alone does not establish a cause.")
            fig = px.bar(near.sort_values("requests"), x="requests", y="complaint_type", orientation="h", color_discrete_sequence=[PURPLE])
            fig.update_xaxes(title="Requests")
            fig.update_yaxes(title=None)
            show_chart(fig, "resolution_60day")

except RuntimeError as error:
    st.error(str(error))
except Exception as error:
    st.error("The dashboard could not load data. Check that PostgreSQL is running and the project connection settings are available.")
    st.caption(f"Details: {type(error).__name__}")
