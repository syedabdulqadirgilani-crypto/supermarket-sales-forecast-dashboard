# =====================================================================
# SUPERMARKET SALES DASHBOARD  (Python + Streamlit + Prophet + Plotly)   -- STYLISH VERSION
#
# WHAT IT DOES (simple words):
#   1. Reads a file of supermarket sales.
#   2. Shows 4 big summary cards + 3 "smart insight" cards.
#   3. Learns from past sales and guesses FUTURE sales.
#   4. Shows 3 clean charts: yearly bars, a smooth forecast, a weekly pattern.
#
# WHY WE BUILD IT:
#   A shop owner sees on ONE page how the shop is doing and what may come next.
#
# HOW TO RUN:
#   Keep this file and "SuperMarket Analysis.csv" in one folder, then type:
#       streamlit run app.py
#
# COLOUR RULE (so the page is easy to read):
#   Indigo  = real / actual numbers      Amber/Orange = predicted / weaker things
#   Blue    = good (above normal)        (blue + orange stay clear even for colour-blind people)
# =====================================================================


# ---------- 1. BRING IN THE TOOLS ----------
import streamlit as st                                        # WHAT: turns Python into a web page. WHY: we want a dashboard in the browser
import pandas as pd                                           # WHAT: works with tables (rows/columns). WHY: sales data is a table
from prophet import Prophet                                   # WHAT: learns from the past and predicts the future. WHY: we need a forecast
import plotly.graph_objects as go                             # WHAT: draws charts you can hover on. WHY: pictures are easier than numbers

# ---------- 2. COLOURS IN ONE PLACE ----------
# WHY: if you want a different colour later, change it here only, and every chart updates.
INDIGO = "#4F46E5"                                            # WHAT: main colour for REAL data. WHY: strong, calm and easy to see
AMBER = "#D97706"                                             # WHAT: colour for PREDICTED data. WHY: clearly different from indigo
BLUE = "#2563EB"                                              # WHAT: colour for "above normal" days. WHY: blue feels positive
ORANGE = "#F97316"                                            # WHAT: colour for "below normal" days. WHY: warm colour = attention (and safe for red-green colour blindness)
GREY = "#94A3B8"                                              # WHAT: soft grey for background dots and guide lines. WHY: should not fight the main colours
INK = "#0F172A"                                               # WHAT: dark text colour. WHY: easy to read


# ---------- 3. SET UP THE PAGE ----------
st.set_page_config(page_title="Supermarket Sales Dashboard", page_icon="🛒", layout="wide")  # WHAT: tab name, tab icon, full width. WHY: must be the first Streamlit command

# WHAT: CSS = style rules for looks. WHY: makes the page modern. (Comments cannot go inside the block, so read here:)
#   .hero            -> the big gradient banner at the top (purple-blue, round corners, white text)
#   [data-testid="stMetric"]      -> every number card: white box, soft shadow, coloured left stripe
#   [data-testid="stMetricValue"] -> the big number inside a card: slightly smaller so long text fits
#   [data-testid="stMetricLabel"] -> the small title inside a card: grey and uppercase-looking
#   [data-testid="stVerticalBlockBorderWrapper"] -> the box around each chart: round corners
st.markdown(f"""
    <style>
    .hero {{ background: linear-gradient(135deg, {INDIGO} 0%, #7C3AED 100%); padding: 28px 34px; border-radius: 16px; color: white; margin-bottom: 18px; }}
    .hero h1 {{ color: white; margin: 0; font-size: 2.1rem; }}
    .hero p {{ color: #E0E7FF; margin: 6px 0 0 0; font-size: 1.02rem; }}
    [data-testid="stMetric"] {{ background: #ffffff; padding: 16px 18px; border-radius: 12px; border: 1px solid #E2E8F0; border-left: 6px solid {INDIGO}; box-shadow: 0 2px 8px rgba(15,23,42,0.06); }}
    [data-testid="stMetricValue"] {{ font-size: 1.5rem; color: {INK}; }}
    [data-testid="stMetricLabel"] {{ color: #64748B; }}
    [data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 14px; }}
    </style>
    """, unsafe_allow_html=True)                              # WHAT: lets Streamlit use our HTML/CSS. WHY: it blocks HTML by default for safety

st.markdown("""
    <div class="hero">
        <h1>🛒 Supermarket Sales Dashboard</h1>
        <p>See how the shop is doing today and what may come next, all on one page.</p>
    </div>
    """, unsafe_allow_html=True)                              # WHAT: shows the gradient banner. WHY: a strong first look; also tells the reader what the page is


# ---------- 4. LOAD THE DATA ----------
@st.cache_data                                                # WHAT: remembers the result. WHY: the file is read once, so the page stays fast
def load_data():                                              # WHAT: our loading function. WHY: keeps loading steps in one box
    file_path = 'SuperMarket Analysis.csv'                    # WHAT: name of the data file. WHY: Python must know which file to open
    try:                                                      # WHAT: "try" = attempt the next lines. WHY: if something fails we show a friendly message
        df = pd.read_csv(file_path, sep=None, engine='python')  # WHAT: reads the CSV into a table. WHY: sep=None lets pandas guess comma or semicolon
        df.columns = df.columns.str.strip().str.lower()       # WHAT: removes spaces and makes names small letters. WHY: "Date " and "date" would differ otherwise
        date_col = next((c for c in ['sale_date', 'date', 'transaction_date'] if c in df.columns), None)  # WHAT: finds the date column. WHY: files name it differently
        rev_col = next((c for c in ['revenue_usd', 'total', 'revenue', 'gross income'] if c in df.columns), None)  # WHAT: finds the money column. WHY: same reason
        cat_col = next((c for c in ['category', 'product line'] if c in df.columns), df.columns[-1])  # WHAT: finds the product group column (else the last column). WHY: needed for the filter
        df[date_col] = pd.to_datetime(df[date_col])           # WHAT: turns date text into real dates. WHY: only real dates can be sorted and grouped
        return df, date_col, rev_col, cat_col                 # WHAT: gives back the table + 3 column names. WHY: the rest of the code needs them
    except Exception as e:                                    # WHAT: runs only if an error happened. WHY: to catch it
        st.error(f"Error loading file: {e}")                  # WHAT: shows the error in red. WHY: user can see what to fix
        st.stop()                                             # WHAT: stops the program. WHY: nothing works without data


df, date_col, rev_col, cat_col = load_data()                  # WHAT: runs the function, keeps 4 results. WHY: now we can use the data below


# ---------- 5. SIDEBAR CONTROLS ----------
st.sidebar.header("⚙️ Dashboard Controls")                    # WHAT: heading in the left panel. WHY: groups the controls
categories = ["All Products"] + sorted(df[cat_col].unique().tolist())  # WHAT: list = "All Products" + every group A-Z. WHY: choices for the menu
selected_cat = st.sidebar.selectbox("Filter Category", categories)     # WHAT: drop-down menu. WHY: look at one product group at a time
st.sidebar.subheader("Forecast Length")                       # WHAT: small heading. WHY: explains the slider
period = st.sidebar.slider("Days to forecast:", 30, 3650, 365)  # WHAT: slider 30 to 3650 days, starts at 365. WHY: user chooses how far to look ahead
plot_df = df if selected_cat == "All Products" else df[df[cat_col] == selected_cat]  # WHAT: all rows, or only the chosen group. WHY: everything below uses this table


# ---------- 6. PREPARE DATA FOR PROPHET ----------
ts_data = plot_df.groupby(date_col)[rev_col].sum().reset_index()  # WHAT: adds up sales of each day. WHY: Prophet needs one number per day
ts_data.columns = ['ds', 'y']                                 # WHAT: renames columns to ds (date) and y (value). WHY: Prophet only understands these names
ts_data = ts_data.dropna()                                    # WHAT: removes rows with missing values. WHY: empty values can break the model

if len(ts_data) < 10:                                         # WHAT: checks for fewer than 10 days. WHY: too little data = untrustworthy forecast
    st.warning("Not enough data in this category to build a forecast. Please pick another category.")  # WHAT: yellow message. WHY: tells the user why nothing shows
    st.stop()                                                 # WHAT: stops here. WHY: no forecast is possible


# ---------- 7. BUILD AND RUN THE FORECAST ----------
model = Prophet(yearly_seasonality=False, weekly_seasonality=True)  # WHAT: creates the model; looks for a weekly pattern only. WHY: with few years of data a yearly pattern is not reliable
model.fit(ts_data)                                            # WHAT: the model learns from past sales. WHY: it must see the past first
future = model.make_future_dataframe(periods=period)          # WHAT: table of past dates + future days we chose. WHY: tells the model which dates to predict
forecast = model.predict(future)                              # WHAT: predicts every date (yhat = guess, yhat_lower/upper = possible range). WHY: this is our forecast

last_date = ts_data['ds'].max()                               # WHAT: the last day we have REAL data for. WHY: after this day everything is a prediction
future_part = forecast[forecast['ds'] > last_date]            # WHAT: only the rows after the real data. WHY: used for the "next days" total


# ---------- 8. WEEKLY PATTERN NUMBERS (used by cards AND chart 3) ----------
week_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']  # WHAT: days in the right order. WHY: otherwise Python sorts A-Z (Friday first)
weekly = forecast[['ds', 'weekly']].copy()                    # WHAT: date + weekly effect found by Prophet. WHY: shows how far a day is above/below normal
weekly['day'] = weekly['ds'].dt.day_name()                    # WHAT: adds the day name. WHY: we group by day name
weekly = weekly.groupby('day')['weekly'].mean().reindex(week_order)  # WHAT: average effect per day, in order. WHY: one value per day
best_day = weekly.idxmax()                                    # WHAT: name of the strongest day. WHY: for the insight card
worst_day = weekly.idxmin()                                   # WHAT: name of the weakest day. WHY: for the insight card


# ---------- 9. BIG NUMBER CARDS ----------
st.markdown("### 📌 Quick Summary")                           # WHAT: section title. WHY: tells the reader these are the key numbers
m1, m2, m3, m4 = st.columns(4)                                # WHAT: 4 boxes in a row. WHY: side by side looks tidy
m1.metric("💰 Total Revenue", f"${plot_df[rev_col].sum():,.0f}")  # WHAT: all money added, with commas. WHY: how much the shop earned
m2.metric("🧾 Average Sale", f"${plot_df[rev_col].mean():,.2f}")  # WHAT: average money per sale. WHY: shows a normal sale size
m3.metric("📅 Data Range", f"{plot_df[date_col].min():%b %Y} – {plot_df[date_col].max():%b %Y}")  # WHAT: first and last month. WHY: shows which period the numbers cover
m4.metric("🗂️ Total Records", f"{len(plot_df):,}")            # WHAT: number of rows. WHY: shows how much data we used

st.markdown("### 💡 Smart Insights")                          # WHAT: section title. WHY: these cards answer "so what?"
i1, i2, i3 = st.columns(3)                                    # WHAT: 3 boxes in a row. WHY: neat layout
i1.metric(f"🔮 Forecast: next {period} days", f"${future_part['yhat'].sum():,.0f}")  # WHAT: total predicted money after the real data ends. WHY: the single most useful future number
i2.metric("🏆 Strongest day of week", best_day)               # WHAT: the day that sells most above normal. WHY: helps plan staff and stock
i3.metric("🐢 Weakest day of week", worst_day)                # WHAT: the day that sells most below normal. WHY: good day for offers or restocking


# ---------- 10. CHART 1: ACTUAL VS PREDICTED BY YEAR ----------
hist_annual = ts_data.copy()                                  # WHAT: copy of past data. WHY: do not change the original
hist_annual['year'] = hist_annual['ds'].dt.year               # WHAT: adds a year column. WHY: we add up money per year
hist_annual = hist_annual.groupby('year')['y'].sum().reset_index()  # WHAT: REAL money per year. WHY: the "Actual" bars
fore_annual = forecast[['ds', 'yhat']].copy()                 # WHAT: date + predicted money. WHY: the two columns we need
fore_annual['year'] = fore_annual['ds'].dt.year               # WHAT: adds a year column. WHY: same reason
fore_annual = fore_annual.groupby('year')['yhat'].sum().reset_index()  # WHAT: PREDICTED money per year. WHY: the "Predicted" bars
comparison_df = pd.merge(fore_annual, hist_annual, on='year', how='left')  # WHAT: joins by year (left keeps future years). WHY: both numbers side by side
comparison_df.columns = ['Year', 'Predicted Revenue', 'Actual Revenue']    # WHAT: clear column names. WHY: the chart uses them

def money_label(v):                                           # WHAT: small helper that writes 5.9M or 850K. WHY: labels on bars must be short and readable
    return "" if pd.isna(v) else f"${v/1e6:.1f}M"             # WHAT: empty text if no value (future year has no actual), else dollars in millions. WHY: avoids "nan" labels

fig_bar = go.Figure()                                         # WHAT: empty chart. WHY: we add bars next
fig_bar.add_trace(go.Bar(x=comparison_df['Year'], y=comparison_df['Actual Revenue'],      # WHAT: bars of real money per year. WHY: what truly happened
                         name='Actual', marker_color=INDIGO, marker_cornerradius=6,       # WHAT: indigo colour + rounded bar tops. WHY: modern, friendly look
                         text=[money_label(v) for v in comparison_df['Actual Revenue']],  # WHAT: label text for each bar. WHY: reader sees the number without hovering
                         textposition='outside', cliponaxis=False))                       # WHAT: put the label above the bar and do not cut it. WHY: stays readable
fig_bar.add_trace(go.Bar(x=comparison_df['Year'], y=comparison_df['Predicted Revenue'],   # WHAT: bars of predicted money per year. WHY: what the model guessed
                         name='Predicted', marker_color=AMBER, marker_cornerradius=6,     # WHAT: amber colour + rounded tops. WHY: clearly different from Actual
                         text=[money_label(v) for v in comparison_df['Predicted Revenue']],  # WHAT: label text. WHY: same reason as above
                         textposition='outside', cliponaxis=False))                       # WHAT: label above the bar. WHY: stays readable
fig_bar.update_layout(barmode='group', bargap=0.25, bargroupgap=0.06,   # WHAT: bars side by side with small gaps. WHY: easy to compare
                      template='plotly_white', height=380,            # WHAT: clean white style, fixed height. WHY: neat and consistent
                      margin=dict(t=40, b=10, l=10, r=10),            # WHAT: small space around the chart. WHY: gives room for labels
                      xaxis=dict(title="", type='category'),          # WHAT: years as plain labels (no 2022.5). WHY: years are categories, not numbers
                      yaxis=dict(title="", tickprefix="$", tickformat="~s", gridcolor="#EEF2F7"),  # WHAT: $ prefix, short numbers (6M), soft grid. WHY: calm, readable axis
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))  # WHAT: legend in one row above the chart. WHY: saves space
with st.container(border=True):                               # WHAT: a rounded box around the chart. WHY: looks like a card
    st.markdown("#### 📊 Yearly Revenue: Real vs Predicted")  # WHAT: chart title. WHY: tells what the chart shows
    st.plotly_chart(fig_bar, width="stretch", config={"displayModeBar": False})  # WHAT: shows the chart, hides the toolbar. WHY: cleaner page
    st.caption("How to read: indigo = what really happened, amber = what the model guessed. A missing indigo bar means that year has not happened yet.")  # WHAT: one-line help. WHY: anyone can understand it


# ---------- 11. CHART 2: SMOOTH FORECAST ----------
# WHY SMOOTH: daily sales jump up and down a lot, which looks messy.
# So we show a 30-day average. The trend becomes easy to see. (Raw days stay as faint dots.)
# NOTE: we draw this chart ourselves because Prophet's own plot function crashes with new pandas.
smooth = forecast.set_index('ds')[['yhat', 'yhat_lower', 'yhat_upper']].rolling(30, min_periods=1).mean()  # WHAT: 30-day average of the forecast and its range. WHY: removes daily noise
actual_smooth = ts_data.set_index('ds')['y'].rolling(30, min_periods=1).mean()  # WHAT: 30-day average of REAL sales. WHY: same smoothing so both lines compare fairly

fig_line = go.Figure()                                        # WHAT: empty chart. WHY: we add layers one by one
fig_line.add_vrect(x0=last_date, x1=forecast['ds'].max(),     # WHAT: a shaded block from "today" to the end. WHY: shows clearly where the FUTURE begins
                   fillcolor="rgba(217,119,6,0.07)", line_width=0, layer="below")  # WHAT: very light amber, no border, behind the lines. WHY: a soft hint, not a distraction
fig_line.add_trace(go.Scatter(x=ts_data['ds'], y=ts_data['y'], mode='markers',      # WHAT: one dot for every real day. WHY: shows the raw truth behind the smooth line
                              marker=dict(color=GREY, size=4, opacity=0.35),        # WHAT: small, faint grey dots. WHY: visible but quiet
                              name='Daily sales', hovertemplate="$%{y:,.0f}"))      # WHAT: legend name + hover text. WHY: reader can still check a day
fig_line.add_trace(go.Scatter(x=smooth.index, y=smooth['yhat_upper'], mode='lines',   # WHAT: top edge of the possible range (smoothed). WHY: needed to paint the band
                              line=dict(width=0), showlegend=False, hoverinfo='skip'))  # WHAT: invisible line, no legend, no hover. WHY: it is only an edge
fig_line.add_trace(go.Scatter(x=smooth.index, y=smooth['yhat_lower'], mode='lines',   # WHAT: bottom edge of the possible range (smoothed). WHY: paints the band up to the previous line
                              line=dict(width=0), fill='tonexty',                     # WHAT: invisible line, colour the space to the line above. WHY: this creates the band
                              fillcolor='rgba(79,70,229,0.15)', name='Possible range',  # WHAT: light indigo + legend name. WHY: soft colour means "not sure"
                              hoverinfo='skip'))                                      # WHAT: no hover. WHY: keeps hover clean
fig_line.add_trace(go.Scatter(x=actual_smooth.index, y=actual_smooth.values, mode='lines',  # WHAT: smooth line of real sales. WHY: the trend of what happened
                              line=dict(color=INK, width=2), name='Actual (30-day avg)',    # WHAT: dark 2px line. WHY: strong but thin
                              hovertemplate="$%{y:,.0f}"))                                  # WHAT: hover shows dollars. WHY: easy to read
fig_line.add_trace(go.Scatter(x=smooth.index, y=smooth['yhat'], mode='lines',         # WHAT: smooth forecast line. WHY: the main guess
                              line=dict(color=INDIGO, width=3), name='Forecast (30-day avg)',  # WHAT: thick indigo line. WHY: the most important line
                              hovertemplate="$%{y:,.0f}"))                            # WHAT: hover shows dollars. WHY: easy to read
fig_line.add_annotation(x=last_date, y=1, yref="paper", text="Forecast starts ▶",     # WHAT: small text at the start of the future block. WHY: no guessing where the forecast begins
                        showarrow=False, xanchor="left", yanchor="top", font=dict(color=AMBER, size=12))  # WHAT: no arrow, amber text. WHY: matches the shaded block
fig_line.update_layout(template='plotly_white', height=430, hovermode="x unified",     # WHAT: clean style, height, one hover box per date. WHY: neat and easy to compare
                       margin=dict(t=30, b=10, l=10, r=10),                           # WHAT: small outer space. WHY: tidy
                       xaxis=dict(title="", gridcolor="#EEF2F7"),                     # WHAT: no title (dates explain themselves), soft grid. WHY: less clutter
                       yaxis=dict(title="Revenue per day", tickprefix="$", tickformat="~s", gridcolor="#EEF2F7"),  # WHAT: $ and short numbers. WHY: readable axis
                       legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))  # WHAT: legend row above. WHY: saves space
with st.container(border=True):                               # WHAT: rounded card box. WHY: same look as the other charts
    st.markdown("#### 📈 Revenue Forecast")                   # WHAT: chart title. WHY: tells what it shows
    st.plotly_chart(fig_line, width="stretch", config={"displayModeBar": False})  # WHAT: shows the chart. WHY: nothing appears until we do this
    st.caption("How to read: the indigo line is the forecast, the light band is the range where sales may land, and the shaded area on the right is the future.")  # WHAT: one-line help. WHY: anyone can understand it


# ---------- 12. CHART 3: WEEKLY PATTERN ----------
# HOW TO READ: the 0 line = a normal day. Blue bar going UP = better than normal. Orange bar going DOWN = weaker.
bar_colors = [BLUE if v >= 0 else ORANGE for v in weekly.values]  # WHAT: blue for positive days, orange for negative days. WHY: you see good/weak days instantly
fig_week = go.Figure()                                        # WHAT: empty chart. WHY: we add bars next
fig_week.add_trace(go.Bar(x=weekly.index, y=weekly.values,    # WHAT: one bar per day. WHY: shows each day's effect
                          marker_color=bar_colors, marker_cornerradius=6,   # WHAT: our colours + rounded ends. WHY: friendly look
                          text=[f"{v:+,.0f}" for v in weekly.values],       # WHAT: label like +900 or -500. WHY: reader sees the exact number
                          textposition='outside', cliponaxis=False,         # WHAT: label outside the bar, not cut. WHY: readable
                          hovertemplate="%{x}: %{y:+,.0f} USD vs a normal day<extra></extra>"))  # WHAT: hover sentence. WHY: explains the number in plain words
fig_week.add_hline(y=0, line_color=GREY, line_width=1)        # WHAT: a thin line at zero. WHY: marks the "normal day" level
fig_week.update_layout(template='plotly_white', height=360, showlegend=False,    # WHAT: clean style, no legend. WHY: colours are explained in the caption
                       margin=dict(t=30, b=10, l=10, r=10),                      # WHAT: small outer space. WHY: tidy
                       xaxis=dict(title=""),                                     # WHAT: no title (day names explain themselves). WHY: less clutter
                       yaxis=dict(title="Vs a normal day", tickprefix="$", gridcolor="#EEF2F7"))  # WHAT: short axis label + $ sign. WHY: fits on the screen
with st.container(border=True):                               # WHAT: rounded card box. WHY: same look as other charts
    st.markdown("#### 🗓️ Which days sell more?")             # WHAT: chart title. WHY: a question the shop owner really asks
    st.plotly_chart(fig_week, width="stretch", config={"displayModeBar": False})  # WHAT: shows the chart. WHY: nothing appears until we do this
    st.caption(f"How to read: blue bars are stronger than a normal day, orange bars are weaker. Best: {best_day}. Weakest: {worst_day}.")  # WHAT: help + the answer in words. WHY: the reader gets the point at once


# ---------- 13. NOTES AT THE BOTTOM ----------
st.warning("Note: the forecast is based on a short sales history, so treat it as a rough trend, not an exact prediction.")  # WHAT: yellow box. WHY: honest message, a forecast is a guess
st.caption("Built by Syed | Python, Streamlit, Prophet, Plotly")  # WHAT: small grey credit line. WHY: shows who made it
