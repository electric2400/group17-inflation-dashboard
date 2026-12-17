# Nigeria Inflation Monitor (Group 17)

Interactive Plotly Dash dashboard for the SEN 381 project **Forecasting Inflation in Nigeria**.
It shows the headline numbers and one card per research question, each with the question, the finding and the chart.

Live link: https://group17-inflation-dashboard.onrender.com

## Files

| File | Purpose |
|---|---|
| `app.py` | The dashboard (load and summarise, helpers, layout, callbacks) |
| `inflation_fx_monthly_clean.csv` | Cleaned monthly data from Milestone 2 (NBS CPI and CBN exchange rates, Jan 2015 to Oct 2026) |
| `results_summary.csv` | One finding per research question, written by `app.py` each time it starts |
| `requirements.txt` | Packages Render installs |
| `render.yaml` | Render settings (used by the Blueprint option) |
| `assets/style.css` | Page styling, loaded automatically by Dash |

## Run it on your computer

```
cd group17-inflation-dashboard
python -m venv .venv
.venv\Scripts\activate          # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python app.py                   # then open http://127.0.0.1:8050
```

## Filters

- **Years** slider: trend, food gap, exchange rate and seasonality charts
- **Inflation series** (headline, food, core): trend, lag and seasonality charts
- **Policy shocks** on/off, **year-on-year or month-on-month**, **exchange rate view**, and **shock selector** for Q4

## Put it on GitHub

1. Sign in at github.com and click **New repository**. Name it `group17-inflation-dashboard`, choose **Public**, click **Create repository**.
2. Click **uploading an existing file** and drag in everything in this folder, including the `assets` folder and the CSV. Click **Commit changes**.

Or from the command line, inside this folder:

```
git init
git add .
git commit -m "Group 17 dashboard for SEN 381"
git branch -M main
git remote add origin https://github.com/<your-account>/group17-inflation-dashboard.git
git push -u origin main
```

Do not upload the `.venv` folder.

## Deploy on Render

1. Sign up at render.com with your GitHub account.
2. Click **New > Web Service** and pick the repository.
3. Use these settings, then click **Deploy Web Service**:

| Setting | Value |
|---|---|
| Language / Runtime | Python 3 |
| Branch | main |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:server` |
| Instance type | Free |
| Environment variable | `PYTHON_VERSION` = `3.12.7` |

4. Wait for **Your service is live** in the log, then open the link at the top of the page (it ends in `.onrender.com`).

Alternative: **New > Blueprint**, pick the repository, and Render reads `render.yaml` for you.

## After deploying

- Open the link in a private browser window to confirm it works without logging in.
- Paste the link into the last slide of `Group17_Findings_Deck.pptx`, into this README and into the submission form.
- The free plan sleeps after about 15 minutes. Open the link a minute before presenting.

## Data sources

- National Bureau of Statistics, Consumer Price Index: https://microdata.nigerianstat.gov.ng/index.php/catalog/154/related-materials
- Central Bank of Nigeria exchange rates (USD central rate, monthly mean of daily values)
