from src.ui_theme import render_chart
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

def show_scenario_dashboard(df):
    st.title("What-If Studio")
    st.caption("Stress-test recovery strategies across the selected inventory. Assumptions are not forecasts.")
    scope = st.radio("Inventory scope", ["At-risk inventory", "All filtered inventory"], horizontal=True)
    data = df[df["risk_category"].isin(["At Risk", "Potential Dead Stock"])] if scope == "At-risk inventory" else df
    if data.empty:
        st.info("No records match this scope.")
        return
    stock = data["stock_on_hand"].to_numpy(dtype=float)
    cost = data["unit_cost"].to_numpy(dtype=float)
    price = data["selling_price"].to_numpy(dtype=float)
    total = float(np.sum(stock * cost))
    def simulate(discount, sell, expense):
        units = np.floor(stock * sell / 100)
        revenue = float(np.sum(units * price * (1-discount/100)))
        released = float(np.sum(units * cost))
        return {"Units sold": int(units.sum()), "Revenue": revenue, "Cost released": released,
                "Remaining capital": total-released, "Contribution": revenue-released-float(units.sum())*expense}
    a,b,c = st.columns(3)
    discount = a.slider("Discount (%)", 0, 100, 20, key="studio_discount")
    sell = b.slider("Assumed sell-through (%)", 0, 100, 60, key="studio_sell")
    expense = c.number_input("Extra cost per unit sold", min_value=0.0, value=0.0, key="studio_expense")
    result = simulate(discount,sell,expense)
    baseline = simulate(0,30,expense)
    for col, name in zip(st.columns(4), ["Revenue","Contribution","Cost released","Remaining capital"]):
        col.metric(name, f"{result[name]:,.2f}", delta=f"{result[name]-baseline[name]:+,.2f}", delta_color="inverse" if name=="Remaining capital" else "normal")
    st.caption("Deltas compare against a reference assumption of 0% discount and 30% sell-through. Monetary units follow the source dataset.")
    st.progress(min(1.0,max(0.0,result["Cost released"]/total)) if total else 0.0)
    st.caption("Share of inventory cost released in this scenario")
    tab1,tab2,tab3=st.tabs(["Strategy comparison","Sensitivity heatmap","Capital waterfall"])
    with tab1:
        rows=[]
        for name,d,s in [("Reference",0,30),("Conservative",10,40),("Balanced",20,60),("Aggressive",40,85),("Custom",discount,sell)]:
            rows.append({"Strategy":name,"Discount (%)":d,"Sell-through (%)":s,**simulate(d,s,expense)})
        comparison=pd.DataFrame(rows)
        fig=px.bar(comparison,x="Strategy",y=["Revenue","Contribution","Cost released"],barmode="group",title="Compare recovery strategies",template="deadstock")
        render_chart(fig,use_container_width=True,theme=None)
        st.dataframe(comparison,hide_index=True,use_container_width=True)
        st.download_button("Download scenario comparison",comparison.to_csv(index=False),"scenario_comparison.csv","text/csv")
    with tab2:
        levels=list(range(0,101,10))
        z=[[simulate(d,s,expense)["Contribution"] for d in levels] for s in levels]
        fig=go.Figure(go.Heatmap(x=levels,y=levels,z=z,colorscale="RdBu",zmid=0,hovertemplate="Discount %{x}%<br>Sell-through %{y}%<br>Contribution %{z:,.2f}<extra></extra>"))
        fig.update_layout(template="deadstock",title="Contribution sensitivity",xaxis_title="Discount (%)",yaxis_title="Assumed sell-through (%)")
        render_chart(fig,use_container_width=True,theme=None)
    with tab3:
        fig=go.Figure(go.Waterfall(x=["Starting inventory cost","Cost released","Remaining capital"],measure=["absolute","relative","total"],y=[total,-result["Cost released"],0],decreasing=dict(marker=dict(color="#12A594")),totals=dict(marker=dict(color="#6D5DE7"))))
        fig.update_layout(template="deadstock",title="Inventory capital bridge")
        render_chart(fig,use_container_width=True,theme=None)
    st.info("Sell-through and discounts are independent user assumptions. Contribution excludes taxes and fixed overhead. Cost released is not cash revenue. No inventory records are changed.")
