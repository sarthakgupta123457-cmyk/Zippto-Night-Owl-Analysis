
import pandas as pd, numpy as np, json, os
BASE=os.path.dirname(__file__)
DATA=os.path.join(BASE,"data")
CITY_MAP={"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru","mumbai":"Mumbai","bombay":"Mumbai","gurgaon":"Gurugram","gurugram":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
def prepare():
    o=pd.read_csv(os.path.join(DATA,"orders.csv"))
    rc=pd.read_csv(os.path.join(DATA,"cost_rider_by_hour.csv"))
    s=pd.read_csv(os.path.join(DATA,"stores.csv"))
    cost=json.load(open(os.path.join(DATA,"cost_sheet.json")))
    o["timestamp_is_utc"]=o.created_at.astype(str).str.endswith("Z")
    o["created_at_utc"]=pd.to_datetime(o.created_at,errors="coerce",utc=True)
    m=o.source_system.eq("app")
    o.loc[m,"created_at_utc"]=pd.to_datetime(o.loc[m,"created_at"],errors="coerce").dt.tz_localize("Asia/Kolkata").dt.tz_convert("UTC")
    o["created_ist"]=o.created_at_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    o["city_clean"]=o.city.astype(str).str.strip().str.lower().map(CITY_MAP)
    raw_count=len(o); duplicate_rows=int(o.order_id.duplicated().sum()); utc_rows=int(o.timestamp_is_utc.sum())
    o=o.drop_duplicates("order_id",keep="first").copy()
    refunds=o[o.status.eq("REFUNDED")].copy()
    refunds["parent_order_id"]=refunds.order_id.str.replace(r"-R$","",regex=True)
    refund_map=refunds.groupby("parent_order_id").gmv.sum().abs()
    d=o[(o.status.eq("DELIVERED"))&(~o.is_test)].copy()
    d["refund_gmv"]=d.order_id.map(refund_map).fillna(0)
    d["hour"]=d.created_ist.dt.hour
    d["band"]=np.where(d.hour.between(0,3),"night","day")
    d["net_gmv"]=d.gmv-d.refund_gmv
    d["net_revenue"]=cost["gross_margin_on_goods"]*(d.gmv-d.discount-d.refund_gmv)+d.delivery_fee
    d=d.merge(rc,on="hour",how="left")
    d["packaging_cost"]=cost["packaging_cost_per_order"]
    launch=d[d.created_ist>=pd.Timestamp("2026-09-28")].copy()
    launch["week_start"]=launch.created_ist.dt.to_period("W-SUN").apply(lambda p:p.start_time.date())
    s["city_clean"]=s.city.str.lower().map(CITY_MAP)
    last=d.created_ist.max().date(); n=(last-pd.Timestamp("2026-09-28").date()).days+1
    fixed=s[s.night_enabled.astype(bool)].groupby("city_clean").size()*cost["night_store_cost_per_store_per_night_inr"]*n
    night=launch[launch.band.eq("night")]
    alloc=fixed/night.groupby("city_clean").size()
    launch["fixed_cost_alloc"]=0.0
    launch.loc[launch.band.eq("night"),"fixed_cost_alloc"]=launch.loc[launch.band.eq("night"),"city_clean"].map(alloc.to_dict())
    launch["cm_order"]=launch.net_revenue-launch.rider_cost_per_order-launch.packaging_cost-launch.fixed_cost_alloc
    return o,d,launch,{"raw_rows":raw_count,"duplicate_rows_removed":duplicate_rows,"utc_rows":utc_rows,"test_rows_after_dedupe":int(o.is_test.sum()),"fixed_store_cost_by_city":fixed.to_dict(),"night_calendar_count":n}
if __name__=="__main__":
    o,d,l,meta=prepare()
    print(meta)
    print("Delivered all weeks:",len(d),"since launch:",len(l))
    d.assign(created_ist=d.created_ist.astype(str)).to_csv(os.path.join(DATA,"clean_orders_all.csv"),index=False)
    l.assign(created_ist=l.created_ist.astype(str)).to_csv(os.path.join(DATA,"clean_orders_launch.csv"),index=False)
