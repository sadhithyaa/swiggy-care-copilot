"""Run from project root with python -m src.part_a."""
import pandas as pd

from .data import (ROOT, RAW, PROCESSED, audit_orders, clean_orders, read_orders,
                   read_tickets, upper_fence)
from .features import build_features

MEASURES = ["order_value_inr", "delivery_distance_km", "actual_delivery_min",
            "restaurant_rating"]


def table(frame):
    def row(values):
        return "| " + " | ".join(map(str, values)) + " |"
    return "\n".join([row(frame.columns), row(["---"] * len(frame.columns)),
                      *(row(r) for r in frame.round(4).itertuples(index=False, name=None))])


def schema(frame):
    return table(pd.DataFrame({"Column": frame.columns, "Type": frame.dtypes.astype(str),
                               "Missing": frame.isna().sum()}))


def audit_report(raw, tickets, clean, model):
    a = audit_orders(raw)
    unique = raw.drop_duplicates()
    fields = ["restaurant_rating", "customer_age"]
    fixes = pd.DataFrame({"Field": fields, "Values filled": unique[fields].isna().sum(),
                          "Median": unique[fields].median()})
    return f"""# Part A · Synthetic data audit

Rebuild with `python -m src.part_a`. Counts refer to the original files unless specified.

## Orders

{len(raw):,} rows × {raw.shape[1]} columns. {a['total_missing']} missing cells,
{a['exact_duplicates']} exact duplicate rows beyond the first and
{a['unique_order_ids']:,} distinct order IDs. After exact deduplication,
{a['conflicting_ids']} IDs have conflicting records. The raw file has
{a['invalid_dates']} invalid dates and {a['invalid_targets']} nonbinary or missing targets.

{schema(raw)}

### Numeric summary

Counts exclude nulls. Standard deviations use the sample convention.

{table(a['numeric_stats'].rename_axis('Field').reset_index())}

## Tickets

{len(tickets)} rows × {tickets.shape[1]} columns, {tickets.ticket_id.nunique()} distinct ticket IDs,
{tickets.duplicated().sum()} exact duplicates, {tickets.isna().sum().sum()} missing cells and
{(~tickets.order_id.isin(raw.order_id)).sum()} references to unknown orders.
Ticket text is unchanged.

{schema(tickets)}

## Order preparation

Keep the first identical row to prevent double counting. Fail on conflicting IDs.
Parse day-month-year with %d-%m-%Y and export ISO dates. Use observed medians
after deduplication to retain records and reduce sensitivity to extremes.

{table(fixes)}

Flag values strictly above Q3 + 1.5 × IQR (₹{upper_fence(clean.order_value_inr):,.2f}).
Retain all {clean.is_high_value_order.sum()} flagged orders.

## Output verification

- orders_clean.csv has {len(clean):,} rows × {clean.shape[1]} columns, {clean.order_id.nunique():,} unique IDs, {clean.duplicated().sum()} duplicates and {clean.isna().sum().sum()} missing cells.
- orders_model.csv has {len(model):,} rows × {model.shape[1]} columns, {model.distance_band.isna().sum()} missing bands and {model.refund_requested.sum()} refund requests.
- Month is 1–12, Monday is 0 and weekends are Saturday and Sunday. Delay is actual minus promised minutes. Negative values denote early delivery. Delay ratio divides this signed difference by promised minutes. Value per item divides INR by item count.
- Distance bands in km are [0,3], (3,6], (6,10] and (10,∞). Basic, Silver and Gold map to 0, 1 and 2. City tier, cuisine, payment mode and weather use separate binary columns per observed level.
- Keep IDs, city, date and the original binary target for traceability. Exclude identifiers and the label from future predictors. No scaling is applied. Fit scaling only on training folds.
"""


def summaries(df):
    rows = []
    for field in MEASURES:
        s = df[field].dropna()
        low, q1, median, q3, high = s.quantile([0, .25, .5, .75, 1])
        outside = (s < q1 - 1.5 * (q3 - q1)) | (s > upper_fence(s))
        rows.append([field, len(s), low, q1, median, q3, high, s.skew(), outside.sum()])
    return pd.DataFrame(rows, columns=["Field", "N", "Min", "Q1", "Median", "Q3", "Max",
                                      "Skewness", "Outliers"])


def eda_report(raw, clean):
    stats = summaries(clean)
    strongest = stats.loc[stats.Skewness.abs().idxmax()]
    corr = clean.select_dtypes(include="number").corr()["refund_requested"].drop(
        "refund_requested").sort_values(key=abs, ascending=False)
    sections = [f"""# Part A · Exploratory findings

## Distributions

Outliers fall strictly outside the quartiles extended by 1.5 IQR on either side.
Skewness is the adjusted sample coefficient. Raw summaries omit missing observations.

### Raw orders including duplicates

{table(summaries(raw))}

### Cleaned orders

{table(stats)}

{strongest.Field} has the largest absolute skewness ({strongest.Skewness:.2f}).
Median order value is ₹{clean.order_value_inr.median():,.0f} compared with a mean of
₹{clean.order_value_inr.mean():,.2f}. Large purchases pull the mean upward.
Imputation adds observations at the median and can change rating quartiles and outlier counts.

## Numeric associations

Pearson correlations on cleaned orders before feature engineering, sorted by absolute magnitude.
The strongest association is {corr.index[0]} (r = {corr.iloc[0]:+.4f}).

{table(corr.rename('Pearson r').rename_axis('Field').reset_index())}

## Refund requests

{clean.refund_requested.sum()} of {len(clean):,} distinct orders ({clean.refund_requested.mean():.3%})
have requests. These are historical synthetic labels, not approved payouts.
"""]
    for key in ["city_tier", "payment_mode", "weather"]:
        rates = clean.groupby(key).refund_requested.agg(Orders="size", Requests="sum")
        rates["Rate (%)"] = 100 * rates.Requests / rates.Orders
        rates = rates.sort_values("Rate (%)", ascending=False)
        spread = rates["Rate (%)"].iloc[0] - rates["Rate (%)"].iloc[-1]
        sections.append(f"""### {key}

{table(rates.reset_index())}

{rates.index[0]} exceeds {rates.index[-1]} by {spread:.2f} percentage points.
""")
    sections.append("""## Limitations

Synthetic observations do not establish causality or real customer behaviour.
Customers can contribute multiple orders. Group rates are unadjusted.
Cleaning statistics use all available rows. Full-data segmentation statistics are
also a known descriptive simplification for later work. No segmentation was run.
For held-out modelling, learn preprocessing statistics from training folds only.
Actual delivery and derived delays are unavailable before delivery completes.
""")
    return "\n".join(sections)


def main():
    raw = read_orders(RAW / "orders.csv")
    tickets = read_tickets(RAW / "tickets.csv")
    clean = clean_orders(raw)
    model = build_features(clean)
    reports = {"data_audit.md": audit_report(raw, tickets, clean, model),
               "eda_findings.md": eda_report(raw, clean)}
    PROCESSED.mkdir(exist_ok=True)
    (ROOT / "docs").mkdir(exist_ok=True)
    for name, frame in [("orders_clean", clean), ("orders_model", model)]:
        frame.to_csv(PROCESSED / f"{name}.csv", index=False, lineterminator="\n")
        print(name, frame.shape, "missing", frame.isna().sum().sum())
    for name, report in reports.items():
        (ROOT / "docs" / name).write_text(report, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
