# Job Market Intelligence

An interactive Indian job-market analytics application built with Python, Pandas, Plotly and Streamlit.

## Features
- Market overview dashboard
- Job recommendations based on user preferences
- Skill gap analysis for a selected career role
- Job role exploration, including salary, location, work-mode and skill-demand insights

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the application from the repository root:
   ```bash
   streamlit run app/app.py
   ```

## Data
The application uses a processed job-postings dataset stored as a gzip-compressed pickle file in `data/saved_objects/`.
