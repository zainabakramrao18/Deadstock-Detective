# Modern workspace migration

The Next.js workspace and FastAPI function deploy in the existing Vercel project with **Root Directory** set to `frontend`. The Vercel rewrite keeps API calls on the same domain. Streamlit reads its original root files, and the deployed Python function reads the matching `frontend/src`, `frontend/models` and `frontend/data` assets.

| Checklist | Entry point |
| --- | --- |
| Executive financial totals, division and store exposure | Executive Overview |
| Risk classifications, product and store investigation, score and explanation | Risk Detective |
| Random Forest probabilities, policy thresholds, watchlist and historic evaluation | AI Predictions |
| Three demand methods, safety stock, forecast status and historic backtest | Demand Forecast |
| ABC–XYZ inventory segmentation and segment strategy | Inventory Segmentation |
| Warning thresholds, severity, alert type and notification drill-down | Early Warning Center |
| Capacity-aware transfer recommendations, route flow and export | Transfer Optimizer |
| Ranked product-level recovery and replenishment recommendations | Action Center |
| Product-level discount and sell-through comparisons | Recovery Lab |
| Portfolio contribution, sensitivity and inventory cost waterfall | What-If Studio |
| Markdown objectives, elasticity, margin, uplift and campaign candidates | Markdown Optimizer |
| Action creation, assignment, deadlines, approval, outcomes and activity history | Action Tracker |
| Executive PDF and Excel, full inventory CSV | Report Center |
| CSV and XLSX inspection, mapping, validation and custom analysis | Universal Upload |
| Search, sort, pagination, full columns, drill-down and export | Data & Reports |
| Rule-based inventory questions and conversation history | Floating inventory assistant |
| Google sign-in, account-owned actions and synchronized appearance | Requires Supabase and OAuth configuration |

## Run locally

From the repository root, create a Python 3.12 virtual environment. Install `frontend/requirements.txt` and Uvicorn. Run `python -m uvicorn backend.api:app --app-dir frontend --port 8000`. In another terminal under `frontend`, run `npm ci` and `npm run dev`. Set `INVENTORY_API_URL` if your Python server uses another local address.

Use `python scripts/sync-vercel-engine.py --check` before committing changes to the shared Python modules, model, or included data. To refresh deployment copies from the original files, run the same command without `--check` and review both sets of changes.

## Configure Google and persistence

Apply [the workspace schema](../supabase/migrations/001_workspace.sql) to the intended Supabase project. Configure Google as an Auth provider in Supabase and add the callback URI supplied by Supabase to the Google OAuth client. In Supabase, set the primary site URL to `https://deadstock-detective.vercel.app` and allow any specific preview or local URLs you intend to test.

Set `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in the frontend Vercel project and redeploy. The client uses row-level authorization and the authenticated action-writing function. Google OAuth secrets belong in Supabase. Guest access works without these settings.

## Dataset and export behavior

- Uploaded inventory is held in the active browser workspace session. The Python API processes it per request and does not write it to disk or reuse it in other sessions. The demo remains available from Universal Upload.
- The combined upload limit is 4 MB. A decompressed workbook or processed dataset can be at most 24 MB. Processed datasets are limited to 50,000 product–store rows and must also fit the request size limit.
- The executive workbook includes an optional complete inventory sheet. If the selected workbook crosses the response size limit, scope it to a division or store. The separate CSV export includes complete inventory columns.
- Forecast backtesting and historical model evaluation reference the demo dataset. Uploaded data uses the original trained model, which was evaluated on the source data.
