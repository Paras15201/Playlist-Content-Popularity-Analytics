# Playlist Content, Popularity & Release Format Analytics

An interactive Streamlit platform for exploring playlist snapshot data from France. It connects playlist position with song popularity, duration, explicit content, album structure, release format, artist concentration, and change over time.

## Problem Statement
Playlist data contains rich content signals, but raw snapshots do not immediately show which formats, durations, or album structures are associated with higher ranks. This project turns those snapshots into reproducible descriptive analysis for academic evaluation, portfolio demonstration, and dashboard exploration.

## Objectives
- Validate and prepare playlist snapshots without inventing raw fields.
- Compare Top 10, Top 25, and Top 50 content profiles.
- Examine duration, popularity, explicit-content, album-format, and album-size patterns.
- Track composition and average metrics across dates.
- Provide filter-aware insights and downloadable tables.

## Dataset Description
`Atlantic_France.csv` contains daily playlist snapshots with up to 50 ranked records per date. The supplied data has 27,800 raw rows; the pipeline reports and removes duplicate or structurally invalid records rather than silently hiding them.

### Dataset Fields
| Field | Description |
| --- | --- |
| `date` | Snapshot date |
| `position` | Playlist position, 1 to 50 |
| `song` | Song title |
| `artist` | Artist or artists |
| `popularity` | Source popularity score |
| `duration_ms` | Duration in milliseconds |
| `album_type` | Single, Album, or other release format |
| `total_tracks` | Number of tracks in the album |
| `is_explicit` | Explicit-content flag |
| `album_cover_url` | Album artwork URL |

## Analytical Methodology
`data_processing.py` loads and validates the data, parses dates, checks positions and ranges, standardizes labels, handles missing values, removes duplicate date-position records, and computes all analytical outputs. Numeric missing values use median imputation; categorical gaps use `Unknown`.

### Feature Engineering
Derived fields include `duration_min`, tercile-based `duration_category`, `rank_tier`, `explicit_label`, tercile-based `album_size_category`, tercile-based `popularity_category`, artist frequency/share, and an album track-share dilution proxy. Thresholds are calculated from the loaded dataset and shown in the dashboard.

### Analysis Modules
- **Album structure:** total-track distributions, album size versus popularity and position, album format comparisons, and Spearman associations.
- **Song duration:** duration distributions, duration categories, rank-tier comparisons, and popularity/position associations.
- **Explicit content:** clean versus explicit shares, rank-tier composition, popularity, and duration comparisons.
- **Release format:** Single, Album, and Compilation representation by rank tier and popularity.
- **Rank-tier content:** popularity, duration, explicit share, album size, format, and artist concentration for Top 10/25/50.
- **Date-wise analysis:** popularity, duration, explicit share, album composition, and recent top-ranked tracks.

All results describe observed associations in the supplied playlist snapshots. They do not establish listener preference, geographic causation, or causal effects.

## Streamlit Dashboard Modules
The dashboard includes Overview, Explicit Content, Album Format, Duration, Rank-Tier, Album Structure, Compliance Summary, Date-Wise, and Content Profile Explorer tabs. Every module uses the current sidebar filters and recalculates its KPIs, charts, tables, statistical summaries, and insights automatically.

## User Capabilities
Users can filter by date range, rank tier, explicit status, album type, duration category, artist, and popularity range. Tables hide the index, use readable labels, and provide CSV downloads for filtered data and summaries. Charts use Matplotlib and Seaborn; Plotly is intentionally not used.

## Technology Stack
Python, Streamlit, Pandas, NumPy, Matplotlib, Seaborn, SciPy, and scikit-learn. See `requirements.txt` for compatible dependency ranges.

## Project Structure
```text
app.py                     Streamlit presentation and interactions
data_processing.py         Loading, validation, features, and analytics
requirements.txt           Python dependencies
README.md                  Project documentation
Deployment_Instructions.md Local and cloud deployment guide
Atlantic_France.csv       Raw playlist dataset
Atlantic_France_processed.csv Optional generated processed export
```

## Installation and Running
```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```
The application expects `Atlantic_France.csv` beside `app.py`. To generate the optional processed export directly, run `python data_processing.py`.

## Example Insights
The dashboard generates these at runtime rather than hard-coding them: dominant release format, dominant duration category, explicit-content share, most represented artist, strongest average-popularity rank tier, and the current filtered content profile.

## Limitations
The dataset represents playlist snapshots rather than listener-level behavior. Popularity may be sourced from an external API, repeated songs are not independent listener observations, and observational correlations do not prove causation. Album dilution is represented by a transparent proxy, not a causal measurement.

## Future Scope
Future work could add robust artist-name parsing, song-level rank movement tracking, confidence intervals for comparisons, statistical tests selected by assumptions, scheduled data ingestion, and deployment monitoring.

## Author
Paras15201
