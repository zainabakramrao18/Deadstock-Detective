from src.ui_theme import render_chart

from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px


MODEL_DIR = Path(__file__).resolve().parent.parent / "models"


# ==================================================
# LOAD MODEL ANALYSIS FILES
# ==================================================

@st.cache_data
def read_analysis(path, version):
    return pd.read_csv(path)


def analysis_file(name):

    path = MODEL_DIR / name

    if not path.exists():
        st.warning(f"Missing analysis file: {name}")
        return pd.DataFrame()

    return read_analysis(
        str(path),
        path.stat().st_mtime_ns
    )


def chart(fig):

    fig.update_layout(
        margin=dict(l=20, r=20, t=55, b=20)
    )

    render_chart(
        fig,
        use_container_width=True
    )


# ==================================================
# AI INTELLIGENCE DASHBOARD
# ==================================================

def show_ai_dashboard(df, metrics, custom_mode=False):

    st.title("AI Intelligence Center")

    st.caption(
        "Predict recorded sales inactivity "
        "over the next 30 days."
    )

    if custom_mode:

        st.warning(
            "Historical evaluation is from the demo "
            "dataset. The pretrained model has not "
            "been validated on your uploaded data."
        )

    test = metrics["test_metrics"]

    original = metrics.get(
        "default_test_metrics", test
    )

    baseline = metrics["baseline_test_metrics"]

    threshold = float(
        metrics.get("decision_threshold", 0.5)
    )

    modes = metrics.get(
        "threshold_modes",
        {
            "aggressive": max(0, threshold - 0.1),
            "balanced": threshold,
            "conservative": min(1, threshold + 0.1)
        }
    )

    # ==============================================
    # TOP PERFORMANCE METRICS
    # ==============================================

    st.subheader("Machine Learning Performance")

    a, b, c, d = st.columns(4)

    a.metric(
        "Selected Model",
        metrics["best_model"]
    )

    b.metric(
        "Test ROC-AUC",
        f"{test['roc_auc']:.4f}"
    )

    c.metric(
        "Balanced Accuracy",
        f"{test['balanced_accuracy']:.2%}"
    )

    reduction = (
        1 - test["false_positives"]
        / original["false_positives"]
        if original["false_positives"]
        else 0
    )

    d.metric(
        "False Alarms Reduced",
        f"{reduction:.2%}"
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Decision Threshold",
        f"{threshold:.0%}"
    )

    b.metric(
        "Precision",
        f"{test['precision']:.2%}"
    )

    c.metric(
        "Recall",
        f"{test['recall']:.2%}"
    )

    d.metric(
        "Specificity",
        f"{test['specificity']:.2%}"
    )

    total_records = sum(
        metrics[k]
        for k in [
            "training_records",
            "validation_records",
            "testing_records"
        ]
    )

    st.caption(
        f"Historical observations: {total_records:,} | "
        f"Test snapshot: {metrics['test_date'][:10]}"
    )

    st.divider()

    overview, tuning, explain, watch = st.tabs([
        "Model Evaluation",
        "Threshold Analysis",
        "Explainable AI",
        "Risk Watchlist"
    ])

    # ==============================================
    # TAB 1: MODEL EVALUATION
    # ==============================================

    with overview:

        st.subheader("Machine Learning Model Comparison")

        comparison = (
            pd.DataFrame(
                metrics["validation_results"]
            )
            .T
            .reset_index()
            .rename(columns={"index": "Algorithm"})
        )

        comparison["roc_auc"] = pd.to_numeric(
            comparison["roc_auc"]
        )

        fig = px.bar(
            comparison,
            x="Algorithm",
            y="roc_auc",
            color="Algorithm",
            title="Validation ROC-AUC by Algorithm",
            text_auto=".4f",
            color_discrete_sequence=[
                "#64748B",
                "#3B82F6",
                "#12A594",
                "#A855F7"
            ]
        )

        fig.update_yaxes(range=[0, 1])

        chart(fig)

        st.subheader("Before and After Optimization")

        rows = []

        metric_columns = [
            "accuracy",
            "precision",
            "recall",
            "f1_score",
            "balanced_accuracy",
            "specificity",
            "roc_auc",
            "average_precision",
            "false_positives"
        ]

        for name, values in [
            ("Majority Baseline", baseline),
            ("Default Threshold (50%)", original),
            (f"Optimized Threshold ({threshold:.0%})", test)
        ]:

            rows.append({
                "Model": name,
                **{
                    k: values[k]
                    for k in metric_columns
                }
            })

        table = pd.DataFrame(rows).set_index("Model")

        formats = {
            k: "{:.2%}"
            for k in [
                "accuracy",
                "precision",
                "recall",
                "f1_score",
                "balanced_accuracy",
                "specificity",
                "average_precision"
            ]
        }

        formats.update({
            "roc_auc": "{:.4f}",
            "false_positives": "{:,.0f}"
        })

        st.dataframe(
            table.style.format(formats),
            use_container_width=True
        )

        performance = pd.DataFrame({
            "Metric": [
                "Accuracy",
                "Precision",
                "Recall",
                "F1 Score",
                "Specificity",
                "Balanced Accuracy"
            ],
            "Original": [
                original["accuracy"] * 100,
                original["precision"] * 100,
                original["recall"] * 100,
                original["f1_score"] * 100,
                original["specificity"] * 100,
                original["balanced_accuracy"] * 100
            ],
            "Optimized": [
                test["accuracy"] * 100,
                test["precision"] * 100,
                test["recall"] * 100,
                test["f1_score"] * 100,
                test["specificity"] * 100,
                test["balanced_accuracy"] * 100
            ]
        })

        fig = px.bar(
            performance,
            x="Metric",
            y=["Original", "Optimized"],
            barmode="group",
            title="Performance Comparison",
            color_discrete_sequence=[
                "#64748B",
                "#12A594"
            ]
        )

        fig.update_yaxes(
            title="Performance (%)",
            range=[0, 100]
        )

        chart(fig)

        st.subheader("Interactive Confusion Matrix")

        choice = st.radio(
            "Select historical test evaluation",
            [
                "Optimized",
                "Default",
                "Majority Baseline"
            ],
            horizontal=True,
            key="ai_confusion_choice"
        )

        values = {
            "Optimized": test,
            "Default": original,
            "Majority Baseline": baseline
        }[choice]

        matrix = values["confusion_matrix"]

        tn, fp = matrix[0]
        fn, tp = matrix[1]

        a, b, c, d = st.columns(4)

        a.metric("True Negatives", f"{tn:,}")
        b.metric("False Positives", f"{fp:,}")
        c.metric("False Negatives", f"{fn:,}")
        d.metric("True Positives", f"{tp:,}")

        fig = px.imshow(
            matrix,
            text_auto=True,
            x=[
                "Predicted Active",
                "Predicted Inactive"
            ],
            y=[
                "Actual Active",
                "Actual Inactive"
            ],
            color_continuous_scale="Blues",
            title=f"{choice} Confusion Matrix"
        )

        chart(fig)

        st.info(
            "Threshold optimization reduces false "
            "positives at the expense of recall. "
            "ROC-AUC measures ranking quality and "
            "does not change with the threshold. "
            "The historical test snapshot has "
            "been evaluated previously."
        )

    # ==============================================
    # TAB 2: THRESHOLD ANALYSIS
    # ==============================================

    with tuning:

        st.subheader("Intelligent Threshold Optimization")

        st.write(
            "The balanced threshold was selected "
            "automatically by maximizing balanced "
            "accuracy on validation data."
        )

        a, b, c = st.columns(3)

        a.metric(
            "Aggressive Threshold",
            f"{modes['aggressive']:.0%}"
        )

        b.metric(
            "Balanced Threshold",
            f"{modes['balanced']:.0%}"
        )

        c.metric(
            "Conservative Threshold",
            f"{modes['conservative']:.0%}"
        )

        sweep = analysis_file(
            "threshold_analysis.csv"
        )

        if not sweep.empty:

            fig = px.line(
                sweep,
                x="threshold",
                y=[
                    "balanced_accuracy",
                    "precision",
                    "recall",
                    "specificity"
                ],
                title="Validation Threshold Performance"
            )

            fig.add_vline(
                x=threshold,
                line_dash="dash",
                line_color="#12A594",
                annotation_text="Selected Threshold"
            )

            fig.update_yaxes(tickformat=".0%")
            fig.update_xaxes(tickformat=".0%")

            chart(fig)

            st.download_button(
                "Download Threshold Analysis",
                sweep.to_csv(index=False),
                file_name="threshold_analysis.csv",
                mime="text/csv",
                key="ai_threshold_download"
            )

        optimized = metrics.get(
            "validation_optimized_metrics", {}
        )

        if optimized:

            st.subheader(
                "Optimized Validation Performance"
            )

            a, b, c = st.columns(3)

            a.metric(
                "Balanced Accuracy",
                f"{optimized['balanced_accuracy']:.2%}"
            )

            b.metric(
                "Precision",
                f"{optimized['precision']:.2%}"
            )

            c.metric(
                "Recall",
                f"{optimized['recall']:.2%}"
            )

        st.subheader("Precision-Recall Analysis")

        pr = analysis_file(
            "precision_recall.csv"
        )

        if not pr.empty:

            fig = px.line(
                pr,
                x="recall",
                y="precision",
                title="Validation Precision-Recall Curve",
                color_discrete_sequence=["#12A594"]
            )

            fig.update_xaxes(tickformat=".0%")
            fig.update_yaxes(tickformat=".0%")

            chart(fig)

        st.caption(
            "Thresholds were selected using validation "
            "data, not test data. Aggressive and "
            "conservative modes are configurable "
            "offsets from the optimized threshold."
        )

    # ==============================================
    # TAB 3: EXPLAINABLE AI
    # ==============================================

    with explain:

        st.subheader("What Influences the AI Model?")

        importance = pd.DataFrame(
            metrics.get("feature_importance", [])
        )

        if not importance.empty:

            importance["Feature"] = (
                importance["feature"]
                .str.replace("_", " ")
                .str.title()
            )

            fig = px.bar(
                importance.sort_values("importance"),
                x="importance",
                y="Feature",
                error_x="std",
                orientation="h",
                title="Global Permutation Feature Importance",
                color_discrete_sequence=["#12A594"]
            )

            fig.update_layout(height=550)

            chart(fig)

            st.dataframe(
                importance[
                    ["Feature", "importance", "std"]
                ],
                hide_index=True,
                use_container_width=True
            )

            st.caption(
                "Permutation importance measures "
                "the change in validation ROC-AUC "
                "when a feature is shuffled. "
                "Error bars show repeat variability. "
                "Negative values are retained. "
                "Importance does not establish causation."
            )

        st.divider()

        st.subheader("Individual Product Investigation")

        records = df.sort_values(
            "ml_inactivity_probability",
            ascending=False
        ).reset_index(drop=True)

        query = st.text_input(
            "Search Product ID or Product Name",
            key="ai_investigation_search"
        )

        if query:

            records = records[
                records["product_id"]
                .astype(str)
                .str.contains(
                    query,
                    case=False,
                    regex=False
                )
                |
                records["product_name"]
                .astype(str)
                .str.contains(
                    query,
                    case=False,
                    regex=False
                )
            ].reset_index(drop=True)

        if records.empty:

            st.info("No matching inventory records.")

        else:

            i = st.selectbox(
                "Select Product and Store",
                records.index,
                format_func=lambda i: (
                    f"{records.loc[i, 'product_id']} | "
                    f"{records.loc[i, 'store_id']}"
                ),
                key="ai_product_investigation"
            )

            record = records.loc[i]

            st.subheader(
                str(record["product_name"])
            )

            a, b, c = st.columns(3)

            a.metric(
                "ML Inactivity Score",
                f"{record['ml_inactivity_probability']:.2f}%"
            )

            b.metric(
                "Rule-Based Risk Score",
                f"{record['risk_score']:.2f}/100"
            )

            c.metric(
                "Capital Tied Up",
                f"{record['capital_tied_up']:,.2f}"
            )

            st.progress(
                float(
                    record["ml_inactivity_probability"]
                ) / 100
            )

            st.write(
                "**Risk Classification:**",
                record["risk_category"]
            )

            st.write(
                "**Rule-Based Explanation:**",
                record["risk_reason"]
            )

            st.write(
                "**Recommended Action:**",
                record["recommended_action"]
            )

            st.write(
                record["recommendation_reason"]
            )

            st.subheader("Model Input Features")

            feature_table = pd.DataFrame({
                "Feature": metrics["features"],
                "Value": [
                    record.get(k)
                    for k in metrics["features"]
                ]
            })

            st.dataframe(
                feature_table,
                hide_index=True,
                use_container_width=True
            )

            st.caption(
                "These are observed feature values "
                "and separate rule-based explanations, "
                "not individual ML feature attributions."
            )

    # ==============================================
    # TAB 4: AI RISK WATCHLIST
    # ==============================================

    with watch:

        st.subheader("Predictive Inventory Risk Watchlist")

        mode = st.radio(
            "AI Detection Mode",
            [
                "Aggressive",
                "Balanced",
                "Conservative",
                "Custom"
            ],
            index=1,
            horizontal=True,
            key="ai_detection_mode"
        )

        if mode == "Custom":

            cutoff = st.slider(
                "Custom Inactivity Score Threshold (%)",
                0,
                100,
                round(threshold * 100),
                key="ai_custom_threshold"
            )

        else:

            cutoff = round(
                modes[mode.lower()] * 100,
                8
            )

        descriptions = {
            "Aggressive": (
                "Broader risk detection. More inventory "
                "records may be flagged for review."
            ),
            "Balanced": (
                "Uses the validation-optimized "
                "classification threshold."
            ),
            "Conservative": (
                "Focuses on stronger inactivity signals "
                "to reduce unnecessary alerts."
            ),
            "Custom": (
                "Uses your manually selected threshold."
            )
        }

        st.info(descriptions[mode])

        st.write(
            f"**Selected Threshold: {cutoff:.0f}%**"
        )

        if mode == "Balanced" and "ml_prediction" in df:

            selected = df["ml_prediction"].eq(1)

        else:

            selected = (
                df["ml_inactivity_probability"]
                .ge(cutoff)
            )

        flagged = df.loc[selected].sort_values(
            "ml_inactivity_probability",
            ascending=False
        ).copy()

        a, b, c = st.columns(3)

        a.metric(
            "Flagged Records",
            f"{len(flagged):,}"
        )

        b.metric(
            "Flagged Inventory Cost",
            f"{flagged['capital_tied_up'].sum():,.2f}"
        )

        c.metric(
            "Share of Filtered Inventory",
            f"{len(flagged) / len(df):.1%}"
            if len(df)
            else "0%"
        )

        fig = px.histogram(
            df,
            x="ml_inactivity_probability",
            nbins=30,
            title="Current Inventory Inactivity Scores",
            color_discrete_sequence=["#12A594"]
        )

        fig.add_vline(
            x=cutoff,
            line_dash="dash",
            line_color="#D9486E",
            annotation_text="Selected Threshold"
        )

        chart(fig)

        st.dataframe(
            flagged[
                [
                    "product_id",
                    "product_name",
                    "store_id",
                    "risk_category",
                    "risk_score",
                    "ml_inactivity_probability",
                    "capital_tied_up",
                    "recommended_action"
                ]
            ],
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Download AI Watchlist",
            flagged.to_csv(index=False),
            file_name="ai_watchlist.csv",
            mime="text/csv",
            key="ai_watchlist_download"
        )

        st.caption(
            "Detection modes change this watchlist "
            "only. They do not change the saved model "
            "or rule-based recommendations. Alternative "
            "thresholds use rounded stored scores."
        )

    st.divider()

    st.info(
        "AI scores are not calibrated probabilities. "
        "Predicted inactivity is not proof of permanent "
        "dead stock or realized financial loss. "
        "Review recommendations before acting."
    )
