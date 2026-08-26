# Deployment Instructions

## Local Deployment

1. Install Python 3.10 or newer and confirm it is available with `python --version`.
2. From the project directory, create a virtual environment:

   ```bash
   python -m venv .venv
   ```

3. Activate it:
   - Linux/macOS: `source .venv/bin/activate`
   - Windows PowerShell: `.venv\Scripts\Activate.ps1`
4. Install dependencies: `python -m pip install -r requirements.txt`.
5. Keep `Atlantic_France.csv` in the same directory as `app.py`.
6. Start the dashboard: `streamlit run app.py`.
7. Open the local URL printed by Streamlit, usually `http://localhost:8501`.

The app processes the raw CSV at startup. Running `python data_processing.py` optionally creates the derived `Atlantic_France_processed.csv` export.

## GitHub Deployment

1. Create a new GitHub repository.
2. Add `app.py`, `data_processing.py`, `requirements.txt`, `README.md`, `Deployment_Instructions.md`, and the dataset CSV.
3. Commit and push the files:

   ```bash
   git add .
   git commit -m "Add playlist analytics dashboard"
   git push origin main
   ```

4. Verify that `Atlantic_France.csv` is at the repository root beside `app.py` and that its ten required columns are present.

## Streamlit Community Cloud

1. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) with GitHub.
2. Select **New app** and choose the repository and `main` branch.
3. Set the main file path to `app.py`.
4. Select **Deploy** and wait for dependency installation from `requirements.txt`.
5. Open the generated URL and confirm the dashboard loads data and sidebar filters update the charts.
6. For a private dataset, configure repository/app access appropriately; do not commit credentials or secrets.

## Troubleshooting

- **ModuleNotFoundError:** Activate the virtual environment and run `python -m pip install -r requirements.txt`. Confirm the selected Python interpreter is the same environment used by Streamlit.
- **FileNotFoundError:** Place `Atlantic_France.csv` beside `app.py`, or update `DATA_PATH` in `app.py` to a valid relative path.
- **CSV parsing errors:** Check that the file is UTF-8 CSV with a single header row and no malformed quoted fields.
- **Invalid dates:** Dates are parsed with day-first handling; malformed values are reported and excluded by the processing report.
- **Missing columns:** The raw file must contain `date`, `position`, `song`, `artist`, `popularity`, `duration_ms`, `album_type`, `total_tracks`, `is_explicit`, and `album_cover_url`.
- **Streamlit deployment failure:** Read the deployment logs, confirm the app file is `app.py`, and verify the Python/package version constraints in `requirements.txt`.
- **Dependency conflicts:** Recreate the virtual environment and install the pinned major-version ranges from a clean environment.
