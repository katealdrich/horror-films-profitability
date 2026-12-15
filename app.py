"""What Makes Horror Pay Off? - Dash app.
Reads everything from tmdb_horror.db (no API calls, no API key needed)."""
import os
import sqlite3
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import Dash, html, dcc

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tmdb_horror.db")
conn = sqlite3.connect(DB_PATH, check_same_thread=False)

BLUE = "#1f3a68"
GRAY = "#c5cad3"
TEXT = "#1a2233"
TEXT_2 = "#5b6475"
FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Arial, sans-serif"
SEMIBOLD = "'Segoe UI Semibold', 'Segoe UI', -apple-system, Roboto, Arial, sans-serif"


def style(fig, title, subtitle, y_title):
    fig.update_layout(
        template="simple_white",
        title=dict(
            text=(f"{title}<br>"
                  f"<span style=\"font-family:'Segoe UI', Arial, sans-serif; "
                  f"font-size:13px; color:{TEXT_2}\">{subtitle}</span>"),
            x=0, font=dict(family=SEMIBOLD, size=19, color=TEXT)),
        font=dict(family=FONT, size=14, color=TEXT),
        yaxis_title=y_title,
        showlegend=False,
        margin=dict(l=60, r=20, t=95, b=50),
        height=430,
        hoverlabel=dict(bgcolor="white", font_size=13, font_family=FONT),
        legend=dict(font=dict(family=FONT)),
    )
    fig.update_xaxes(tickfont=dict(family=FONT), title_font=dict(family=FONT))
    fig.update_yaxes(showgrid=True, gridcolor="#edf0f4", zeroline=False,
                     tickfont=dict(family=FONT), title_font=dict(family=FONT))
    fig.update_traces(textfont=dict(family=FONT))
    fig.update_annotations(font_family=SEMIBOLD)
    return fig


def q(sql):
    return pd.read_sql_query(sql, conn)


# ---------- Q1: first-time vs. experienced directors ----------
q1_df = q("""
SELECT CASE WHEN HorrorMovieCount = 1 THEN 'First-Time' ELSE 'Experienced' END AS DirectorGroup,
       AVG(AvgROI) AS GroupROI
FROM (
    SELECT d.DirectorID, COUNT(*) AS HorrorMovieCount,
           AVG((m.Revenue - m.Budget) * 1.0 / m.Budget) AS AvgROI
    FROM Movies m
    INNER JOIN MovieDirectors md ON m.MovieID = md.MovieID
    INNER JOIN Directors d ON md.DirectorID = d.DirectorID
    INNER JOIN MovieGenres mg ON m.MovieID = mg.MovieID
    INNER JOIN Genres g ON mg.GenreID = g.GenreID
    WHERE g.Name = 'Horror' AND m.Budget IS NOT NULL AND m.Budget > 0
    GROUP BY d.DirectorID
) DirectorStats
GROUP BY DirectorGroup;
""").set_index("DirectorGroup").reindex(["First-Time", "Experienced"]).reset_index()

fig_q1 = go.Figure(go.Bar(
    x=q1_df["DirectorGroup"], y=q1_df["GroupROI"], marker_color=[GRAY, BLUE],
    text=[f"{v:.2f}" for v in q1_df["GroupROI"]], textposition="outside",
    hovertemplate="%{x} directors<br>Average ROI: %{y:.2f}<extra></extra>"))
style(fig_q1, "First-time vs. experienced horror directors",
      "Average ROI per director = (revenue − budget) ÷ budget  ·  1.0 = profit equal to the budget",
      "Average ROI")
fig_q1.update_yaxes(range=[min(0, q1_df["GroupROI"].min()), q1_df["GroupROI"].max() * 1.25])
ft, ex = q1_df["GroupROI"].tolist()
headline_q1 = (f"Experienced horror directors averaged an ROI of {ex:.2f}, compared with {ft:.2f} "
               f"for directors with only one horror film.")

# ---------- Q2: engagement per $1M of budget, by genre ----------
q2a_df = q("""
SELECT g.Name AS Genre,
       COUNT(m.MovieID) AS FilmCount,
       ROUND(AVG(m.Budget) / 1000000.0, 2) AS AvgBudget_Millions,
       ROUND(AVG(CAST(m.VoteCount AS REAL) / (m.Budget / 1000000.0)), 2) AS AvgVotesPerMillionBudget
FROM Movies m
INNER JOIN MovieGenres mg ON m.MovieID = mg.MovieID
INNER JOIN Genres g ON mg.GenreID = g.GenreID
WHERE m.Budget >= 10000 AND m.Revenue IS NOT NULL
GROUP BY g.GenreID, g.Name
HAVING COUNT(m.MovieID) >= 15
ORDER BY AvgVotesPerMillionBudget DESC;
""")
q2 = q2a_df.sort_values("AvgVotesPerMillionBudget")
fig_q2 = go.Figure(go.Bar(
    x=q2["AvgVotesPerMillionBudget"], y=q2["Genre"], orientation="h",
    marker_color=[BLUE if g == "Horror" else GRAY for g in q2["Genre"]],
    text=[f"{v:,.0f}" for v in q2["AvgVotesPerMillionBudget"]], textposition="outside",
    customdata=q2[["FilmCount", "AvgBudget_Millions"]],
    hovertemplate=("%{y}<br>Avg votes per $1M: %{x:,.0f}"
                   "<br>Avg budget: $%{customdata[1]:.1f}M"
                   "<br>Films: %{customdata[0]}<extra></extra>")))
style(fig_q2, "Audience engagement per dollar, by genre",
      "Average TMDB audience votes per $1M of budget (horror in navy)", "")
fig_q2.update_layout(height=560)
fig_q2.update_xaxes(title_text="Votes per $1M of budget",
                    range=[0, q2["AvgVotesPerMillionBudget"].max() * 1.2])
fig_q2.update_yaxes(showgrid=False)
h2 = q2a_df[q2a_df["Genre"] == "Horror"].iloc[0]
rank = q2a_df["Genre"].tolist().index("Horror") + 1
headline_q2 = (f"Horror earned {h2['AvgVotesPerMillionBudget']:,.0f} audience votes per $1M of budget, "
               f"#{rank} of {len(q2a_df)} genres.")
if "Action" in q2a_df["Genre"].tolist() and h2["AvgVotesPerMillionBudget"] > \
        q2a_df.loc[q2a_df["Genre"] == "Action", "AvgVotesPerMillionBudget"].iloc[0]:
    a2 = q2a_df[q2a_df["Genre"] == "Action"].iloc[0]
    headline_q2 = headline_q2[:-1] + (f" and about {h2['AvgVotesPerMillionBudget'] / a2['AvgVotesPerMillionBudget']:.0f}x "
                                      f"more than action ({a2['AvgVotesPerMillionBudget']:,.0f}).")

# ---------- Q3: returns by audience rating tier ----------
q3 = q("""
WITH CategorizedMovies AS (
    SELECT CAST(m.Revenue AS REAL) / m.Budget AS ROI,
           CASE WHEN EXISTS (SELECT 1 FROM MovieGenres mg
                             WHERE mg.MovieID = m.MovieID AND mg.GenreID = 27)
                THEN 'Horror' ELSE 'Non-Horror' END AS Category,
           CASE WHEN m.VoteAverage < 5.5 THEN '1. Low (<5.5)'
                WHEN m.VoteAverage <= 7.0 THEN '2. Medium (5.5-7.0)'
                ELSE '3. High (>7.0)' END AS QualityTier
    FROM Movies m
    WHERE m.Budget >= 10000 AND m.Revenue IS NOT NULL AND m.VoteCount >= 50
)
SELECT Category, QualityTier, COUNT(*) AS FilmCount, ROUND(AVG(ROI), 2) AS AvgROI
FROM CategorizedMovies
GROUP BY Category, QualityTier
ORDER BY Category, QualityTier;
""")
q3["Tier"] = q3["QualityTier"].str[3:]
fig_q3 = go.Figure()
for cat, color in [("Horror", BLUE), ("Non-Horror", GRAY)]:
    d = q3[q3["Category"] == cat]
    fig_q3.add_trace(go.Bar(
        x=d["Tier"], y=d["AvgROI"], name=cat, marker_color=color,
        text=[f"{v:.1f}x" for v in d["AvgROI"]], textposition="outside",
        customdata=d["FilmCount"],
        hovertemplate=f"{cat}<br>Rating %{{x}}<br>Avg return: %{{y:.2f}}x<br>Films: %{{customdata}}<extra></extra>"))
style(fig_q3, "Do horror returns depend on audience ratings?",
      "Average return (box office ÷ budget) by audience rating tier", "Return on budget (x)")
fig_q3.update_layout(barmode="group", bargap=0.3, showlegend=True,
                     legend=dict(orientation="h", y=-0.2, x=0, font=dict(family=FONT)))
fig_q3.update_xaxes(title_text="Audience rating (out of 10)")
fig_q3.update_yaxes(range=[0, q3["AvgROI"].max() * 1.2])
h3 = q3[q3["Category"] == "Horror"].set_index("Tier")["AvgROI"]
best_tier = h3.idxmax()
headline_q3 = f"{best_tier.split(' ')[0]}-rated horror films returned the most, an average of {h3.max():.1f}x their budget"
headline_q3 += (", so horror doesn't need top audience ratings to pay off." if not best_tier.startswith("High")
                else ".")

# ---------- Q4: runtime and release month ----------
runtime_df = q("""
SELECT CASE WHEN m.Runtime < 90 THEN 'Under 90'
            WHEN m.Runtime < 100 THEN '90-99'
            WHEN m.Runtime < 110 THEN '100-109'
            ELSE '110+' END AS Runtime_Bracket,
       COUNT(*) AS Films, ROUND(AVG(m.VoteAverage), 2) AS Avg_Rating
FROM Movies m
JOIN MovieGenres mg ON m.MovieID = mg.MovieID AND mg.GenreID = 27
WHERE m.Runtime IS NOT NULL
GROUP BY Runtime_Bracket
ORDER BY MIN(m.Runtime);
""")
month_df = q("""
SELECT CAST(strftime('%m', m.ReleaseDate) AS INTEGER) AS Release_Month,
       COUNT(*) AS Films, ROUND(AVG(m.VoteAverage), 2) AS Avg_Rating
FROM Movies m
JOIN MovieGenres mg ON m.MovieID = mg.MovieID AND mg.GenreID = 27
WHERE m.ReleaseDate IS NOT NULL
GROUP BY Release_Month
ORDER BY Release_Month;
""")
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
month_df["Month"] = month_df["Release_Month"].apply(lambda x: month_names[int(x) - 1])
best_runtime = runtime_df.loc[runtime_df["Avg_Rating"].idxmax(), "Runtime_Bracket"]
best_month = month_df.loc[month_df["Avg_Rating"].idxmax(), "Month"]

fig_q4 = make_subplots(rows=1, cols=2, shared_yaxes=True,
                       subplot_titles=("By runtime (minutes)", "By release month"),
                       column_widths=[0.35, 0.65])
fig_q4.add_trace(go.Scatter(
    x=runtime_df["Runtime_Bracket"], y=runtime_df["Avg_Rating"], mode="markers+text",
    text=runtime_df["Avg_Rating"].round(1), textposition="top center",
    marker=dict(size=14, color=[BLUE if r == best_runtime else GRAY for r in runtime_df["Runtime_Bracket"]],
                line=dict(width=2, color="white")),
    customdata=runtime_df["Films"],
    hovertemplate="%{x} min<br>Avg rating: %{y:.2f}/10<br>Films: %{customdata}<extra></extra>"), row=1, col=1)
fig_q4.add_trace(go.Scatter(
    x=month_df["Month"], y=month_df["Avg_Rating"], mode="lines+markers",
    line=dict(color=GRAY, width=2),
    marker=dict(size=10, color=[BLUE if mo == best_month else GRAY for mo in month_df["Month"]],
                line=dict(width=2, color="white")),
    customdata=month_df["Films"],
    hovertemplate="%{x}<br>Avg rating: %{y:.2f}/10<br>Films: %{customdata}<extra></extra>"), row=1, col=2)
style(fig_q4, "When and how long: what's linked to higher horror ratings?",
      "Average TMDB audience rating (out of 10)", "Avg rating")
y_min = min(runtime_df["Avg_Rating"].min(), month_df["Avg_Rating"].min())
y_max = max(runtime_df["Avg_Rating"].max(), month_df["Avg_Rating"].max())
fig_q4.update_yaxes(range=[y_min - 0.3, y_max + 0.3])
headline_q4 = (f"Horror films running {best_runtime} minutes had the highest average audience rating, "
               f"and {best_month} releases rated highest of any month.")

# ---------- Q5: release density ----------
q5 = q("""
SELECT CASE WHEN Competitors_Month = 0 THEN '0 competitors'
            WHEN Competitors_Month <= 2 THEN '1-2 competitors'
            ELSE '3+ competitors' END AS Density,
       COUNT(*) AS Films,
       ROUND(AVG(Revenue) / 1000000.0, 1) AS Avg_Revenue_M,
       ROUND(AVG(CASE WHEN Budget >= 10000 THEN ROI END), 2) AS Avg_ROI
FROM (
  SELECT m1.MovieID, m1.Budget, m1.Revenue,
         CAST(m1.Revenue AS REAL) / m1.Budget AS ROI,
         COUNT(m2.MovieID) AS Competitors_Month
  FROM Movies m1
  JOIN MovieGenres g1 ON m1.MovieID = g1.MovieID AND g1.GenreID = 27
  LEFT JOIN MovieGenres g2 ON g2.GenreID = 27 AND g2.MovieID <> m1.MovieID
  LEFT JOIN Movies m2 ON m2.MovieID = g2.MovieID
   AND strftime('%Y-%m', m2.ReleaseDate) = strftime('%Y-%m', m1.ReleaseDate)
  WHERE m1.ReleaseDate IS NOT NULL
  GROUP BY m1.MovieID
)
GROUP BY Density
ORDER BY Density;
""")
fig_q5 = make_subplots(rows=1, cols=2, subplot_titles=("Average box office ($M)",
                                                       "Average return (box office ÷ budget)"))
fig_q5.add_trace(go.Bar(
    x=q5["Density"], y=q5["Avg_Revenue_M"], marker_color=BLUE,
    text=[f"${v:.0f}M" for v in q5["Avg_Revenue_M"]], textposition="outside",
    customdata=q5["Films"],
    hovertemplate="%{x}<br>Avg box office: $%{y:.1f}M<br>Films: %{customdata}<extra></extra>"), row=1, col=1)
fig_q5.add_trace(go.Bar(
    x=q5["Density"], y=q5["Avg_ROI"], marker_color=BLUE,
    text=[f"{v:.1f}x" for v in q5["Avg_ROI"]], textposition="outside",
    customdata=q5["Films"],
    hovertemplate="%{x}<br>Avg return: %{y:.2f}x<br>Films: %{customdata}<extra></extra>"), row=1, col=2)
style(fig_q5, "Does competition from other horror films hurt?",
      "Horror films grouped by how many other horror films came out the same month", "")
fig_q5.update_yaxes(range=[0, q5["Avg_Revenue_M"].max() * 1.25], row=1, col=1)
fig_q5.update_yaxes(range=[0, q5["Avg_ROI"].max() * 1.25], row=1, col=2)
r0, r3 = q5["Avg_Revenue_M"].iloc[0], q5["Avg_Revenue_M"].iloc[-1]
headline_q5 = (f"Horror films with no same-month horror competition averaged ${r0:.0f}M at the box office, "
               f"vs. ${r3:.0f}M for films released alongside 3 or more.")

# ---------- Layout ----------
card = {"backgroundColor": "white", "borderRadius": "12px", "padding": "28px",
        "marginBottom": "24px", "boxShadow": "0 1px 4px rgba(26,34,51,0.08)"}


def section(number, headline, explainer, fig):
    return html.Div([
        html.P(f"FINDING {number}", style={"color": BLUE, "fontWeight": "600", "fontSize": "13px",
                                           "letterSpacing": "1.5px", "margin": "0"}),
        html.H2(headline, style={"fontSize": "22px", "fontWeight": "600", "lineHeight": "1.4",
                                 "marginTop": "8px", "color": TEXT}),
        html.P(explainer, style={"color": TEXT_2, "lineHeight": "1.65", "fontSize": "15px"}),
        dcc.Graph(figure=fig, config={"displayModeBar": False}),
    ], style=card)


app = Dash(__name__)
app.title = "What Makes Horror Pay Off?"
server = app.server  # used by gunicorn on Render

app.layout = html.Div([
    html.Div([
        html.H1("What Makes Horror Pay Off?",
                style={"margin": "0", "fontSize": "38px", "fontWeight": "600", "color": "white"}),
        html.P("An analysis of 1,000 popular films on TMDB (500 horror, 500 from other genres), looking at "
       "directors, audience engagement, ratings, release timing and competition. "
       "This app uses a data pull from December 15, 2026; figures differ from our Medium article, "
       "which used an earlier pull, since TMDB's popularity rankings change over time.",
       style={"color": "#d6deeb", "fontSize": "16px", "lineHeight": "1.6",
              "marginBottom": "0", "maxWidth": "720px"}),

    section(1, headline_q1,
            "We grouped horror directors by how many horror films they have in our data: one (first-time) "
            "or two or more (experienced), then averaged each director's return on investment.", fig_q1),
    section(2, headline_q2,
            "Engagement is the number of people who rated a film on TMDB. Dividing by budget shows how much "
            "audience attention each dollar bought. Very low-budget films can push these averages up.", fig_q2),
    section(3, headline_q3,
            "We sorted films into low, medium and high audience-rating tiers and compared average returns. "
            "If horror's bars stay high in lower tiers, its box office depends less on how well it's rated.", fig_q3),
    section(4, headline_q4,
            "Ratings are TMDB user scores out of 10. These are associations, not proof of cause: "
            "for example, longer horror films may rate higher because prestige horror tends to run longer.", fig_q4),
    section(5, headline_q5,
            "We counted how many other horror films came out in the same calendar month as each release. "
            "October is crowded with horror and is also horror's strongest season, so part of this pattern "
            "may reflect Halloween demand rather than competition itself.", fig_q5),

    html.P(["Data: ", html.A("The Movie Database (TMDB)", href="https://www.themoviedb.org", target="_blank"),
            ". This product uses the TMDB API but is not endorsed or certified by TMDB. "
            "Budget and revenue are community-reported and missing for some films; "
            "return figures cover only films with both values available."],
           style={"color": TEXT_2, "fontSize": "13px", "lineHeight": "1.6"}),
], style={"maxWidth": "900px", "margin": "0 auto", "padding": "32px 20px",
          "fontFamily": FONT, "backgroundColor": "#f4f6f9", "color": TEXT})

if __name__ == "__main__":
    app.run(debug=True)
