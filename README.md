# HR Analytics Dashboard

A real-time workforce intelligence dashboard built with Python, Streamlit, MongoDB, and Plotly.

## Features

- Live HR analytics dashboard with interactive filters and visualizations
- MongoDB-backed employee dataset with aggregation-based KPIs
- Dashboard views for headcount, salary analysis, performance, and attrition
- Environment-based configuration using `.env` and secure `.gitignore`

## Quick Start

1. Copy `env.example` to `.env`
2. Update `MONGO_URI`, `DB_NAME`, and `COLLECTION_NAME`
3. Install dependencies:
   ```bash
   pip install -r requirments.txt
   ```
4. Run the app:
   ```bash
   streamlit run app.py
   ```

## Notes

- Do not commit `.env` or local virtual environments to Git.
- The repository is linked to two remotes: the original resume repo and this HR Analytics repo.

