# Horror Film Profitability

A five-question analysis of 1,000 films to guide an indie studio's horror strategy, from API data collection to a normalized SQL database, SQL and pandas analysis, and an interactive Dash app.

**[Live App](https://horror-dash-app.onrender.com/)** · **[Read the Article on Medium](https://medium.com/@jwbaudo/horror-movies-luck-of-the-draw-or-carefully-crafted-c7475f6f3b9a)**

> The live app runs on a free server and may take 30–60 seconds to load the first time.

---

## The Question

Horror is known for low budgets and big returns, but what actually drives that? Our team took the role of analysts for the Head of Content Strategy at an independent film studio and asked five questions:

1. **Directors:** Do experienced horror directors deliver better returns than first-time ones?
2. **Engagement:** Does horror earn more audience engagement per dollar of budget than other genres, and does that engagement translate into ROI?
3. **Ratings:** Does horror's box office depend less on audience ratings than other genres?
4. **Runtime and timing:** Are runtime and release month linked to higher audience ratings for horror?
5. **Competition:** Does competition from other horror films released the same month hurt box office revenue and ROI?

## Key Findings

- **Horror stretches every dollar further.** Horror earned [3,482] audience votes per $1M of budget, [second of 13] genres and about [20×] more than action films.
- **Horror doesn't need top ratings to pay off.** Medium-rated horror (5.5–7.0) returned an average of [81×] its budget, far more than top-rated films in other genres ([7.5×]).
- **Longer horror films rate higher.** Average ratings rose with runtime, from [6.3] for films under 90 minutes to [6.8] for films over 110 minutes, likely because longer films are often prestige "elevated horror."
- **Crowded months cut box office.** Horror films facing 3 or more same-month horror competitors averaged [$84M], about [15%] less than films with little or no competition ([$98M]).

See the [Medium article](https://medium.com/@jwbaudo/horror-movies-luck-of-the-draw-or-carefully-crafted-c7475f6f3b9a) for the full story and the recommended studio decisions for each finding.

## Approach

```
TMDB API  →  raw JSON  →  normalized SQLite database  →  SQL analysis  →  pandas verification  →  Dash app
```

**1. Data collection.** Pulled 500 horror and 500 non-horror films from the TMDB `/discover/movie` endpoint, then requested each film's details, credits and release dates from `/movie/{id}`.

**2. Normalization.** The raw API data was not normalized: genres, directors and release dates were stored as lists inside each movie, the same genres and directors repeated across many records, and missing budgets were stored as 0. I split it into a 7-table SQLite schema with primary and foreign keys:

| Table | Contents |
|---|---|
| `Movies` | MovieID, Title, ReleaseDate, Runtime, Budget, Revenue, VoteAverage, VoteCount, Popularity |
| `Genres` | GenreID, Name |
| `MovieGenres` | MovieID, GenreID (bridge table) |
| `Directors` | DirectorID, Name |
| `MovieDirectors` | MovieID, DirectorID (bridge table) |
| `ReleaseTypes` | ReleaseType, Name (Theatrical, Digital, etc.) |
| `Releases` | MovieID, Country, ReleaseType, ReleaseDate |

Budgets, revenue and runtimes of 0 were stored as `NULL` so they would not skew averages.

**3. Analysis.** Each question was answered with SQL in SQLite (joins, a self-join to count same-month competitors, CTEs and `CASE` bucketing), then reproduced independently in pandas using `merge` and `groupby` to confirm the results matched.

**4. Presentation.** Five Plotly charts in a Dash app, written for a general audience, plus a data journalism article on Medium.

## Repository Contents

| File | Description |
|---|---|
| `EAS_Final_Project.ipynb` | Full notebook: data collection, normalization, SQL and pandas analysis, and charts |
| `app.py` | The Dash app, which reads from `tmdb_horror.db` |
| `requirements.txt` | Python packages needed to run the app |

The data files (`raw_tmdb_movies.json`, `tmdb_horror.db`) are not included, in line with TMDB's terms of use. Run the notebook to rebuild them.

## How to Run

1. **Get a TMDB API key** at [themoviedb.org](https://www.themoviedb.org/settings/api) (free).
2. **Run the notebook** (`EAS_Final_Project.ipynb`) in Jupyter or Google Colab. It asks for your API key, pulls the data, and builds `tmdb_horror.db`.
3. **Run the app locally:**
   ```bash
   pip install -r requirements.txt
   python app.py
   ```
   Then open `http://127.0.0.1:8050` in your browser.

TMDB's popularity rankings change daily, so a new data pull will return a slightly different set of films and slightly different numbers. The results above come from data pulled on [DATE].

## Limitations

- **Averages are pulled up by outliers.** A few micro-budget breakout hits produce very large ROI values; medians tell a more conservative story.
- **Associations, not cause and effect.** For example, longer horror films may rate higher because prestige horror tends to run long, not because length itself helps.
- **Community-reported data.** TMDB budgets and revenue are entered by users and missing for some films; return figures cover only films with both values.
- **Popular films only.** The sample is drawn from TMDB's most popular titles, so small independent releases are underrepresented.

## Team and My Role

Group project for EAS 503 at the University at Buffalo, Fall 2026, with [TEAMMATE NAMES].

**My role:** I designed and built the normalized database, turning the raw TMDB API data into a 7-table SQLite schema. I led the analysis for questions 4 and 5 (runtime and release timing, and same-month competition, including the SQL self-join), and I built and deployed the Dash app.

## Tools

Python · SQL (SQLite) · pandas · Plotly · Dash · TMDB API · Render

---

*Data: [The Movie Database (TMDB)](https://www.themoviedb.org). This product uses the TMDB API but is not endorsed or certified by TMDB.*
