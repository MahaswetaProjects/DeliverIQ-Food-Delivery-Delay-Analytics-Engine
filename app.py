"""
app.py — Food Delivery Delay Decoder
Interactive Streamlit dashboard
Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
import io
from database import init_db, run_query, db_exists, QUERIES

st.set_page_config(page_title="Food Delivery Delay Decoder", page_icon="🍔", layout="wide")

st.markdown("""
<style>
    .kpi-card { background:var(--secondary-background-color); padding:16px 20px;
                border-radius:10px; border-left:4px solid #E24B4A; margin:4px 0; }
    .kpi-card.green { border-left-color:#639922; }
    .kpi-card.orange { border-left-color:#EF9F27; }
    .kpi-val { font-size:2rem; font-weight:700; color:var(--text-color); }
    .kpi-lbl { font-size:0.8rem; color:gray; text-transform:uppercase; letter-spacing:0.5px; }
</style>
""", unsafe_allow_html=True)

COLORS = {'red':'#E24B4A','orange':'#EF9F27','green':'#639922','blue':'#378ADD','gray':'#888780','teal':'#1D9E75'}

@st.cache_data
def load_data():
    try:
        df = pd.read_csv('food_delivery_orders.csv', parse_dates=['order_datetime'])
    except FileNotFoundError:
        st.error("Run `python generate_data.py` first to create the dataset.")
        st.stop()
    return df

df = load_data()

# ── MySQL connection check + DB init (once per session) ──────────────────────
from database import test_connection
ok, msg = test_connection()
if not ok:
    st.error(
        f"**MySQL connection failed:** {msg}\n\n"
        "Set these environment variables before running:\n"
        "```\nDB_HOST=localhost\nDB_USER=root\nDB_PASSWORD=your_password\nDB_NAME=deliveriq\n```"
    )
    st.stop()

if not db_exists():
    with st.spinner("Loading 5,000 orders into MySQL — this takes ~10 seconds…"):
        n = init_db()
        st.toast(f"MySQL ready — {n:,} rows loaded into deliveriq.orders.", icon="🗄️")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🍔 Delay Decoder")
    st.markdown("*Filter the dataset to explore delay patterns.*")
    st.markdown("---")

    zones     = st.multiselect("City Zone",     df['zone'].unique(),             default=list(df['zone'].unique()))
    weathers  = st.multiselect("Weather",       df['weather'].unique(),          default=list(df['weather'].unique()))
    rest_types= st.multiselect("Restaurant Type", df['restaurant_type'].unique(), default=list(df['restaurant_type'].unique()))
    platforms = st.multiselect("Platform",      df['platform'].unique(),         default=list(df['platform'].unique()))
    hour_range= st.slider("Hour of Day", 8, 23, (8, 23))

    st.markdown("---")
    st.markdown("**Dataset:** 5,000 synthetic food delivery orders")
    st.markdown("*By Mahasweta Talik*")

# ── Filter ────────────────────────────────────────────────────────────────────
fdf = df[
    df['zone'].isin(zones) &
    df['weather'].isin(weathers) &
    df['restaurant_type'].isin(rest_types) &
    df['platform'].isin(platforms) &
    df['hour_of_day'].between(*hour_range)
]

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🍔 Food Delivery Delay Decoder")
st.markdown("*Why does your order actually get late? — Data Analytics Dashboard*")
st.markdown("---")

# ── KPIs ──────────────────────────────────────────────────────────────────────
k1,k2,k3,k4,k5 = st.columns(5)

with k1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-lbl">Total Orders</div><div class="kpi-val">{len(fdf):,}</div></div>', unsafe_allow_html=True)
with k2:
    dr = fdf['is_delayed'].mean()*100
    color = "red" if dr > 60 else "orange" if dr > 40 else "green"
    st.markdown(f'<div class="kpi-card {color}"><div class="kpi-lbl">Delay Rate</div><div class="kpi-val">{dr:.1f}%</div></div>', unsafe_allow_html=True)
with k3:
    ad = fdf['delay_mins'].mean()
    st.markdown(f'<div class="kpi-card orange"><div class="kpi-lbl">Avg Delay</div><div class="kpi-val">{ad:.1f}m</div></div>', unsafe_allow_html=True)
with k4:
    ar = fdf['customer_rating'].mean()
    color = "green" if ar >= 4 else "orange" if ar >= 3 else "red"
    st.markdown(f'<div class="kpi-card {color}"><div class="kpi-lbl">Avg Rating</div><div class="kpi-val">{ar:.2f}★</div></div>', unsafe_allow_html=True)
with k5:
    wd = fdf[fdf['weather']=='Heavy Rain']['is_delayed'].mean()*100 if len(fdf[fdf['weather']=='Heavy Rain']) > 0 else 0
    st.markdown(f'<div class="kpi-card"><div class="kpi-lbl">Rain Delay Rate</div><div class="kpi-val">{wd:.0f}%</div></div>', unsafe_allow_html=True)

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
t1, t2, t3, t4, t5 = st.tabs(["⏰ Time Patterns", "🌧️ Weather & Traffic", "📍 Zone Analysis", "⭐ Rating Impact", "🗄️ SQL Lab"])

# ─── Tab 1: Time Patterns ─────────────────────────────────────────────────────
with t1:
    st.subheader("When Do Delays Happen?")
    col1, col2 = st.columns(2)

    with col1:
        hourly = fdf.groupby('hour_of_day')['is_delayed'].mean() * 100
        fig, ax = plt.subplots(figsize=(7, 4))
        bar_colors = [COLORS['red'] if v > 65 else COLORS['orange'] if v > 50 else COLORS['green'] for v in hourly.values]
        ax.bar(hourly.index, hourly.values, color=bar_colors, edgecolor='white')
        ax.axhline(hourly.mean(), color='black', linestyle='--', lw=1.5, label=f'Avg: {hourly.mean():.1f}%')
        ax.set_title('Delay Rate by Hour', fontweight='bold')
        ax.set_xlabel('Hour of Day')
        ax.set_ylabel('Delay Rate (%)')
        ax.legend()
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    with col2:
        day_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
        daily = fdf.groupby('day_of_week')['is_delayed'].mean().reindex(day_order) * 100
        fig, ax = plt.subplots(figsize=(7, 4))
        day_colors = [COLORS['red'] if d in ['Friday','Saturday','Sunday'] else COLORS['blue'] for d in daily.index]
        ax.bar(range(len(daily)), daily.values, color=day_colors, edgecolor='white')
        ax.set_xticks(range(len(daily)))
        ax.set_xticklabels(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])
        for i, v in enumerate(daily.values):
            if not np.isnan(v): ax.text(i, v+0.5, f'{v:.0f}%', ha='center', fontsize=8)
        ax.set_title('Delay Rate by Day of Week', fontweight='bold')
        ax.set_ylabel('Delay Rate (%)')
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    st.markdown("**Insight:** Friday–Sunday evenings (7–9 PM) are the most delay-prone slots — restaurants are overwhelmed and traffic peaks simultaneously.")

# ─── Tab 2: Weather & Traffic ─────────────────────────────────────────────────
with t2:
    st.subheader("Weather & Traffic Impact")
    col1, col2 = st.columns(2)

    with col1:
        weather_order = ['Clear','Light Rain','Foggy','Heavy Rain']
        w_rate = fdf.groupby('weather')['is_delayed'].mean().reindex(weather_order) * 100
        fig, ax = plt.subplots(figsize=(6, 4))
        w_colors = [COLORS['green'], COLORS['orange'], COLORS['orange'], COLORS['red']]
        bars = ax.bar(w_rate.index, w_rate.values, color=w_colors, edgecolor='white')
        for bar, v in zip(bars, w_rate.values):
            if not np.isnan(v): ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+1, f'{v:.0f}%', ha='center', fontweight='bold')
        ax.set_title('Delay Rate by Weather', fontweight='bold')
        ax.set_ylabel('Delay Rate (%)')
        ax.set_ylim(0, 115)
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    with col2:
        traffic_order = ['Low','Medium','High','Very High']
        t_delay = fdf.groupby('traffic_level')['delay_mins'].mean().reindex(traffic_order)
        fig, ax = plt.subplots(figsize=(6, 4))
        t_colors = [COLORS['green'], COLORS['orange'], COLORS['red'], COLORS['red']]
        bars = ax.bar(t_delay.index, t_delay.values, color=t_colors, edgecolor='white')
        for bar, v in zip(bars, t_delay.values):
            if not np.isnan(v): ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.2, f'{v:.1f}m', ha='center', fontweight='bold')
        ax.set_title('Avg Delay by Traffic Level', fontweight='bold')
        ax.set_ylabel('Avg Delay (mins)')
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    # Heatmap
    if len(fdf) > 10:
        pivot_wt = fdf.pivot_table(values='delay_mins', index='weather',
                                    columns='traffic_level', aggfunc='mean').reindex(
                                    index=weather_order, columns=traffic_order)
        fig, ax = plt.subplots(figsize=(8, 4))
        sns.heatmap(pivot_wt, ax=ax, cmap='YlOrRd', annot=True, fmt='.0f',
                    linewidths=0.5, cbar_kws={'label':'Avg Delay (mins)'})
        ax.set_title('Weather × Traffic Delay Heatmap (mins)', fontweight='bold')
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    st.markdown("**Insight:** Heavy Rain + Very High Traffic is the worst combination — avg delay >35 mins. Platforms should proactively notify customers in these conditions.")

# ─── Tab 3: Zone Analysis ─────────────────────────────────────────────────────
with t3:
    st.subheader("Which City Zones Suffer Most?")
    col1, col2 = st.columns(2)

    with col1:
        zone_stats = fdf.groupby('zone').agg(
            avg_delay=('delay_mins','mean'),
            delay_rate=('is_delayed','mean'),
            avg_distance=('distance_km','mean')
        ).sort_values('avg_delay', ascending=False).round(2)
        zone_stats['delay_rate'] = (zone_stats['delay_rate']*100).round(1)
        st.dataframe(zone_stats.rename(columns={
            'avg_delay':'Avg Delay (mins)','delay_rate':'Delay Rate (%)','avg_distance':'Avg Distance (km)'
        }), use_container_width=True)

    with col2:
        fdf['distance_bucket'] = pd.cut(fdf['distance_km'],
            bins=[0,3,6,9,15], labels=['<3km','3-6km','6-9km','>9km'])
        dist_delay = fdf.groupby('distance_bucket', observed=True)['is_delayed'].mean() * 100
        fig, ax = plt.subplots(figsize=(6, 4))
        dist_colors = [COLORS['green'], COLORS['orange'], COLORS['orange'], COLORS['red']]
        bars = ax.bar(dist_delay.index, dist_delay.values, color=dist_colors[:len(dist_delay)], edgecolor='white')
        for bar, v in zip(bars, dist_delay.values):
            if not np.isnan(v): ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.5, f'{v:.0f}%', ha='center', fontweight='bold')
        ax.set_title('Delay Rate by Distance', fontweight='bold')
        ax.set_ylabel('Delay Rate (%)')
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    st.markdown("**Insight:** East zone has 7x higher avg delay than Central — primarily driven by greater distance and fewer delivery partners per km².")

# ─── Tab 4: Rating Impact ─────────────────────────────────────────────────────
with t4:
    st.subheader("How Delay Destroys Customer Ratings")
    col1, col2 = st.columns(2)

    with col1:
        fdf['delay_bucket'] = pd.cut(fdf['delay_mins'],
            bins=[-999,0,5,15,25,999],
            labels=['Early','On Time','5-15 min late','15-25 min late','>25 min late'])
        bucket_rating = fdf.groupby('delay_bucket', observed=True)['customer_rating'].mean()
        fig, ax = plt.subplots(figsize=(6, 4))
        bucket_colors = [COLORS['green'],COLORS['teal'],COLORS['orange'],COLORS['red'],COLORS['red']]
        bars = ax.bar(range(len(bucket_rating)), bucket_rating.values,
                      color=bucket_colors[:len(bucket_rating)], edgecolor='white')
        for bar, v in zip(bars, bucket_rating.values):
            if not np.isnan(v): ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+0.02, f'{v:.2f}★', ha='center', fontweight='bold', fontsize=9)
        ax.set_xticks(range(len(bucket_rating)))
        ax.set_xticklabels(bucket_rating.index, rotation=15, ha='right', fontsize=9)
        ax.set_ylabel('Avg Rating (1-5)')
        ax.set_title('Customer Rating by Delay Band', fontweight='bold')
        ax.set_ylim(1, 5.5)
        plt.tight_layout()
        st.pyplot(fig); plt.close()

    with col2:
        corr = fdf['delay_mins'].corr(fdf['customer_rating'])
        on_avg = fdf[fdf['is_delayed']==0]['customer_rating'].mean()
        del_avg = fdf[fdf['is_delayed']==1]['customer_rating'].mean()

        st.metric("Correlation: Delay → Rating", f"{corr:.3f}", help="Negative = more delay = lower rating")
        st.metric("Avg Rating — On Time Orders", f"{on_avg:.2f} ★")
        st.metric("Avg Rating — Delayed Orders", f"{del_avg:.2f} ★", delta=f"{del_avg-on_avg:.2f}")
        st.metric("Rating Drop per 10-min Delay", f"~{abs(corr)*0.3:.2f} stars")

    st.markdown("**Insight:** A single delayed order loses ~0.8 stars on average. At scale, this compresses a platform's average rating below 4.0 — the psychological threshold for user trust.")

# ─── Tab 5: SQL Lab ───────────────────────────────────────────────────────────
with t5:
    st.subheader("🗄️ SQL Lab — Live Queries on SQLite")
    st.markdown(
        "This dataset lives in a **MySQL database** (`deliveriq.orders`). "
        "Every query below runs against real MySQL 8.0 — not Pandas. "
        "Select a pre-built query or write your own in the editor."
    )

    # ── Query selector ────────────────────────────────────────────────────────
    query_titles = [q["title"] for q in QUERIES] + ["✏️ Custom SQL"]
    selected_title = st.selectbox("Choose a query", query_titles)

    if selected_title == "✏️ Custom SQL":
        active_query = {
            "title": "Custom SQL",
            "description": "Write your own SQL against the `orders` table.",
            "sql": "SELECT zone, COUNT(*) AS total\nFROM orders\nGROUP BY zone\nORDER BY total DESC;",
        }
        custom_mode = True
    else:
        active_query = next(q for q in QUERIES if q["title"] == selected_title)
        custom_mode = False

    # ── Description ───────────────────────────────────────────────────────────
    st.info(f"**What this shows:** {active_query['description']}")

    # ── SQL editor ────────────────────────────────────────────────────────────
    col_sql, col_run = st.columns([5, 1])
    with col_sql:
        sql_input = st.text_area(
            "SQL",
            value=active_query["sql"],
            height=220,
            help="Edit and run any SELECT statement against the orders table.",
        )
    with col_run:
        st.markdown("<br><br><br>", unsafe_allow_html=True)
        run_btn = st.button("▶ Run", use_container_width=True, type="primary")

    # ── Execute and display ───────────────────────────────────────────────────
    if run_btn or not custom_mode:
        try:
            result_df = run_query(sql_input)
            st.success(f"Query returned **{len(result_df)} rows** × {len(result_df.columns)} columns")
            st.dataframe(result_df, use_container_width=True, height=300)

            # Quick chart if result has a numeric column and ≤20 rows
            num_cols = result_df.select_dtypes(include='number').columns.tolist()
            cat_cols = result_df.select_dtypes(include='object').columns.tolist()
            if len(result_df) <= 20 and num_cols and cat_cols:
                chart_col = st.selectbox("Quick chart — pick a metric", num_cols, key="chart_col")
                fig, ax = plt.subplots(figsize=(9, 3.5))
                x_labels = result_df[cat_cols[0]].astype(str)
                ax.bar(x_labels, result_df[chart_col], color=COLORS['blue'], edgecolor='white')
                ax.set_title(f"{chart_col} by {cat_cols[0]}", fontweight='bold')
                ax.set_ylabel(chart_col)
                plt.xticks(rotation=30, ha='right', fontsize=9)
                plt.tight_layout()
                st.pyplot(fig); plt.close()

            # Download result
            csv_out = io.StringIO()
            result_df.to_csv(csv_out, index=False)
            st.download_button(
                "⬇️ Download result as CSV",
                csv_out.getvalue(),
                f"query_result.csv",
                "text/csv",
            )
        except Exception as e:
            st.error(f"SQL error: {e}")

    # ── Schema reference ──────────────────────────────────────────────────────
    with st.expander("📋 Table schema — orders"):
        schema_info = {
            "Column": [
                "order_id","order_datetime","day_of_week","hour_of_day","is_weekend",
                "zone","restaurant_name","restaurant_type","platform","payment_method",
                "distance_km","weather","traffic_level","order_value_inr","order_size",
                "partner_rating","prep_time_mins","estimated_time_mins","actual_time_mins",
                "delay_mins","is_delayed","delay_reason","customer_rating",
            ],
            "Type": [
                "TEXT (PK)","TEXT","TEXT","INTEGER","INTEGER",
                "TEXT","TEXT","TEXT","TEXT","TEXT",
                "REAL","TEXT","TEXT","INTEGER","TEXT",
                "REAL","INTEGER","INTEGER","INTEGER",
                "REAL","INTEGER","TEXT","INTEGER",
            ],
            "Description": [
                "Unique order ID","Timestamp","Mon–Sun","8–23","0/1",
                "North/South/East/West/Central","Restaurant name","Cloud Kitchen/Fast Food/…",
                "Swiggy/Zomato/Direct App","UPI/Card/Cash/Wallet",
                "Delivery distance in km","Clear/Light Rain/Foggy/Heavy Rain",
                "Low/Medium/High/Very High","Order value in INR","Small/Medium/Large",
                "Delivery partner rating (3.0–5.0)","Actual prep time","ETA shown to customer",
                "Actual delivery time","Actual − Estimated (positive = late)",
                "1 if delay_mins > 5","Weather/Traffic/Restaurant/Partner",
                "Customer rating 1–5",
            ],
        }
        st.dataframe(pd.DataFrame(schema_info), use_container_width=True, hide_index=True)

    st.markdown(
        "**MySQL tip:** All indexes are on `zone`, `weather`, `is_delayed`, `hour_of_day`, "
        "`restaurant_type`, `traffic_level`, and `delay_reason` — queries on these "
        "columns use the index and avoid a full table scan (visible via `EXPLAIN`)."
    )


# ── Export ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("📤 Export Filtered Data")
csv_buf = io.StringIO()
fdf.to_csv(csv_buf, index=False)
st.download_button("⬇️ Download Filtered CSV", csv_buf.getvalue(),
                   "filtered_orders.csv", "text/csv")
