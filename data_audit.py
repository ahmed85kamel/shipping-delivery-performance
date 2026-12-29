import pandas as pd, numpy as np, json, glob, os
base='/tmp/olist/csv'
tables={}
for f in sorted(glob.glob(base+'/*.csv')):
    name=os.path.basename(f).replace('olist_','').replace('_dataset.csv','').replace('.csv','')
    df=pd.read_csv(f, low_memory=False)
    tables[name]=df
    print(name, len(df), list(df.columns))
o=tables['orders']
for c in o.columns:
    if 'date' in c or 'timestamp' in c or c.endswith('_at'):
        o[c]=pd.to_datetime(o[c], errors='coerce')
print("\nSTATUS\n", o.order_status.value_counts(dropna=False))
print("\nMISSING by status")
print(o.groupby('order_status')[['order_approved_at','order_delivered_carrier_date','order_delivered_customer_date','order_estimated_delivery_date']].apply(lambda x: x.isna().sum()))
print("\ndup order_id", o.order_id.duplicated().sum(), "dup rows", o.duplicated().sum())
d=o[(o.order_status=='delivered') & o.order_delivered_customer_date.notna()].copy()
print("delivered with date", len(d), "delivered status total", (o.order_status=='delivered').sum())
d['delivery_days']=(d.order_delivered_customer_date-d.order_purchase_timestamp).dt.total_seconds()/86400
d['delay_days']=(d.order_delivered_customer_date.dt.normalize()-d.order_estimated_delivery_date.dt.normalize()).dt.days
d['is_late']=d.delay_days>0
d['handling_days']=(d.order_delivered_carrier_date-d.order_approved_at).dt.total_seconds()/86400
d['transit_days']=(d.order_delivered_customer_date-d.order_delivered_carrier_date).dt.total_seconds()/86400
d['approval_days']=(d.order_approved_at-d.order_purchase_timestamp).dt.total_seconds()/86400
d['promise_days']=(d.order_estimated_delivery_date-d.order_purchase_timestamp).dt.total_seconds()/86400
d['buffer_days']=-d.delay_days
for c in ['delivery_days','delay_days','handling_days','transit_days','approval_days','promise_days','buffer_days']:
    s=d[c].dropna()
    print(c, 'n',len(s),'mean',round(s.mean(),2),'median',round(s.median(),2),'p90',round(s.quantile(.9),2),'min',round(s.min(),2),'max',round(s.max(),2))
print("late", d.is_late.sum(), round(d.is_late.mean()*100,2),'%')
late=d[d.is_late]
print("late delay median/p90/max", late.delay_days.median(), late.delay_days.quantile(.9), late.delay_days.max())
print("stage shares of delivery (means): approval",d.approval_days.mean(),"handling",d.handling_days.mean(),"transit",d.transit_days.mean())
print("late vs ontime handling median", d.groupby('is_late').handling_days.median().to_dict(), "transit median", d.groupby('is_late').transit_days.median().to_dict())
# date logic
print("delivery<purchase", (o.order_delivered_customer_date<o.order_purchase_timestamp).sum())
print("carrier<purchase", (o.order_delivered_carrier_date<o.order_purchase_timestamp).sum())
print("customer<carrier", (o.order_delivered_customer_date<o.order_delivered_carrier_date).sum())
print("approved<purchase", (o.order_approved_at<o.order_purchase_timestamp).sum())
print("estimated<purchase", (o.order_estimated_delivery_date<o.order_purchase_timestamp).sum())
print("purchase range", o.order_purchase_timestamp.min(), o.order_purchase_timestamp.max())
items=tables['order_items']; cust=tables['customers']; sellers=tables['sellers']; rev=tables['order_reviews']
print("items per order", items.groupby('order_id').size().describe().to_dict())
print("multi-seller orders", (items.groupby('order_id').seller_id.nunique()>1).sum())
print("orders no items", (~o.order_id.isin(items.order_id)).sum())
print("freight total/mean", items.freight_value.sum(), items.freight_value.mean(), "price total", items.price.sum())
r=rev.copy(); r['review_creation_date']=pd.to_datetime(r.review_creation_date,errors='coerce')
m=d.merge(r[['order_id','review_score']].drop_duplicates('order_id'), on='order_id', how='left')
print("review coverage delivered", m.review_score.notna().mean())
print(m.groupby('is_late').review_score.agg(['count','mean','median']))
print("1star share late/ontime", m.groupby('is_late').apply(lambda x:(x.review_score==1).mean()).to_dict())
print("5star share", m.groupby('is_late').apply(lambda x:(x.review_score==5).mean()).to_dict())
# routes: dominant seller state per order (first item) + customer state
oi=items.merge(sellers[['seller_id','seller_state']],on='seller_id').sort_values('order_item_id').drop_duplicates('order_id')
rt=d.merge(oi[['order_id','seller_state']],on='order_id').merge(cust[['customer_id','customer_state']],on='customer_id')
g=rt.groupby(['seller_state','customer_state']).agg(orders=('order_id','count'),late_pct=('is_late','mean'),med_delivery=('delivery_days','median')).reset_index()
print("TOP routes by orders\n", g.sort_values('orders',ascending=False).head(10).to_string())
print("WORST routes >=500 orders\n", g[g.orders>=500].sort_values('late_pct',ascending=False).head(10).to_string())
print("same state late", rt.groupby(rt.seller_state==rt.customer_state).is_late.agg(['count','mean']).to_dict())
# seller pareto
si=items.merge(d[['order_id','is_late']],on='order_id')
sg=si.groupby('seller_id').agg(item_rows=('order_id','count'),orders=('order_id','nunique'),late_orders=('is_late','sum')).reset_index()
sg=sg[sg.orders>=50].sort_values('late_orders',ascending=False)
print("sellers >=50 delivered orders", len(sg), "top10 late share", sg.head(10).late_orders.sum()/d.is_late.sum())
print(sg.head(10).to_string())
# category
prod=tables['products']; trans=tables['product_category_name_translation']
ci=items.merge(prod[['product_id','product_category_name']],on='product_id').merge(trans,on='product_category_name',how='left').merge(d[['order_id','is_late','delivery_days']],on='order_id')
cg=ci.groupby('product_category_name_english').agg(items=('order_id','count'),late_pct=('is_late','mean'),med_delivery=('delivery_days','median')).reset_index()
print("categories >=1000 worst late\n", cg[cg['items']>=1000].sort_values('late_pct',ascending=False).head(10).to_string())
# duplicates other tables
for n,df in tables.items(): print("dup rows",n,df.duplicated().sum())
