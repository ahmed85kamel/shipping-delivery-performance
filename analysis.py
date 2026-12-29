"""
Shipping & Delivery Performance — Sessions 2 analysis (real Olist data).

Source: Brazilian E-Commerce Public Dataset by Olist
        (Kaggle: olistbr/brazilian-ecommerce), licence CC BY-NC-SA 4.0.
        Attribute Olist as source; non-commercial portfolio use.
        Real historical anonymised marketplace data. The carrier is NOT
        identified in the data — "carrier transit" is a stage, never a
        named company. Not employer data.

Run in VS Code / terminal:
    python analysis.py
Reads:  data/*.csv   (extract session-1-data.zip, or if data/ is missing
        run:  python download_data.py   — geolocation is not needed here)
Writes: outputs/summary.md + outputs/*.csv

Definitions (identical to Session 1):
- Base population: orders with order_status = 'delivered' AND a customer
  delivery date. Cancelled/unavailable/etc. are counted, never silently
  dropped, and excluded from late/on-time KPIs.
- Late: delivered CALENDAR date after estimated delivery calendar date.
  delay_days = delivered date - estimated date (whole days, >0 = late).
  buffer_days = -delay_days (positive = delivered early).
- Stage durations are fractional days from timestamps:
  approval = purchase -> approved; seller handling = approved -> carrier
  handover; carrier transit = carrier handover -> customer delivery.
  delivery_days = purchase -> customer delivery.
  promise_days = estimated delivery - purchase (fractional).
- Route (seller state -> customer state) is at ORDER grain using the first
  item's seller (order_item_id = 1 / lowest). Multi-seller orders exist and
  are counted in the summary; they are not double-counted in routes.
- Seller Pareto is at distinct (order, seller) grain for delivered orders.
- Category performance is at ITEM grain (each item inherits its order's
  late flag); freight share = freight / (price + freight).
- Review impact is an ASSOCIATION, not proven causation.
- Scenarios are mechanical ESTIMATES under stated assumptions, not forecasts.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy import stats

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
OUT = BASE / "outputs"

REQUIRED = {
    "orders": "olist_orders_dataset.csv",
    "items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "translation": "product_category_name_translation.csv",
}


def load() -> dict:
    missing = [f for f in REQUIRED.values() if not (DATA / f).exists()]
    if missing:
        print("Missing data files:", missing)
        print("Fix: unzip session-1-data.zip in this folder, OR run:")
        print("    python download_data.py")
        print("(download_data.py fetches the Olist dataset from Kaggle's "
              "public endpoint into data/; geolocation is not needed.)")
        sys.exit(1)
    return {k: pd.read_csv(DATA / v, low_memory=False)
            for k, v in REQUIRED.items()}


def r(x, nd=2):
    return None if pd.isna(x) else round(float(x), nd)


def pct(x, nd=2):
    return None if pd.isna(x) else round(100 * float(x), nd)


def wilson_ci(k, n, z=1.959964):
    """Wilson score interval for a proportion. Returns (lo, hi)."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (centre - half, centre + half)


def newcombe_diff_ci(k1, n1, k2, n2):
    """Newcombe interval for p1 - p2 built from Wilson intervals."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson_ci(k1, n1)
    l2, u2 = wilson_ci(k2, n2)
    d = p1 - p2
    lo = d - np.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + np.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return (lo, hi)


def main():
    t = load()
    OUT.mkdir(exist_ok=True)
    orders, items = t["orders"], t["items"]
    customers, sellers = t["customers"], t["sellers"]
    products, reviews, trans = t["products"], t["reviews"], t["translation"]

    for c in ["order_purchase_timestamp", "order_approved_at",
              "order_delivered_carrier_date", "order_delivered_customer_date",
              "order_estimated_delivery_date"]:
        orders[c] = pd.to_datetime(orders[c], errors="coerce")

    status_counts = orders["order_status"].value_counts(dropna=False)
    d = orders[(orders.order_status == "delivered")
               & orders.order_delivered_customer_date.notna()].copy()
    delivered_status_n = int((orders.order_status == "delivered").sum())

    sec = 86400.0
    d["delivery_days"] = (d.order_delivered_customer_date
                          - d.order_purchase_timestamp).dt.total_seconds() / sec
    d["approval_days"] = (d.order_approved_at
                          - d.order_purchase_timestamp).dt.total_seconds() / sec
    d["handling_days"] = (d.order_delivered_carrier_date
                          - d.order_approved_at).dt.total_seconds() / sec
    d["transit_days"] = (d.order_delivered_customer_date
                         - d.order_delivered_carrier_date).dt.total_seconds() / sec
    d["promise_days"] = (d.order_estimated_delivery_date
                         - d.order_purchase_timestamp).dt.total_seconds() / sec
    d["delay_days"] = (d.order_delivered_customer_date.dt.normalize()
                       - d.order_estimated_delivery_date.dt.normalize()).dt.days
    d["buffer_days"] = -d["delay_days"]
    d["is_late"] = d["delay_days"] > 0
    d["purchase_month"] = d.order_purchase_timestamp.dt.to_period("M").astype(str)

    n, n_late = len(d), int(d.is_late.sum())
    late_rate = d.is_late.mean()
    late, ontime = d[d.is_late], d[~d.is_late]

    # ---------- order-level enrichments ----------
    items_sorted = items.sort_values(["order_id", "order_item_id"])
    first_item = items_sorted.drop_duplicates("order_id")[
        ["order_id", "seller_id", "product_id"]]
    order_freight = items.groupby("order_id").agg(
        item_count=("order_item_id", "count"),
        seller_count=("seller_id", "nunique"),
        order_price_brl=("price", "sum"),
        order_freight_brl=("freight_value", "sum")).reset_index()
    order_freight["freight_share_pct"] = (
        100 * order_freight.order_freight_brl
        / (order_freight.order_price_brl + order_freight.order_freight_brl))

    d = (d.merge(first_item, on="order_id", how="left")
           .merge(sellers[["seller_id", "seller_state"]], on="seller_id", how="left")
           .merge(customers[["customer_id", "customer_state"]],
                  on="customer_id", how="left")
           .merge(order_freight, on="order_id", how="left"))
    d["route"] = d.seller_state + "->" + d.customer_state
    d["same_state"] = d.seller_state == d.customer_state

    # reviews: earliest review per order (duplicates counted, not hidden)
    reviews["review_creation_date"] = pd.to_datetime(
        reviews["review_creation_date"], errors="coerce")
    rev_dup_orders = int(reviews.order_id.duplicated().sum())
    rev = (reviews.sort_values(["order_id", "review_creation_date", "review_id"])
           .drop_duplicates("order_id")[["order_id", "review_score"]])
    d = d.merge(rev, on="order_id", how="left")
    late, ontime = d[d.is_late], d[~d.is_late]  # refresh after merges

    # ---------- 1. headline KPIs ----------
    headline = {
        "all_orders": len(orders),
        "delivered_status_orders": delivered_status_n,
        "delivered_with_date_base_n": n,
        "delivered_without_date_excluded": delivered_status_n - n,
        "non_delivered_orders": len(orders) - delivered_status_n,
        "late_orders": n_late,
        "on_time_orders": n - n_late,
        "late_pct": pct(late_rate),
        "on_time_pct": pct(1 - late_rate),
        "delivery_median_days": r(d.delivery_days.median()),
        "delivery_mean_days": r(d.delivery_days.mean()),
        "delivery_p90_days": r(d.delivery_days.quantile(0.90)),
        "delivery_max_days": r(d.delivery_days.max()),
        "late_delay_median_days": r(late.delay_days.median(), 1),
        "late_delay_p90_days": r(late.delay_days.quantile(0.90), 1),
        "late_delay_max_days": int(late.delay_days.max()),
        "promise_median_days": r(d.promise_days.median()),
        "buffer_median_days": r(d.buffer_days.median(), 1),
        "buffer_p10_days": r(d.buffer_days.quantile(0.10), 1),
        "buffer_p90_days": r(d.buffer_days.quantile(0.90), 1),
        "multi_seller_delivered_orders": int((d.seller_count > 1).sum()),
        "delivered_orders_without_items": int(d.item_count.isna().sum()),
        "orders_without_items_all": int((~orders.order_id.isin(items.order_id)).sum()),
        "review_coverage_delivered_pct": pct(d.review_score.notna().mean()),
        "duplicate_review_rows_dropped": rev_dup_orders,
        "negative_handling_orders": int((d.handling_days < 0).sum()),
        "negative_transit_orders": int((d.transit_days < 0).sum()),
        "missing_carrier_date_delivered": int(d.order_delivered_carrier_date.isna().sum()),
        "missing_approved_date_delivered": int(d.order_approved_at.isna().sum()),
    }

    # ---------- 2. stage decomposition + attribution ----------
    # Attribution method (stated, descriptive — not causal):
    # For each late order, benchmark each stage at the ON-TIME MEDIAN for
    # that stage. excess_stage = max(0, stage - on-time median).
    # Aggregate share = sum(excess_stage) / sum(all excess) across late
    # orders. "Dominant stage" = stage with the largest excess in that order.
    stages = ["approval_days", "handling_days", "transit_days"]
    bench = {s: ontime[s].median() for s in stages}
    rows = []
    for label, grp in [("all_delivered", d), ("on_time", ontime), ("late", late)]:
        row = {"group": label, "orders": len(grp)}
        for s in stages + ["delivery_days", "promise_days"]:
            row[f"{s}_mean"] = r(grp[s].mean())
            row[f"{s}_median"] = r(grp[s].median())
            row[f"{s}_p90"] = r(grp[s].quantile(0.90))
        rows.append(row)
    stage_df = pd.DataFrame(rows)

    exc = pd.DataFrame({s: (late[s] - bench[s]).clip(lower=0) for s in stages})
    exc_total = exc.sum().sum()
    attr = {}
    dominant = exc.idxmax(axis=1)
    has_excess = exc.sum(axis=1) > 0
    for s in stages:
        attr[s] = {
            "on_time_median_benchmark_days": r(bench[s]),
            "late_median_days": r(late[s].median()),
            "excess_days_total_late_orders": r(exc[s].sum(), 1),
            "share_of_total_excess_pct": pct(exc[s].sum() / exc_total),
            "late_orders_where_dominant": int(((dominant == s) & has_excess).sum()),
            "pct_late_orders_where_dominant":
                pct(((dominant == s) & has_excess).mean()),
        }
    attr_df = pd.DataFrame(attr).T.reset_index().rename(columns={"index": "stage"})
    stage_out = pd.concat([stage_df.assign(section="stage_levels"),
                           attr_df.assign(section="late_excess_attribution")],
                          ignore_index=True, sort=False)
    stage_out.to_csv(OUT / "stage_decomposition.csv", index=False)

    # ---------- 3. monthly trend (purchase month) ----------
    monthly = d.groupby("purchase_month").agg(
        delivered_orders=("order_id", "count"),
        late_orders=("is_late", "sum"),
        late_pct=("is_late", lambda x: round(100 * x.mean(), 2)),
        median_delivery_days=("delivery_days", lambda x: r(x.median())),
        median_handling_days=("handling_days", lambda x: r(x.median())),
        median_transit_days=("transit_days", lambda x: r(x.median())),
        median_buffer_days=("buffer_days", lambda x: r(x.median(), 1)),
        mean_review_score=("review_score", lambda x: r(x.mean())),
    ).reset_index()
    monthly.to_csv(OUT / "monthly_kpis.csv", index=False)
    # "mature" months for trend reading: >=1,000 delivered orders
    mature = monthly[monthly.delivered_orders >= 1000]
    worst_month = mature.loc[mature.late_pct.idxmax()]
    best_month = mature.loc[mature.late_pct.idxmin()]

    # ---------- 4. routes ----------
    routed = d[d.route.notna()].copy()
    routes = routed.groupby(["seller_state", "customer_state", "route"]).agg(
        delivered_orders=("order_id", "count"),
        late_orders=("is_late", "sum"),
        late_pct=("is_late", lambda x: round(100 * x.mean(), 2)),
        median_delivery_days=("delivery_days", lambda x: r(x.median())),
        median_handling_days=("handling_days", lambda x: r(x.median())),
        median_transit_days=("transit_days", lambda x: r(x.median())),
        median_promise_days=("promise_days", lambda x: r(x.median())),
        median_buffer_days=("buffer_days", lambda x: r(x.median(), 1)),
        mean_freight_brl=("order_freight_brl", lambda x: r(x.mean())),
        mean_freight_share_pct=("freight_share_pct", lambda x: r(x.mean())),
    ).reset_index()
    routes["excess_late_orders_vs_overall"] = (
        routes.late_orders - routes.delivered_orders * late_rate).round(1)
    routes = routes[routes.delivered_orders >= 100].sort_values(
        "late_pct", ascending=False)
    routes.to_csv(OUT / "route_lateness.csv", index=False)
    routes500 = routes[routes.delivered_orders >= 500]
    top5_routes = routes500.head(5)

    same = routed.groupby("same_state").agg(
        orders=("order_id", "count"), late_orders=("is_late", "sum"),
        late_pct=("is_late", lambda x: round(100 * x.mean(), 2)),
        median_delivery_days=("delivery_days", lambda x: r(x.median())),
        median_transit_days=("transit_days", lambda x: r(x.median())),
        mean_freight_brl=("order_freight_brl", lambda x: r(x.mean())),
    )

    # ---------- 5. seller Pareto (distinct order-seller grain) ----------
    os_pairs = (items[["order_id", "seller_id"]].drop_duplicates()
                .merge(d[["order_id", "is_late", "handling_days"]],
                       on="order_id", how="inner"))
    seller = os_pairs.groupby("seller_id").agg(
        delivered_orders=("order_id", "nunique"),
        late_orders=("is_late", "sum"),
        late_pct=("is_late", lambda x: round(100 * x.mean(), 2)),
        median_handling_days=("handling_days", lambda x: r(x.median())),
    ).reset_index().merge(sellers[["seller_id", "seller_state"]],
                          on="seller_id", how="left")
    seller50 = seller[seller.delivered_orders >= 50].sort_values(
        ["late_orders", "late_pct"], ascending=False).reset_index(drop=True)
    seller50["rank"] = seller50.index + 1
    seller50["share_of_all_late_pct"] = (100 * seller50.late_orders / n_late).round(2)
    seller50["cumulative_share_of_all_late_pct"] = (
        seller50.share_of_all_late_pct.cumsum()).round(2)
    seller50.to_csv(OUT / "seller_pareto.csv", index=False)
    top10_sellers = seller50.head(10)
    top10_share = pct(top10_sellers.late_orders.sum() / n_late)
    sellers_for_50pct = int((seller50.cumulative_share_of_all_late_pct < 50).sum() + 1) \
        if (seller50.cumulative_share_of_all_late_pct >= 50).any() else None

    # ---------- 6. categories (item grain) ----------
    cat_items = (items.merge(products[["product_id", "product_category_name"]],
                             on="product_id", how="left")
                 .merge(trans, on="product_category_name", how="left")
                 .merge(d[["order_id", "is_late", "delivery_days"]],
                        on="order_id", how="inner"))
    cat_items["category_en"] = cat_items.product_category_name_english.fillna(
        "unknown / not translated")
    cat_items["freight_share_pct"] = (
        100 * cat_items.freight_value
        / (cat_items.price + cat_items.freight_value))
    category = cat_items.groupby("category_en").agg(
        items=("order_id", "count"),
        orders=("order_id", "nunique"),
        late_item_pct=("is_late", lambda x: round(100 * x.mean(), 2)),
        median_delivery_days=("delivery_days", lambda x: r(x.median())),
        mean_price_brl=("price", lambda x: r(x.mean())),
        mean_freight_brl=("freight_value", lambda x: r(x.mean())),
        mean_freight_share_pct=("freight_share_pct", lambda x: r(x.mean())),
    ).reset_index().sort_values("late_item_pct", ascending=False)
    category.to_csv(OUT / "category_performance.csv", index=False)
    cat1000 = category[category["items"] >= 1000]

    # ---------- 7. promise buffer ----------
    buffer_buckets = pd.cut(
        d.buffer_days,
        bins=[-np.inf, -14, -7, -1, 0, 7, 14, np.inf],
        labels=["late >14d", "late 8-14d", "late 1-7d", "on the day (0)",
                "early 1-7d", "early 8-14d", "early >14d"])
    buffer_dist = buffer_buckets.value_counts().reindex(
        ["late >14d", "late 8-14d", "late 1-7d", "on the day (0)",
         "early 1-7d", "early 8-14d", "early >14d"])
    promise_routes = routes500.copy()
    promise_routes["promise_minus_typical_actual_days"] = (
        promise_routes.median_promise_days
        - promise_routes.median_delivery_days).round(2)
    promise_routes["promise_below_typical_actual"] = (
        promise_routes.promise_minus_typical_actual_days < 0)
    promise_routes = promise_routes.sort_values(
        "promise_minus_typical_actual_days")
    promise_routes.to_csv(OUT / "promise_buffer.csv", index=False)
    n_promise_below = int(promise_routes.promise_below_typical_actual.sum())
    tightest = promise_routes.head(5)

    # ---------- 8. freight effects (order grain) ----------
    fr = d[d.order_freight_brl.notna()].copy()
    fr["freight_quartile"] = pd.qcut(fr.order_freight_brl, 4,
                                     labels=["Q1 cheapest", "Q2", "Q3",
                                             "Q4 most expensive"])
    freight_q = fr.groupby("freight_quartile", observed=True).agg(
        orders=("order_id", "count"),
        late_pct=("is_late", lambda x: round(100 * x.mean(), 2)),
        median_freight_brl=("order_freight_brl", lambda x: r(x.median())),
        median_delivery_days=("delivery_days", lambda x: r(x.median())),
        median_transit_days=("transit_days", lambda x: r(x.median())),
    )
    spear_freight_transit = stats.spearmanr(
        fr.order_freight_brl, fr.transit_days, nan_policy="omit")
    spear_freight_delivery = stats.spearmanr(
        fr.order_freight_brl, fr.delivery_days, nan_policy="omit")
    freight_stats = {
        "orders_with_freight": len(fr),
        "total_freight_brl_delivered_orders": r(fr.order_freight_brl.sum(), 2),
        "mean_freight_brl_late": r(fr[fr.is_late].order_freight_brl.mean()),
        "mean_freight_brl_on_time": r(fr[~fr.is_late].order_freight_brl.mean()),
        "median_freight_brl_late": r(fr[fr.is_late].order_freight_brl.median()),
        "median_freight_brl_on_time": r(fr[~fr.is_late].order_freight_brl.median()),
        "mean_freight_share_pct_late": r(fr[fr.is_late].freight_share_pct.mean()),
        "mean_freight_share_pct_on_time": r(fr[~fr.is_late].freight_share_pct.mean()),
        "spearman_freight_vs_transit_rho": r(spear_freight_transit.statistic, 3),
        "spearman_freight_vs_delivery_rho": r(spear_freight_delivery.statistic, 3),
    }

    # ---------- 9. late vs review (association, not causation) ----------
    rev_d = d[d.review_score.notna()]
    rl, ro = rev_d[rev_d.is_late].review_score, rev_d[~rev_d.is_late].review_score
    mw = stats.mannwhitneyu(rl, ro, alternative="two-sided")
    cliffs_delta = 2 * mw.statistic / (len(rl) * len(ro)) - 1
    # Welch CI for mean difference (late - on-time)
    mdiff = rl.mean() - ro.mean()
    se = np.sqrt(rl.var(ddof=1) / len(rl) + ro.var(ddof=1) / len(ro))
    review_rows = []
    for label, s in [("late", rl), ("on_time", ro)]:
        k1, k5 = int((s == 1).sum()), int((s == 5).sum())
        lo1, hi1 = wilson_ci(k1, len(s))
        lo5, hi5 = wilson_ci(k5, len(s))
        review_rows.append({
            "group": label, "reviewed_orders": len(s),
            "mean_score": r(s.mean()), "median_score": r(s.median(), 1),
            "one_star_orders": k1, "one_star_pct": pct(k1 / len(s)),
            "one_star_pct_ci_low": pct(lo1), "one_star_pct_ci_high": pct(hi1),
            "five_star_orders": k5, "five_star_pct": pct(k5 / len(s)),
            "five_star_pct_ci_low": pct(lo5), "five_star_pct_ci_high": pct(hi5),
        })
    d1 = newcombe_diff_ci(int((rl == 1).sum()), len(rl),
                          int((ro == 1).sum()), len(ro))
    d5 = newcombe_diff_ci(int((rl == 5).sum()), len(rl),
                          int((ro == 5).sum()), len(ro))
    review_rows.append({
        "group": "difference_late_minus_on_time",
        "reviewed_orders": len(rev_d),
        "mean_score": r(mdiff),
        "mean_diff_ci_low": r(mdiff - 1.959964 * se),
        "mean_diff_ci_high": r(mdiff + 1.959964 * se),
        "one_star_pct": pct((rl == 1).mean() - (ro == 1).mean()),
        "one_star_pct_ci_low": pct(d1[0]), "one_star_pct_ci_high": pct(d1[1]),
        "five_star_pct": pct((rl == 5).mean() - (ro == 5).mean()),
        "five_star_pct_ci_low": pct(d5[0]), "five_star_pct_ci_high": pct(d5[1]),
        "mann_whitney_u": float(mw.statistic),
        "mann_whitney_p_value": float(mw.pvalue),
        "cliffs_delta": r(cliffs_delta, 3),
    })
    pd.DataFrame(review_rows).to_csv(OUT / "review_impact.csv", index=False)

    # ---------- 10. scenarios (ESTIMATES, mechanical, stated assumptions) ----------
    scenarios = []

    def add_scenario(name, assumption, base_n, new_late_n):
        scenarios.append({
            "scenario": name, "assumption": assumption,
            "base_orders": int(base_n),
            "base_late_orders": int(n_late),
            "base_late_pct": pct(n_late / n),
            "estimated_late_orders_after": r(new_late_n, 1),
            "estimated_late_pct_after": pct(new_late_n / n),
            "estimated_late_orders_avoided": r(n_late - new_late_n, 1),
            "estimated_late_pct_point_reduction": r(
                100 * (n_late - new_late_n) / n),
            "label": "ESTIMATE - mechanical scenario, not a forecast",
        })

    # A: cap carrier transit at P90 of on-time transit; shift delivery earlier
    transit_cap = ontime.transit_days.quantile(0.90)
    ok = d.transit_days.notna()
    new_deliv = (d.order_delivered_customer_date
                 - pd.to_timedelta((d.transit_days - transit_cap).clip(lower=0),
                                   unit="D"))
    new_late_a = int(((new_deliv.dt.normalize()
                       > d.order_estimated_delivery_date.dt.normalize())
                      & ok).sum() + (d.is_late & ~ok).sum())
    add_scenario(
        "A_transit_capped_at_on_time_p90",
        f"Every order's carrier transit capped at {transit_cap:.2f} days "
        "(P90 of on-time orders); delivery date shifts earlier by the "
        "excess; promise unchanged; approval/handling unchanged.",
        ok.sum(), new_late_a)

    # B: seller handling SLA — cap handling at 2.0 days
    for sla in (2.0, 3.0):
        ok_h = d.handling_days.notna()
        new_deliv_h = (d.order_delivered_customer_date
                       - pd.to_timedelta((d.handling_days - sla).clip(lower=0),
                                         unit="D"))
        new_late_b = int(((new_deliv_h.dt.normalize()
                           > d.order_estimated_delivery_date.dt.normalize())
                          & ok_h).sum() + (d.is_late & ~ok_h).sum())
        add_scenario(
            f"B_seller_handling_sla_{sla:.0f}_days",
            f"Every order's seller handling capped at {sla:.1f} days; "
            "delivery date shifts earlier by the excess; transit and "
            "promise unchanged.",
            ok_h.sum(), new_late_b)

    # C: top-5 worst big routes (>=500 orders) improved to overall late rate
    avoided_c = float((top5_routes.delivered_orders
                       * (top5_routes.late_pct / 100 - late_rate)).sum())
    add_scenario(
        "C_top5_worst_big_routes_to_overall_rate",
        "Top-5 routes by late % among routes with >=500 delivered orders "
        f"({', '.join(top5_routes.route)}) each improve to the overall "
        f"late rate {pct(late_rate)}%; order volumes unchanged; expected "
        "value, fractional orders.",
        top5_routes.delivered_orders.sum(), n_late - avoided_c)

    # D: top-10 repeat-late sellers (>=50 orders) improved to overall rate
    avoided_d = float((top10_sellers.delivered_orders
                       * (top10_sellers.late_pct / 100 - late_rate)).sum())
    add_scenario(
        "D_top10_repeat_late_sellers_to_overall_rate",
        "Top-10 sellers by late-order count (sellers with >=50 delivered "
        f"orders) each improve to the overall late rate {pct(late_rate)}%; "
        "distinct order-seller grain; volumes unchanged; expected value. "
        "Overlaps scenario C — do not add scenarios together.",
        top10_sellers.delivered_orders.sum(), n_late - avoided_d)

    # E: A + B(2d) combined mechanically (shows non-additivity)
    ok_e = d.transit_days.notna() & d.handling_days.notna()
    shift_e = ((d.transit_days - transit_cap).clip(lower=0)
               + (d.handling_days - 2.0).clip(lower=0))
    new_deliv_e = d.order_delivered_customer_date - pd.to_timedelta(shift_e, unit="D")
    new_late_e = int(((new_deliv_e.dt.normalize()
                       > d.order_estimated_delivery_date.dt.normalize())
                      & ok_e).sum() + (d.is_late & ~ok_e).sum())
    add_scenario(
        "E_transit_cap_plus_handling_sla2_combined",
        f"Scenario A (transit cap {transit_cap:.2f}d) and B (handling SLA "
        "2.0d) applied together to the same orders; demonstrates scenarios "
        "overlap and must not be summed.",
        ok_e.sum(), new_late_e)

    scen_df = pd.DataFrame(scenarios)
    scen_df.to_csv(OUT / "scenarios.csv", index=False)

    # ---------- summary.md (numbers identical to CSVs above) ----------
    def md_table(df, cols=None):
        cols = cols or list(df.columns)
        lines = ["| " + " | ".join(cols) + " |",
                 "|" + "---|" * len(cols)]
        for _, row in df.iterrows():
            lines.append("| " + " | ".join(
                "" if pd.isna(row[c]) else str(row[c]) for c in cols) + " |")
        return "\n".join(lines)

    s = []
    s.append("# Shipping & Delivery Performance — Analysis Summary (Olist real data)\n")
    s.append("Source: Brazilian E-Commerce Public Dataset by Olist "
             "(Kaggle `olistbr/brazilian-ecommerce`), CC BY-NC-SA 4.0. "
             "Real historical anonymised marketplace orders (purchases "
             f"{orders.order_purchase_timestamp.min():%Y-%m-%d} to "
             f"{orders.order_purchase_timestamp.max():%Y-%m-%d}). "
             "Carrier not identified in the data. Generated by `analysis.py`; "
             "every number below is computed from `data/*.csv` and matches "
             "the CSVs in this folder.\n")
    s.append("## Headline KPIs\n")
    for k, v in headline.items():
        s.append(f"- {k}: {v}")
    s.append(f"- order_status_counts: "
             + ", ".join(f"{k}={v}" for k, v in status_counts.items()))
    s.append("\n## Stage decomposition (fractional days)\n")
    s.append(md_table(stage_df))
    s.append("\n### Late-order excess attribution\n")
    s.append("Method: each late order's stage duration minus the on-time "
             "median for that stage, floored at 0; shares are of total "
             "excess days across late orders. Descriptive decomposition, "
             "not causal attribution.\n")
    s.append(md_table(attr_df))
    s.append("\n## Monthly trend (purchase month; first/last months are "
             "partial — read months with >=1,000 delivered orders)\n")
    s.append(md_table(monthly))
    s.append(f"\n- Worst mature month: {worst_month.purchase_month} at "
             f"{worst_month.late_pct}% late ({int(worst_month.delivered_orders)} orders)")
    s.append(f"- Best mature month: {best_month.purchase_month} at "
             f"{best_month.late_pct}% late ({int(best_month.delivered_orders)} orders)")
    s.append("\n## Routes (seller state -> customer state, order grain, "
             "first item's seller; CSV holds routes with >=100 orders)\n")
    s.append("Worst routes with >=500 delivered orders:\n")
    s.append(md_table(routes500.head(10),
                      ["route", "delivered_orders", "late_orders", "late_pct",
                       "median_delivery_days", "median_transit_days",
                       "median_buffer_days",
                       "excess_late_orders_vs_overall"]))
    s.append("\nBest routes with >=500 delivered orders:\n")
    s.append(md_table(routes500.tail(5),
                      ["route", "delivered_orders", "late_orders", "late_pct",
                       "median_delivery_days", "median_transit_days",
                       "median_buffer_days"]))
    s.append("\n### Same-state vs cross-state\n")
    s.append(md_table(same.reset_index().rename(
        columns={"same_state": "same_state"})))
    s.append("\n## Seller Pareto (distinct order-seller grain, sellers with "
             ">=50 delivered orders)\n")
    s.append(f"- Sellers with >=50 delivered orders: {len(seller50)}")
    s.append(f"- Top-10 repeat-late sellers: {int(top10_sellers.late_orders.sum())} "
             f"late orders = {top10_share}% of all {n_late} late orders")
    s.append(f"- Sellers (ranked by late orders) needed to reach 50% of all "
             f"late orders: {sellers_for_50pct}")
    s.append(md_table(top10_sellers,
                      ["rank", "seller_id", "seller_state", "delivered_orders",
                       "late_orders", "late_pct", "median_handling_days",
                       "share_of_all_late_pct",
                       "cumulative_share_of_all_late_pct"]))
    s.append("\n## Categories (item grain; CSV holds all categories)\n")
    s.append("Highest late-item % among categories with >=1,000 items:\n")
    s.append(md_table(cat1000.head(10)))
    s.append("\nLowest late-item % among categories with >=1,000 items:\n")
    s.append(md_table(cat1000.tail(5)))
    s.append("\n## Promise buffer\n")
    s.append(f"- Median promise {headline['promise_median_days']} days vs "
             f"median actual {headline['delivery_median_days']} days; median "
             f"buffer {headline['buffer_median_days']} days early; buffer "
             f"P10 {headline['buffer_p10_days']}, P90 {headline['buffer_p90_days']}.")
    for label, cnt in buffer_dist.items():
        s.append(f"- buffer {label}: {int(cnt)} orders ({pct(cnt / n)}%)")
    s.append(f"- Routes (>=500 orders) where median promise < median actual "
             f"delivery: {n_promise_below} of {len(promise_routes)}")
    s.append("Tightest-promise big routes (median promise minus median actual):\n")
    s.append(md_table(tightest,
                      ["route", "delivered_orders", "late_pct",
                       "median_promise_days", "median_delivery_days",
                       "promise_minus_typical_actual_days",
                       "median_buffer_days"]))
    s.append("\n## Freight effects (order grain)\n")
    for k, v in freight_stats.items():
        s.append(f"- {k}: {v}")
    s.append(md_table(freight_q.reset_index()))
    s.append("\n## Late vs review score (ASSOCIATION, not causation)\n")
    s.append(md_table(pd.DataFrame(review_rows)))
    s.append(f"- Mann-Whitney U (late vs on-time scores): U={mw.statistic:.1f}, "
             f"p<0.001 (scipy value underflows to {mw.pvalue:.3g}); "
             f"Cliff's delta={r(cliffs_delta, 3)} "
             "(negative = late orders score lower).")
    s.append("- Proportion CIs are Wilson; difference CIs are Newcombe; "
             "mean-difference CI is Welch normal approximation.")
    s.append("\n## Improvement scenarios (ESTIMATES — mechanical, "
             "assumptions stated; do not add scenarios together)\n")
    s.append(md_table(scen_df))
    s.append("\n## Honesty notes\n")
    s.append("- Delivered orders with a delivery date only for late KPIs; "
             "non-delivered statuses counted above, not dropped silently.")
    s.append("- Carrier is not identified; transit findings describe the "
             "stage/route, never a named carrier.")
    s.append("- Review gap is association, not proven causation.")
    s.append("- Scenarios are estimates under stated mechanical assumptions, "
             "not forecasts; they overlap.")
    s.append("- Monthly trend is by purchase month for delivered orders; "
             "2016-11 has no delivered orders and 2018-09/2018-10 purchases "
             "have no delivered orders in this extract, so the delivered "
             "trend effectively ends 2018-08. Early months are tiny/partial.")
    s.append("- Reconciliation vs Session 1 guide: headline late % and stage "
             "medians match. Two figures differ by denominator/grain, both "
             "deliberate: (1) review 1-star/5-star shares here use REVIEWED "
             "orders as denominator (late 1-star 53.71%), whereas Session 1 "
             "divided by all delivered orders (52.5%); (2) seller Pareto here "
             "counts distinct (order, seller) pairs (top-10 = 15.72% of late "
             "orders), whereas Session 1 summed late flags over item rows "
             "(17.7%), double-counting multi-item orders.")
    s.append("- Negative stage durations exist in the source (see headline "
             "counts: handling <0, transit <0 — timestamp logic issues). "
             "They are kept as-is; medians are not materially affected.")
    (OUT / "summary.md").write_text("\n".join(s) + "\n", encoding="utf-8")

    print(f"Base delivered orders: {n}  late: {n_late} ({pct(late_rate)}%)")
    print("Wrote:", sorted(p.name for p in OUT.iterdir()))


if __name__ == "__main__":
    main()
