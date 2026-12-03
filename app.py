# =====================================================================
# SUPERMARKET SALES DASHBOARD  (Python + Streamlit + Prophet)
#
# WHAT THIS PROGRAM DOES (in simple words):
#   1. It reads a file of supermarket sales.
#   2. It shows 4 summary numbers (total money, average sale, dates, rows).
#   3. It learns from the past sales and guesses the FUTURE sales.
#   4. It shows 3 charts: yearly bars, a forecast line, and a weekly pattern.
#
# WHY WE BUILD IT:
#   A shop owner can look at one page and quickly see how the shop is doing
#   and what may come next, without opening Excel.
#
# HOW TO RUN IT:
#   Put this file and "SuperMarket Analysis.csv" in the same folder.
#   Then type in the terminal:  streamlit run app.py
# =====================================================================


# ---------- 1. BRING IN THE TOOLS WE NEED ----------
# WHY: Python does not know everything by itself. We borrow ready-made tools
# (called libraries) so we do not have to write everything from zero.
import streamlit as st                                        # WHAT: streamlit turns Python code into a web page. WHY: we want a dashboard in the browser
import pandas as pd                                           # WHAT: pandas works with tables (rows and columns). WHY: our sales file is a table
from prophet import Prophet                                   # WHAT: Prophet learns from past data and predicts the future. WHY: we need a sales forecast
import plotly.graph_objects as go                             # WHAT: plotly draws charts you can hover on. WHY: charts are easier to read than numbers


# ---------- 2. SET UP THE WEB PAGE ----------
# WHY: This is the first thing Streamlit must know, before anything is shown.
st.set_page_config(page_title="Supermarket Sales Dashboard", layout="wide")  # WHAT: sets the browser tab name and uses the full screen width. WHY: wide charts look better

# WHAT: the next block is CSS (style rules). WHY: it makes the page look clean.
#   .main        -> the page background becomes light grey
#   .stMetric    -> the 4 number boxes get a white background, space inside, round corners and a thin border
#   h1, h2, h3   -> all headings become dark and use a clean font
# NOTE: we cannot put comments inside the text block, so we explain it here.
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stMetric { background-color: #ffffff; padding: 20px; border-radius: 8px; border: 1px solid #e1e4e8; }
    h1, h2, h3 { color: #1a1a1a; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    </style>
    """, unsafe_allow_html=True)                              # WHAT: unsafe_allow_html=True lets Streamlit use our style rules. WHY: by default it blocks HTML for safety

st.title("Sales Dashboard: Revenue Forecasting")              # WHAT: shows the big title. WHY: tells the visitor what this page is about
st.markdown("Sales summary and a simple revenue forecast based on past trends.")  # WHAT: shows one line under the title. WHY: a short, simple explanation for the reader


# ---------- 3. LOAD THE DATA ----------
# WHY a function: we put the loading steps in one box (a function) so we can
# call it by name and reuse it.
@st.cache_data                                                # WHAT: remembers the result of the function. WHY: the file is read only once, so the page stays fast
def load_data():                                              # WHAT: starts our function called load_data. WHY: keeps the loading steps together
    file_path = 'SuperMarket Analysis.csv'                    # WHAT: the name of our data file. WHY: we need to tell Python which file to open
    try:                                                      # WHAT: "try" means: attempt the next lines. WHY: if the file is missing, we can show a friendly message instead of crashing
        df = pd.read_csv(file_path, sep=None, engine='python')  # WHAT: reads the CSV file into a table called df. WHY: sep=None lets pandas guess if columns are split by comma or semicolon
        df.columns = df.columns.str.strip().str.lower()       # WHAT: removes extra spaces and makes column names small letters. WHY: "Date " and "date" would be different names otherwise

        date_col = next((c for c in ['sale_date', 'date', 'transaction_date'] if c in df.columns), None)  # WHAT: looks for the date column using 3 possible names. WHY: different files name it differently, so one program works for many files
        rev_col = next((c for c in ['revenue_usd', 'total', 'revenue', 'gross income'] if c in df.columns), None)  # WHAT: looks for the money column. WHY: same reason, different names in different files
        cat_col = next((c for c in ['category', 'product line'] if c in df.columns), df.columns[-1])  # WHAT: looks for the product group column; if not found, uses the last column. WHY: we need it for the filter menu

        df[date_col] = pd.to_datetime(df[date_col])           # WHAT: changes date text (like "1/5/2022") into real dates. WHY: Python can sort and group real dates, not plain text
        return df, date_col, rev_col, cat_col                 # WHAT: gives back the table and the 3 column names. WHY: the rest of the program needs them
    except Exception as e:                                    # WHAT: runs only if something went wrong above. WHY: to catch the problem
        st.error(f"Error loading file: {e}")                  # WHAT: shows the problem in red on the page. WHY: the user can see what to fix
        st.stop()                                             # WHAT: stops the program here. WHY: nothing else can work without data


df, date_col, rev_col, cat_col = load_data()                  # WHAT: runs the function and keeps 4 results. WHY: now we have the table and the column names to use below


# ---------- 4. SIDE BAR CONTROLS ----------
# WHY: the user can change settings and the whole page updates by itself.
st.sidebar.header("Dashboard Controls")                       # WHAT: heading in the left panel. WHY: groups the controls under a clear name
categories = ["All Products"] + sorted(df[cat_col].unique().tolist())  # WHAT: makes a list: "All Products" first, then every product group in A-Z order. WHY: these are the choices for the menu
selected_cat = st.sidebar.selectbox("Filter Category", categories)     # WHAT: shows a drop-down menu and saves the choice. WHY: the user can look at one product group at a time

st.sidebar.subheader("Forecast Length")                       # WHAT: small heading in the left panel. WHY: explains the slider below it
period = st.sidebar.slider("Days to forecast:", 30, 3650, 365)  # WHAT: a slider from 30 to 3650 days, starting at 365. WHY: the user decides how far into the future to look

plot_df = df if selected_cat == "All Products" else df[df[cat_col] == selected_cat]  # WHAT: keeps all rows, or only rows of the chosen group. WHY: every number and chart below uses this filtered table


# ---------- 5. FOUR NUMBER BOXES AT THE TOP ----------
# WHY: a quick summary. People read numbers first, charts second.
m1, m2, m3, m4 = st.columns(4)                                # WHAT: makes 4 boxes in one row. WHY: so the numbers sit side by side
m1.metric("Total Revenue", f"${plot_df[rev_col].sum():,.0f}") # WHAT: adds all the money and shows it with commas, no decimals. WHY: shows how much the shop earned
m2.metric("Average Sale", f"${plot_df[rev_col].mean():,.2f}") # WHAT: the average money per sale, with 2 decimals. WHY: shows what a normal sale looks like
m3.metric("Data Range", f"{plot_df[date_col].min():%b %Y} to {plot_df[date_col].max():%b %Y}")  # WHAT: shows the first and last month of the data. WHY: the reader knows which time period the numbers cover
m4.metric("Total Records", len(plot_df))                      # WHAT: counts the rows. WHY: shows how much data the numbers are based on


# ---------- 6. GET THE DATA READY FOR PROPHET ----------
# WHY: Prophet is strict. It needs a table with only 2 columns: ds (date) and y (value).
ts_data = plot_df.groupby(date_col)[rev_col].sum().reset_index()  # WHAT: adds up all sales of each day. WHY: Prophet needs one number per day
ts_data.columns = ['ds', 'y']                                 # WHAT: renames the columns to ds and y. WHY: Prophet only understands these exact names
ts_data = ts_data.dropna()                                    # WHAT: removes rows that have missing values. WHY: empty values can break the forecast

if len(ts_data) < 10:                                         # WHAT: checks if we have fewer than 10 days of data. WHY: with too little data a forecast is not trustworthy
    st.warning("Not enough data in this category to build a forecast. Please pick another category.")  # WHAT: shows a yellow message. WHY: tells the user what happened
    st.stop()                                                 # WHAT: stops the program here. WHY: no forecast is possible


# ---------- 7. BUILD AND RUN THE FORECAST ----------
model = Prophet(yearly_seasonality=False, weekly_seasonality=True)  # WHAT: creates the model. It looks for a weekly pattern, not a yearly one. WHY: we may have only a few years of data, so a yearly pattern is hard to trust
model.fit(ts_data)                                            # WHAT: the model learns from the past sales. WHY: it must see the past before it can guess the future
future = model.make_future_dataframe(periods=period)          # WHAT: makes a table of all past dates plus the future days we chose. WHY: tells the model which dates to predict
forecast = model.predict(future)                              # WHAT: predicts the sales for every date. WHY: this gives yhat (the guess), plus yhat_lower and yhat_upper (the possible range)


# ---------- 8. CHART 1: ACTUAL VS PREDICTED BY YEAR ----------
# WHY: it shows in one look whether the forecast matches what really happened.
st.markdown("---")                                            # WHAT: draws a thin line. WHY: separates sections
st.header("Actual vs Predicted Revenue by Year")              # WHAT: section heading. WHY: tells the reader what the chart shows

hist_annual = ts_data.copy()                                  # WHAT: makes a copy of the past data. WHY: so we do not change the original table
hist_annual['year'] = hist_annual['ds'].dt.year               # WHAT: adds a column with the year of each date. WHY: we want to add up money per year
hist_annual = hist_annual.groupby('year')['y'].sum().reset_index()  # WHAT: adds up the REAL money for each year. WHY: this is the "Actual" bar

fore_annual = forecast[['ds', 'yhat']].copy()                 # WHAT: takes only the date and the predicted money. WHY: these are the 2 columns we need
fore_annual['year'] = fore_annual['ds'].dt.year               # WHAT: adds a column with the year. WHY: same reason as above
fore_annual = fore_annual.groupby('year')['yhat'].sum().reset_index()  # WHAT: adds up the PREDICTED money for each year. WHY: this is the "Predicted" bar

comparison_df = pd.merge(fore_annual, hist_annual, on='year', how='left')  # WHAT: joins the two tables by year (how='left' keeps future years even without real data). WHY: so each year has both numbers side by side
comparison_df.columns = ['Year', 'Predicted Revenue', 'Actual Revenue']    # WHAT: gives clear names to the columns. WHY: the chart will show these names

fig_bar = go.Figure()                                         # WHAT: starts an empty chart. WHY: we will add bars to it next
fig_bar.add_trace(go.Bar(x=comparison_df['Year'],             # WHAT: adds the first set of bars; x = the years. WHY: years go along the bottom
                         y=comparison_df['Actual Revenue'],   # WHAT: bar height = real money. WHY: shows what really happened
                         name='Actual',                       # WHAT: label in the legend. WHY: the reader knows what this colour means
                         marker_color='#0071e3'))             # WHAT: blue colour. WHY: real data gets the strong colour
fig_bar.add_trace(go.Bar(x=comparison_df['Year'],             # WHAT: adds the second set of bars; x = the years. WHY: same years, so bars sit side by side
                         y=comparison_df['Predicted Revenue'],  # WHAT: bar height = predicted money. WHY: shows what the model guessed
                         name='Predicted',                    # WHAT: label in the legend. WHY: tells the reader this is the guess
                         marker_color='#ccd6dd'))             # WHAT: light grey colour. WHY: a guess is shown softer than real data
fig_bar.update_layout(barmode='group',                        # WHAT: puts bars next to each other, not stacked. WHY: easy to compare
                      template='plotly_white',                # WHAT: clean white style. WHY: looks neat
                      xaxis_title="Year",                     # WHAT: label under the chart. WHY: explains the bottom line
                      yaxis_title="Revenue (USD)",            # WHAT: label on the left. WHY: explains the numbers and the money unit
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),  # WHAT: puts the legend in a row above the chart on the right. WHY: saves space
                      hovermode="x unified")                  # WHAT: hovering shows both values of one year together. WHY: easy comparison
st.plotly_chart(fig_bar, width="stretch")                     # WHAT: shows the chart on the page, as wide as the page. WHY: nothing appears until we do this


# ---------- 9. CHART 2: THE FORECAST LINE ----------
# WHY: this is the main chart. It shows past sales, the forecast and how unsure the model is.
# NOTE: we draw this chart ourselves. Prophet's own ready-made plot function crashes
# with new pandas versions (error: "truth value of a DataFrame is ambiguous").
st.markdown("---")                                            # WHAT: draws a thin line. WHY: separates sections
st.header("Revenue Forecast")                                 # WHAT: section heading. WHY: tells the reader what the chart shows

fig_line = go.Figure()                                        # WHAT: starts an empty chart. WHY: we will add lines to it
fig_line.add_trace(go.Scatter(x=forecast['ds'],               # WHAT: first line; x = dates. WHY: time goes along the bottom
                              y=forecast['yhat_upper'],       # WHAT: the highest possible guess. WHY: this is the top edge of the "possible range"
                              mode='lines',                   # WHAT: draw as a line. WHY: we need an edge
                              line=dict(width=0),             # WHAT: make the line invisible. WHY: we only need it as an edge for the coloured area
                              showlegend=False,               # WHAT: hide it from the legend. WHY: no need to explain an invisible line
                              hoverinfo='skip'))              # WHAT: no hover box. WHY: avoids a confusing box
fig_line.add_trace(go.Scatter(x=forecast['ds'],               # WHAT: second line; x = dates. WHY: same dates
                              y=forecast['yhat_lower'],       # WHAT: the lowest possible guess. WHY: this is the bottom edge of the range
                              mode='lines',                   # WHAT: draw as a line. WHY: we need an edge
                              line=dict(width=0),             # WHAT: invisible line. WHY: same reason as above
                              fill='tonexty',                 # WHAT: colour the space up to the previous line. WHY: this paints the "possible range"
                              fillcolor='rgba(0,113,227,0.15)',  # WHAT: very light blue. WHY: a soft colour shows "not sure" without hiding the line
                              name='Possible range',          # WHAT: legend label. WHY: the reader knows what the light blue means
                              hoverinfo='skip'))              # WHAT: no hover box. WHY: keep the hover clean
fig_line.add_trace(go.Scatter(x=forecast['ds'],               # WHAT: third line; x = dates. WHY: same dates
                              y=forecast['yhat'],             # WHAT: the main guess for each day. WHY: this is the forecast itself
                              mode='lines',                   # WHAT: draw as a line. WHY: shows the trend
                              line=dict(color='#0071e3', width=2),  # WHAT: blue line, 2 thick. WHY: it is the most important line
                              name='Forecast'))               # WHAT: legend label. WHY: the reader knows it is the forecast
fig_line.add_trace(go.Scatter(x=ts_data['ds'],                # WHAT: fourth series; x = dates of the real data. WHY: we also want to see the truth
                              y=ts_data['y'],                 # WHAT: real daily money. WHY: lets us compare the forecast with reality
                              mode='markers',                 # WHAT: draw as dots, not a line. WHY: daily sales jump up and down, a line would look messy
                              marker=dict(color='#1a1a1a', size=3),  # WHAT: small dark dots. WHY: visible but not heavy
                              name='Actual'))                 # WHAT: legend label. WHY: the reader knows dots = real sales
fig_line.update_layout(template='plotly_white',               # WHAT: clean white style. WHY: looks neat
                       title="",                              # WHAT: no chart title. WHY: the heading above already says it
                       xaxis_title="Date",                    # WHAT: label under the chart. WHY: explains the bottom line
                       yaxis_title="Revenue (USD)",           # WHAT: label on the left. WHY: explains numbers and unit
                       hovermode="x unified")                 # WHAT: hover shows all values of one date together. WHY: easy to read
st.plotly_chart(fig_line, width="stretch")                    # WHAT: shows the chart on the page. WHY: nothing appears until we do this


# ---------- 10. CHART 3: WEEKLY PATTERN ----------
# WHY: it shows which days of the week sell more or less than a normal day.
# HOW TO READ: the 0 line is a normal day. A bar going UP = better than normal. DOWN = weaker.
st.markdown("---")                                            # WHAT: draws a thin line. WHY: separates sections
st.subheader("Weekly Pattern")                                # WHAT: section heading. WHY: tells the reader what the chart shows

week_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']  # WHAT: the days in the right order. WHY: otherwise Python sorts them A-Z (Friday first), which is confusing
weekly = forecast[['ds', 'weekly']].copy()                    # WHAT: takes the date and the weekly effect that Prophet found. WHY: 'weekly' tells how much a day is above or below normal
weekly['day'] = weekly['ds'].dt.day_name()                    # WHAT: adds a column with the day name. WHY: we want to group by day name
weekly = weekly.groupby('day')['weekly'].mean().reindex(week_order)  # WHAT: finds the average effect for each day and puts days in order. WHY: one bar per day

fig_comp = go.Figure()                                        # WHAT: starts an empty chart. WHY: we will add bars to it
fig_comp.add_trace(go.Bar(x=weekly.index,                     # WHAT: bars; x = the day names. WHY: days go along the bottom
                          y=weekly.values,                    # WHAT: bar height = the weekly effect. WHY: shows up or down compared to a normal day
                          marker_color='#0071e3'))            # WHAT: blue colour. WHY: matches the other charts
fig_comp.update_layout(template='plotly_white',               # WHAT: clean white style. WHY: looks neat
                       xaxis_title="Day of week",             # WHAT: label under the chart. WHY: explains the bottom line
                       yaxis_title="Vs average (USD)")        # WHAT: short label on the left. WHY: a long label gets cut off on the page
st.plotly_chart(fig_comp, width="stretch")                    # WHAT: shows the chart on the page. WHY: nothing appears until we do this


# ---------- 11. NOTES AT THE BOTTOM ----------
st.warning("Note: the forecast is based on a short sales history, so treat it as a rough trend, not an exact prediction.")  # WHAT: yellow warning box. WHY: honest message, a forecast is a guess, not a promise
st.caption("Built by Syed | Python, Streamlit, Prophet")      # WHAT: small grey text. WHY: a credit line for the creator