"""Stateless inventory workspace API shared by demo and uploaded datasets."""

import base64
from functools import lru_cache
import gzip
from io import BytesIO
import json
import sys
from pathlib import Path
from typing import Literal
from zipfile import BadZipFile, ZipFile

import numpy as np
import pandas as pd
from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models"
DATA = ROOT / "data" / "processed"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ai_copilot import answer_local
from src.demand_forecasting import apply_forecast_method, calculate_forecast_summary
from src.early_warning import calculate_warning_summary, generate_alerts
from src.financial_analysis import calculate_financial_summary, group_financial_analysis
from src.inventory_segmentation import calculate_segment_summary, segment_inventory
from src.markdown_optimizer import OBJECTIVES, calculate_markdown_summary, optimize_markdowns
from src.pipeline import run_pipeline
from src.recovery import compare_strategies, simulate_recovery
from src.recommendations import calculate_transfer_summary
from src.report_generator import generate_excel_report, generate_pdf_report, safe_excel_data
from src.universal_upload import assess_data_quality, detect_columns, prepare_universal_datasets

RISK = ("At Risk", "Potential Dead Stock")
SEARCH = ("product_id", "product_name", "store_id", "risk_category")
MAX_WIRE = 4_000_000
MAX_CSV = 24_000_000
FORECAST_METHODS = ("Weighted Moving Average", "Simple 90-Day Average", "Last 30-Day Demand")
MODULES = Literal["overview", "risk", "ai", "forecast", "segments", "warnings", "transfers",
                  "actions", "recovery", "scenarios", "markdown", "reports", "data", "copilot",
                  "options", "search"]

app = FastAPI(title="DeadStock Detective Intelligence", docs_url=None, redoc_url=None,
              openapi_url=None)


@app.middleware("http")
async def private_responses(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


class Query(BaseModel):
    module: MODULES
    dataset: str | None = Field(default=None, max_length=MAX_WIRE)
    stores: list[str] = Field(default_factory=list, max_length=100)
    divisions: list[str] = Field(default_factory=list, max_length=100)
    category: str = Field(default="", max_length=200)
    search: str = Field(default="", max_length=150)
    product: str = Field(default="", max_length=200)
    product_store: str = Field(default="", max_length=200)
    group: str = Field(default="", max_length=200)
    destination: str = Field(default="", max_length=200)
    alert_type: str = Field(default="", max_length=200)
    min_risk: int = Field(default=0, ge=0, le=100)
    sort: str = Field(default="", max_length=100)
    descending: bool = True
    page: int = Field(default=0, ge=0)
    size: int = Field(default=25, ge=5, le=100)
    download: Literal["", "csv", "pdf", "xlsx"] = ""
    mode: Literal["aggressive", "balanced", "conservative", "custom"] = "balanced"
    cutoff: float = Field(default=79, ge=0, le=100)
    method: Literal["Weighted Moving Average", "Simple 90-Day Average", "Last 30-Day Demand"] = FORECAST_METHODS[0]
    horizon: int = Field(default=30, ge=1, le=180)
    safety_days: int = Field(default=14, ge=0, le=120)
    alert_ai: float = Field(default=79, ge=0, le=100)
    decline: float = Field(default=50, ge=0, le=100)
    coverage: float = Field(default=90, ge=0, le=3650)
    stockout_days: float = Field(default=7, ge=0, le=365)
    exposure: float = Field(default=500, ge=0)
    discount: float = Field(default=20, ge=0, le=100)
    sell: float = Field(default=60, ge=0, le=100)
    expense: float = Field(default=0, ge=0, le=1e9)
    scope: Literal["risk", "all"] = "risk"
    objective: str = Field(default=next(iter(OBJECTIVES)), max_length=100)
    max_discount: int = Field(default=50, ge=0, le=95)
    elasticity: float = Field(default=2, ge=0, le=20)
    margin: float = Field(default=0, ge=0, le=100)
    below_cost: bool = False
    uplift: float = Field(default=0, ge=0, le=500)
    company: str = Field(default="Retail Inventory Analysis", max_length=150)
    include_model: bool = True
    include_inventory: bool = False
    tracked_actions: list[dict] = Field(default_factory=list, max_length=2000)
    question: str = Field(default="", max_length=500)


@lru_cache(maxsize=1)
def demo():
    return pd.read_csv(DATA / "final_inventory.csv", low_memory=False)


@lru_cache(maxsize=8)
def metadata(filename):
    return json.loads((MODEL / filename).read_text())


@lru_cache(maxsize=1)
def backtest():
    frame = pd.read_csv(DATA / "forecast_backtest.csv")
    return records(frame.groupby("snapshot_date", as_index=False).sum())


def records(frame):
    return json.loads(frame.to_json(orient="records", date_format="iso", double_precision=12))


def native(value):
    if isinstance(value, pd.DataFrame):
        return records(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, dict):
        return {key: native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [native(item) for item in value]
    if isinstance(value, np.generic):
        return native(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def response(payload):
    return JSONResponse(native(payload))


def csv_response(frame, name):
    body = gzip.compress(safe_excel_data(frame).to_csv(index=False).encode("utf-8-sig"), compresslevel=5)
    if len(body) > MAX_WIRE:
        raise HTTPException(413, "The export is too large. Narrow the inventory filters.")
    return Response(body, media_type="text/csv", headers={
        "Content-Encoding": "gzip",
        "Content-Disposition": f'attachment; filename="{name}.csv"',
    })


def dataset(token):
    if not token:
        return demo()
    try:
        with gzip.GzipFile(fileobj=BytesIO(base64.b64decode(token, validate=True))) as compressed:
            raw = compressed.read(MAX_CSV + 1)
        if len(raw) > MAX_CSV:
            raise ValueError
        template = demo()
        frame = pd.read_csv(BytesIO(raw), low_memory=False, dtype={"product_id": str, "store_id": str, "target_store": str})
        required = set(template) - {"ml_prediction_aggressive", "ml_prediction_balanced",
                                    "ml_prediction_conservative"}
        if not required.issubset(frame.columns) or frame.empty or len(frame) > 50_000:
            raise ValueError
        for column in template.select_dtypes(include="number").columns.intersection(frame.columns):
            frame[column] = pd.to_numeric(frame[column], errors="coerce").replace([np.inf, -np.inf], np.nan)
        return frame.loc[:, frame.columns.intersection(template.columns)]
    except (ValueError, OSError, EOFError, OverflowError) as exc:
        raise HTTPException(422, "The inventory session is invalid. Reopen the source uploads.") from exc


def search(frame, term, columns=SEARCH):
    if not term or frame.empty:
        return frame
    mask = np.zeros(len(frame), dtype=bool)
    for column in columns:
        if column in frame:
            mask |= frame[column].astype(str).str.contains(term, case=False, regex=False).to_numpy()
    return frame.loc[mask]


def available(frame, field):
    return sorted(frame[field].dropna().astype(str).unique().tolist()) if field in frame else []


def grouped(frame, group, measure):
    if frame.empty:
        return []
    return records(frame.groupby(group, dropna=False)[measure].agg(["sum", "size"])
                   .sort_values("sum", ascending=False).reset_index())


def risk_scope(frame, scope):
    return frame[frame.risk_category.isin(RISK)] if scope == "risk" else frame


def inventory_options(frame):
    return {
        "stores": available(frame, "store_id"),
        "divisions": available(frame, "division"),
        "categories": available(frame, "category"),
        "risk": available(frame, "risk_category"),
        "analysis_date": str(frame.analysis_date.iloc[0]) if len(frame) else "",
    }


def report(frame, q):
    if frame.empty:
        raise HTTPException(422, "No inventory matches these filters.")
    actions = pd.DataFrame(q.tracked_actions) if q.tracked_actions else None
    if q.download == "pdf":
        blob = generate_pdf_report(frame, company_name=q.company, tracked_actions=actions)
        extension, media = "pdf", "application/pdf"
    elif q.download == "xlsx":
        blob = generate_excel_report(frame, tracked_actions=actions,
                                     model_metrics=metadata("model_metrics.json") if q.include_model else None,
                                     include_complete_inventory=q.include_inventory)
        extension, media = "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        return response({"summary": calculate_financial_summary(frame)})
    if len(blob) > MAX_WIRE:
        raise HTTPException(413, "The report is too large. Select a division or a store.")
    return Response(blob, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="deadstock-executive.{extension}"'
    })


def portfolio(frame, q):
    frame = risk_scope(frame, q.scope)
    stock = frame.stock_on_hand.to_numpy(dtype=float)
    cost = frame.unit_cost.to_numpy(dtype=float)
    price = frame.selling_price.to_numpy(dtype=float)
    total = np.sum(stock * cost)

    def simulate(discount, sell):
        units = np.floor(stock * sell / 100)
        revenue = np.sum(units * price * (1 - discount / 100))
        released = np.sum(units * cost)
        return {"units_sold": int(units.sum()), "revenue": revenue, "cost_released": released,
                "remaining_capital": total - released,
                "contribution": revenue - released - units.sum() * q.expense}

    strategies = [("Reference", 0, 30), ("Conservative", 10, 40), ("Balanced", 20, 60),
                  ("Aggressive", 40, 85), ("Custom", q.discount, q.sell)]
    rows = [{"strategy": name, "discount": discount, "sell_through": sell, **simulate(discount, sell)}
            for name, discount, sell in strategies]
    levels = list(range(0, 101, 10))
    return pd.DataFrame(rows), {"summary": simulate(q.discount, q.sell), "starting_capital": total,
                                "levels": levels, "sensitivity": [[i, j, simulate(d, s)["contribution"]]
                                for j, s in enumerate(levels) for i, d in enumerate(levels)]}


def analysis(frame, q):
    payload = {}
    rows = frame
    if q.module == "overview":
        return frame, {
            "summary": calculate_financial_summary(frame),
            "division": records(group_financial_analysis(frame, "division")),
            "stores": records(group_financial_analysis(frame, "store_id")),
            "risk": records(group_financial_analysis(frame, "risk_category")),
            "date": str(frame.analysis_date.iloc[0]) if len(frame) else "",
        }
    if q.module == "risk":
        payload["summary"] = calculate_financial_summary(frame)
        payload["chart"] = grouped(frame, "risk_category", "capital_at_risk")
    elif q.module == "ai":
        model = metadata("model_metrics.json")
        threshold = model.get("decision_threshold", .5)
        cutoff = q.cutoff / 100 if q.mode == "custom" else model.get("threshold_modes", {}).get(q.mode, threshold)
        rows = frame.assign(watchlist=frame.ml_inactivity_probability >= cutoff * 100)
        if q.group == "Watchlist":
            rows = rows[rows.watchlist]
        payload = {"model": model, "importance": records(pd.read_csv(MODEL / "feature_importance.csv")),
                   "threshold": cutoff * 100,
                   "summary": {"predicted_inactive_records": int(rows.watchlist.sum()),
                               "flagged_inventory_cost": rows.loc[rows.watchlist, "capital_tied_up"].sum(),
                               "average_probability": rows.ml_inactivity_probability.mean()}}
    elif q.module == "forecast":
        rows = apply_forecast_method(frame, q.method, q.horizon, q.safety_days)
        options = available(rows, "forecast_status")
        if q.group:
            rows = rows[rows.forecast_status == q.group]
        payload = {"summary": calculate_forecast_summary(rows), "groups": options,
                   "chart": grouped(rows, "forecast_status", "projected_excess_value")}
        if not q.dataset:
            payload.update(backtest=backtest(), accuracy=metadata("forecast_metrics.json"))
    elif q.module == "segments":
        rows = segment_inventory(frame)
        payload = {"chart": records(calculate_segment_summary(rows)),
                   "groups": available(rows, "inventory_segment")}
        if q.group:
            rows = rows[rows.inventory_segment == q.group]
    elif q.module == "warnings":
        rows = generate_alerts(frame, q.alert_ai, q.decline, q.coverage, q.stockout_days, q.exposure)
        options = available(rows, "severity")
        types = available(rows, "alert_type")
        if q.alert_type:
            rows = rows[rows.alert_type == q.alert_type]
        if q.group:
            rows = rows[rows.severity == q.group]
        payload = {"summary": calculate_warning_summary(rows), "groups": options, "alert_types": types,
                   "chart": grouped(rows, "alert_type", "capital_at_risk")}
    elif q.module == "transfers":
        rows = frame[frame.suggested_transfer_units > 0]
        options = available(rows, "target_store")
        if q.destination:
            rows = rows[rows.target_store == q.destination]
        payload = {"summary": calculate_transfer_summary(rows), "groups": options,
                   "chart": records(rows.groupby(["store_id", "target_store"], as_index=False)
                                    .suggested_transfer_units.sum().nlargest(30, "suggested_transfer_units"))}
    elif q.module == "actions":
        payload = {"chart": grouped(rows, "recommended_action", "capital_at_risk"),
                   "groups": available(rows, "recommended_action")}
        if q.group:
            rows = rows[rows.recommended_action == q.group]
    elif q.module == "recovery":
        rows = rows.sort_values("priority_index", ascending=False)
        if not rows.empty:
            item = rows.iloc[0]
            inputs = item.stock_on_hand, item.unit_cost, item.selling_price
            payload = {"item": records(rows.head(1))[0],
                       "summary": simulate_recovery(*inputs, q.discount, q.sell)}
            rows = compare_strategies(*inputs, q.sell)
    elif q.module == "scenarios":
        rows, payload = portfolio(frame, q)
    elif q.module == "markdown":
        rows = risk_scope(frame, q.scope)
        rows, scenarios = optimize_markdowns(rows, q.objective, q.max_discount,
                                             demand_elasticity=q.elasticity, minimum_margin=q.margin,
                                             allow_below_cost=q.below_cost, campaign_uplift=q.uplift)
        if q.group == "Campaign candidates" and not rows.empty:
            rows = rows[rows.discount_percent > 0]
        payload = {"summary": calculate_markdown_summary(rows)}
        if q.product and not scenarios.empty:
            payload["scenarios"] = records(scenarios)
    return rows, payload


DEFAULT_SORT = {
    "risk": "priority_index", "ai": "ml_inactivity_probability", "forecast": "projected_excess_value",
    "segments": "capital_at_risk", "transfers": "transfer_inventory_value",
    "actions": "priority_index", "data": "capital_at_risk",
}


@app.get("/v1/health")
def health():
    return response({"status": "ok", "demo_records": len(demo()), "model": metadata("model_metrics.json")["best_model"]})


@app.post("/v1/module")
def module(q: Query):
    frame = dataset(q.dataset)
    if q.module == "options":
        return response(inventory_options(frame))
    if q.stores:
        frame = frame[frame.store_id.isin(q.stores)]
    if q.divisions:
        frame = frame[frame.division.isin(q.divisions)]
    if q.category:
        frame = frame[frame.category == q.category]
    if q.module == "search":
        matches = search(frame, q.search)
        return response({"rows": records(matches[list(SEARCH)].drop_duplicates().head(8))})
    if q.module == "copilot":
        if not q.question.strip():
            raise HTTPException(422, "Enter a question about the active inventory.")
        if frame.empty:
            raise HTTPException(422, "No inventory matches these filters.")
        result = answer_local(q.question, frame)
        return response({"answer": result, "method": "Local rules"})
    if q.module not in {"overview", "reports", "scenarios"}:
        frame = search(frame, q.search)
    if q.module == "risk":
        frame = frame[frame.risk_score >= q.min_risk]
        if q.group:
            frame = frame[frame.risk_category == q.group]
    if q.product:
        frame = frame[frame.product_id.astype(str) == q.product]
    if q.product_store:
        frame = frame[frame.store_id.astype(str) == q.product_store]
    if q.module == "reports":
        return report(frame, q)
    if frame.empty:
        return csv_response(frame, q.module) if q.download == "csv" else response({"rows": [], "total": 0})
    rows, payload = analysis(frame, q)
    sort = q.sort or DEFAULT_SORT.get(q.module)
    if sort in rows:
        rows = rows.sort_values(sort, ascending=not q.descending, kind="stable")
    if q.download == "csv":
        return csv_response(rows, q.module)
    start = q.page * q.size
    payload.update(rows=records(rows.iloc[start:start + q.size]), total=len(rows))
    return response(payload)


def read_table(upload, sheet):
    raw = upload.file.read(MAX_WIRE + 1)
    if len(raw) > MAX_WIRE:
        raise ValueError("The file exceeds the upload limit.")
    filename = (upload.filename or "").lower()
    if filename.endswith(".csv"):
        return pd.read_csv(BytesIO(raw), low_memory=False), []
    if filename.endswith(".xlsx"):
        with ZipFile(BytesIO(raw)) as archive:
            if sum(member.file_size for member in archive.infolist()) > MAX_CSV:
                raise ValueError("The workbook exceeds the expanded size limit.")
        with pd.ExcelFile(BytesIO(raw), engine="openpyxl") as workbook:
            return workbook.parse(sheet if sheet else 0), workbook.sheet_names
    raise ValueError("Select a CSV or XLSX file.")


@app.post("/v1/inspect")
def inspect_upload(file: UploadFile, kind: Literal["sales", "inventory"] = Form(...),
                   sheet: str = Form("")):
    try:
        frame, sheets = read_table(file, sheet)
        mapping, details = detect_columns(frame, kind)
        return response({"columns": list(map(str, frame.columns)), "sheets": sheets,
                         "mapping": mapping, "details": records(details),
                         "quality": assess_data_quality(frame)})
    except (ValueError, OSError, KeyError, BadZipFile) as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/v1/upload")
def upload(sales: UploadFile, inventory: UploadFile, options: str = Form(max_length=16000)):
    try:
        config = json.loads(options)
        sales_frame, _ = read_table(sales, config.get("sales_sheet"))
        inventory_frame, _ = read_table(inventory, config.get("inventory_sheet"))
        prepared = prepare_universal_datasets(
            sales_frame, inventory_frame, config["sales_mapping"], config["inventory_mapping"],
            **{key: bool(config.get(key)) for key in ("dayfirst", "positive_sales_only", "allow_open_ended",
                  "remove_sales_duplicates", "remove_inventory_duplicates")}
        )
        frame = run_pipeline(prepared["sales"], prepared["inventory"])
        raw = frame.to_csv(index=False).encode()
        token = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
        if len(token) > MAX_WIRE or len(raw) > MAX_CSV or len(frame) > 50_000:
            raise ValueError("The processed inventory exceeds the current workspace size limit.")
        return response({"dataset": token, "summary": calculate_financial_summary(frame),
                         "validation": prepared["validation"], "notes": prepared["standardization_notes"]})
    except (ValueError, OSError, KeyError, TypeError, BadZipFile) as exc:
        raise HTTPException(422, str(exc)) from exc
