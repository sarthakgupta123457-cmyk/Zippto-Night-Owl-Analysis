
import streamlit as st, pandas as pd, numpy as np, json, os
import plotly.express as px
from prepare_data import prepare
st.set_page_config(page_title="Zippto Night Owl Analytics",page_icon="🛒",layout="wide")
st.title("Zippto Night Owl | Business & Unit Economics")
st.caption("Delivered, deduplicated, non-test orders. All timestamps normalized to IST.")
with st.spinner("Preparing cleaned dataset..."):
    raw, all_orders, df, meta = prepare()
assign=pd.read_csv(os.path.join(os.path.dirname(__file__),"data","experiment_assignment.csv"))
df=df.merge(assign[["customer_id","experiment_group"]],on="customer_id",how="left")
df["week"]=pd.to_datetime(df.week_start.astype(str))
cities=sorted(df.city_clean.dropna().unique())
bands=["night","day"]
weeks=sorted(df.week_start.astype(str).unique())
c1,c2,c3,c4=st.columns(4)
city_filter=c1.multiselect("City",cities,default=cities)
band_filter=c2.multiselect("Hour band",bands,default=bands)
week_filter=c3.multiselect("Week",weeks,default=weeks)
groups=sorted(df.experiment_group.dropna().unique())
group_filter=c4.multiselect("Experiment group",groups,default=groups)
f=df[df.city_clean.isin(city_filter)&df.band.isin(band_filter)&df.week_start.astype(str).isin(week_filter)&df.experiment_group.isin(group_filter)].copy()
if f.empty: st.warning("No orders match the selected filters."); st.stop()
orders=len(f); gmv=f.gmv.sum(); aov=f.gmv.mean(); cm=f.cm_order.mean()
customers=f.customer_id.nunique()
night_users=f[f.band.eq("night")].groupby("customer_id").size()
repeat=(night_users.ge(2).mean()*100) if len(night_users) else 0
ontime=(f.delivered_minutes<=f.promised_minutes).mean()*100
m1,m2,m3,m4,m5,m6=st.columns(6)
m1.metric("Delivered orders",f"{orders:,}")
m2.metric("GMV",f"₹{gmv/1e6:.2f}M")
m3.metric("AOV",f"₹{aov:,.0f}")
m4.metric("CM / order",f"₹{cm:,.2f}")
m5.metric("Repeat rate",f"{repeat:.1f}%")
m6.metric("On-time",f"{ontime:.1f}%")
st.divider()
left,right=st.columns(2)
with left:
    bycity=f.groupby("city_clean").agg(orders=("order_id","count"),gmv=("gmv","sum"),cm=("cm_order","mean")).reset_index()
    st.subheader("City performance")
    st.plotly_chart(px.bar(bycity,x="city_clean",y="orders",color="city_clean",title="Delivered orders by city"),use_container_width=True)
with right:
    byband=f.groupby("band").agg(orders=("order_id","count"),aov=("gmv","mean"),cm=("cm_order","mean")).reset_index()
    st.subheader("Night vs day")
    st.plotly_chart(px.bar(byband,x="band",y="cm",color="band",title="Contribution margin per order (₹)"),use_container_width=True)
left,right=st.columns(2)
with left:
    st.subheader("Weekly demand")
    weekly=f.groupby(["week_start","band"]).size().reset_index(name="orders")
    st.plotly_chart(px.line(weekly,x="week_start",y="orders",color="band",markers=True),use_container_width=True)
with right:
    st.subheader("Hourly unit economics")
    hourly=f.groupby("hour").agg(orders=("order_id","count"),cm=("cm_order","mean")).reset_index()
    st.plotly_chart(px.bar(hourly,x="hour",y="cm",hover_data=["orders"],title="CM per order by hour"),use_container_width=True)
st.subheader("Experiment readout")
ex=f.groupby("experiment_group").agg(orders=("order_id","count"),night_orders=("band",lambda x:(x=="night").sum()),aov=("gmv","mean"),cm_per_order=("cm_order","mean")).reset_index()
st.dataframe(ex,use_container_width=True,hide_index=True)
st.subheader("Order-level drill-down")
cols=["order_id","created_ist","city_clean","hour","band","experiment_group","gmv","discount","refund_gmv","net_revenue","rider_cost_per_order","packaging_cost","fixed_cost_alloc","cm_order","delivered_minutes","promised_minutes"]
st.dataframe(f[cols].sort_values("created_ist",ascending=False).head(1000),use_container_width=True,hide_index=True)
st.download_button("Download filtered orders CSV",f[cols].to_csv(index=False).encode(),file_name="zippto_filtered_orders.csv",mime="text/csv")
st.info("Ask the data: use the filters and drill-down above; for free-text questions, ask about city, night/day, weekly orders, AOV, on-time %, refunds or contribution margin.")
