
# DeadStock Detective

### AI-Powered Inventory Intelligence & Financial Recovery System

DeadStock Detective is a retail decision-support platform
that identifies inactive inventory, quantifies financial
exposure and recommends actionable recovery strategies.

## The Problem

Retail businesses often hold slow-moving inventory that
ties up working capital, consumes storage capacity and
reduces operational efficiency.

Traditional inventory reports describe existing stock but
do not always provide predictive risk signals or actionable
recovery recommendations.

## Our Solution

DeadStock Detective combines machine learning, inventory
analytics, financial simulation and operational tracking
in a unified business intelligence platform.

## Key Features

| Workspace | Function |
|---|---|
| Executive Overview | Financial and inventory KPIs |
| Risk Detective | Explainable inventory risk scoring |
| AI Predictions | 30-day sales inactivity prediction |
| Demand Forecast | Historical demand estimation |
| Inventory Segmentation | ABC-XYZ classification |
| Early Warning Center | Proactive inventory alerts |
| Transfer Optimizer | Capacity-aware stock redistribution |
| Action Center | Recovery recommendations |
| Recovery Lab | Financial scenario simulation |
| Markdown Optimizer | Discount scenario optimization |
| AI Copilot | Natural-language inventory assistance |
| Action Tracker | SQLite-based operational tracking |
| Report Center | Professional PDF and Excel reports |
| Data & Reports | Custom dataset analysis and exports |

## Technology Stack

- Python
- Streamlit
- Pandas
- NumPy
- Scikit-learn
- Random Forest
- Plotly
- SQLite
- ReportLab
- OpenPyXL
- Joblib

## System Architecture

Retail Sales and Inventory Data
    -> Data Validation and Preprocessing
    -> Inventory Risk Engine
    -> Financial Exposure Analysis
    -> Machine Learning Prediction
    -> Demand and Transfer Intelligence
    -> Recovery Recommendations
    -> Interactive Dashboard
    -> Action Tracking and Business Reports

## Demonstration Dataset Results

| Metric | Value |
|---|---:|
| Inventory records | 19,596 |
| Unique products | 1,841 |
| Retail stores | 40 |
| Inventory units | 37,576 |
| Total inventory value | 1,816,946.07 |
| Capital at risk | 1,388,010.29 |
| Risk exposure | 76.39% |
| Potential dead stock units | 24,097 |
| Candidate transfers | 111 |
| Candidate transfer units | 221 |

Financial values are expressed in source-dataset
monetary units.

Capital at risk represents flagged inventory cost,
not realized financial loss.

## Machine Learning

The model predicts whether a product-store record
will have no recorded positive sales over the next
30 days.

Multiple classification algorithms were evaluated
using chronological training, validation and test splits.

Random Forest was selected using validation ROC-AUC.

### Held-Out Test Performance

| Metric | Result |
|---|---:|
| ROC-AUC | 0.6312 |
| Accuracy | 60.20% |
| Precision | 75.03% |
| Recall | 63.41% |
| F1 Score | 0.6874 |
| Decision threshold | 0.79 |

The selected threshold balances sensitivity and
specificity using validation data.

The model provides exploratory risk-ranking signals
and should not replace managerial judgment.

## Installation

Create a Python virtual environment:

    python -m venv .venv

Activate it on Windows:

    .\.venv\Scripts\Activate.ps1

Install dependencies:

    pip install -r requirements.txt

Run the application:

    python -m streamlit run main.py

The processed demonstration dataset and trained model
artifacts must be available in their expected directories.

## Project Structure

    Deadstock Detective/
        app.py
        main.py
        requirements.txt
        README.md
        .gitignore
        .streamlit/
            config.toml
        data/
            raw/
            processed/
            database/
        models/
        src/
        tests/
        assets/

## Dataset

Retail Transactions and Stocks Data

Source:
https://data.mendeley.com/datasets/27x8mjm8k4/1

The original dataset is used for research and
demonstration purposes. Refer to the original
repository for attribution and licensing information.

## Privacy and Security

- Uploaded analysis is session-specific.
- Demo data is not overwritten by customer uploads.
- API keys must not be committed to GitHub.
- Operational action records are stored locally.

## Limitations

- Inventory risk scores are heuristic classifications.
- ML predictions have modest discriminatory performance.
- Demand forecasts are directional estimates.
- Markdown scenarios depend on assumed sell-through.
- Transfer recommendations require operational validation.
- Inventory redistribution is not recovered cash.
- Action Tracker outcomes are manually reported.
- Production deployment requires authentication and
  durable database infrastructure.

## Future Enhancements

- ERP and POS integrations
- Automated inventory synchronization
- Advanced demand forecasting
- Multi-user authentication
- Role-based approval workflows
- Cloud database integration
- Validated price elasticity modeling

## Project Vision

Transform reactive inventory management into
proactive, explainable and financially informed
business decision-making.

## Modern Vercel workspace

See the [migration checklist and setup](docs/modern-workspace.md) for the Next.js dashboard and Python API.
