// UPDATE 31 Dec 2026: every measure now carries a Description (definition + population/denominator),
// so the semantic model is readable by people and by Copilot. No DAX, folder or format changed.
// Shipping & Delivery Performance (Olist real data) — Tabular Editor C# script
// Creates/updates the measures listed in dax-measures.csv on table FactOrders.
// HOW TO USE: open the .pbix in Power BI Desktop, open Tabular Editor
// (External Tools), paste this script into Advanced Scripting, run it,
// then save the model back to Power BI Desktop and refresh.
// STATUS: this script was NOT executed in Power BI / Tabular Editor as part
// of this project session, and no .pbix file was built. Review before use.
// Source data: Brazilian E-Commerce Public Dataset by Olist, CC BY-NC-SA 4.0.

var table = Model.Tables["FactOrders"];

void UpsertMeasure(string name, string folder, string dax, string format, string description)
{
    var measure = table.Measures.FirstOrDefault(m => m.Name == name);
    if (measure == null) measure = table.AddMeasure(name);
    measure.Expression = dax;
    measure.DisplayFolder = folder;
    measure.FormatString = format;
    measure.Description = description;
}

UpsertMeasure("All Orders", "01 Headline", "COUNTROWS ( FactOrders )", "#,##0", "Count of all orders in FactOrders, any status. Denominator for order-volume views only; lateness rates use Delivered Orders.");
UpsertMeasure("Delivered Orders", "01 Headline", "SUM ( FactOrders[IsDeliveredWithDate] )", "#,##0", "Orders with a recorded delivery date. Base population for Late % and delivery-time measures.");
UpsertMeasure("Non-Delivered Orders", "01 Headline", "[All Orders] - SUM ( FactOrders[IsDeliveredStatus] )", "#,##0", "All orders minus orders whose status is delivered. Includes cancelled, shipped and other non-delivered statuses.");
UpsertMeasure("Late Orders", "01 Headline", "SUM ( FactOrders[IsLate] )", "#,##0", "Delivered orders whose actual delivery date is after the estimated delivery date.");
UpsertMeasure("On-Time Orders", "01 Headline", "[Delivered Orders] - [Late Orders]", "#,##0", "Delivered orders minus Late Orders; delivered on or before the estimated delivery date.");
UpsertMeasure("Late %", "01 Headline", "DIVIDE ( [Late Orders], [Delivered Orders] )", "0.00%", "Late Orders divided by Delivered Orders. Share of delivered orders that arrived after the promised date.");
UpsertMeasure("On-Time %", "01 Headline", "DIVIDE ( [On-Time Orders], [Delivered Orders] )", "0.00%", "On-Time Orders divided by Delivered Orders. Complement of Late %.");
UpsertMeasure("Median Delivery Days", "02 Delivery Time", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[DeliveryDays] )", "0.00", "Median days from purchase to actual delivery, delivered orders only.");
UpsertMeasure("P90 Delivery Days", "02 Delivery Time", "PERCENTILEX.INC ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[DeliveryDays], 0.90 )", "0.00", "90th percentile of purchase-to-delivery days, delivered orders only; 10% of deliveries took longer.");
UpsertMeasure("Mean Delivery Days", "02 Delivery Time", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[DeliveryDays] )", "0.00", "Average purchase-to-delivery days, delivered orders only. Sensitive to long-tail outliers; compare with the median.");
UpsertMeasure("Median Delay Days (Late Only)", "02 Delivery Time", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsLate] = 1 ), FactOrders[DelayDays] )", "0.0", "Median days beyond the estimated delivery date, late orders only.");
UpsertMeasure("P90 Delay Days (Late Only)", "02 Delivery Time", "PERCENTILEX.INC ( FILTER ( FactOrders, FactOrders[IsLate] = 1 ), FactOrders[DelayDays], 0.90 )", "0.0", "90th percentile of days beyond the estimated delivery date, late orders only.");
UpsertMeasure("Median Approval Days", "03 Stages", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[ApprovalDays] )", "0.00", "Median days from purchase to payment approval, delivered orders only.");
UpsertMeasure("Median Handling Days", "03 Stages", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[HandlingDays] )", "0.00", "Median seller handling days (approval to carrier handover), delivered orders only.");
UpsertMeasure("Median Transit Days", "03 Stages", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[TransitDays] )", "0.00", "Median carrier transit days (handover to delivery), delivered orders only.");
UpsertMeasure("Mean Handling Days", "03 Stages", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[HandlingDays] )", "0.00", "Average seller handling days, delivered orders only.");
UpsertMeasure("Mean Transit Days", "03 Stages", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[TransitDays] )", "0.00", "Average carrier transit days, delivered orders only.");
UpsertMeasure("Median Handling Days (Late)", "03 Stages", "CALCULATE ( [Median Handling Days], FactOrders[IsLate] = 1 )", "0.00", "Median seller handling days for late orders only.");
UpsertMeasure("Median Handling Days (On-Time)", "03 Stages", "CALCULATE ( [Median Handling Days], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 )", "0.00", "Median seller handling days for on-time delivered orders only.");
UpsertMeasure("Median Transit Days (Late)", "03 Stages", "CALCULATE ( [Median Transit Days], FactOrders[IsLate] = 1 )", "0.00", "Median carrier transit days for late orders only.");
UpsertMeasure("Median Transit Days (On-Time)", "03 Stages", "CALCULATE ( [Median Transit Days], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 )", "0.00", "Median carrier transit days for on-time delivered orders only.");
UpsertMeasure("Median Promise Days", "04 Promise", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[PromiseDays] )", "0.00", "Median promised delivery window in days (purchase to estimated delivery), delivered orders only.");
UpsertMeasure("Median Buffer Days", "04 Promise", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[BufferDays] )", "0.0", "Median buffer in days between estimated and actual delivery; positive means delivered early, delivered orders only.");
UpsertMeasure("Buffer P10 Days", "04 Promise", "PERCENTILEX.INC ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[BufferDays], 0.10 )", "0.0", "10th percentile of buffer days; the tightest decile of promises, delivered orders only.");
UpsertMeasure("Promise Minus Typical Actual Days", "04 Promise", "[Median Promise Days] - [Median Delivery Days]", "0.00", "Median Promise Days minus Median Delivery Days. Positive means the typical promise is longer than the typical actual delivery.");
UpsertMeasure("Same-State Late %", "05 Routes", "CALCULATE ( [Late %], DimRoute[SameState] = TRUE () )", "0.00%", "Late % for routes where seller and customer are in the same state.");
UpsertMeasure("Cross-State Late %", "05 Routes", "CALCULATE ( [Late %], DimRoute[SameState] = FALSE () )", "0.00%", "Late % for routes where seller and customer are in different states.");
UpsertMeasure("Excess Late Orders vs Overall", "05 Routes", "[Late Orders] - [Delivered Orders] * CALCULATE ( [Late %], ALL ( DimRoute ) )", "#,##0.0", "Late Orders minus the late orders expected if this route slice had the overall Late % across all routes. Positive means worse than average.");
UpsertMeasure("Seller Delivered Orders (Pairs)", "06 Sellers", "SUM ( FactOrderSeller[IsDeliveredWithDate] )", "#,##0", "Delivered order-seller pairs in FactOrderSeller. One order with two sellers counts twice; use for seller views, not order totals.");
UpsertMeasure("Seller Late Orders (Pairs)", "06 Sellers", "SUM ( FactOrderSeller[IsLate] )", "#,##0", "Late delivered order-seller pairs. One late order with two sellers counts twice.");
UpsertMeasure("Seller Late % (Pairs)", "06 Sellers", "DIVIDE ( [Seller Late Orders (Pairs)], [Seller Delivered Orders (Pairs)] )", "0.00%", "Seller Late Orders (Pairs) divided by Seller Delivered Orders (Pairs).");
UpsertMeasure("Share of All Late Orders %", "06 Sellers", "DIVIDE ( [Seller Late Orders (Pairs)], CALCULATE ( [Seller Late Orders (Pairs)], ALL ( DimSeller ) ) )", "0.00%", "This seller slice's late order-seller pairs divided by late pairs across all sellers.");
UpsertMeasure("Items (Delivered Orders)", "07 Categories & Freight", "SUM ( FactOrderItems[IsDeliveredItem] )", "#,##0", "Count of items belonging to delivered orders, from FactOrderItems.");
UpsertMeasure("Late Item %", "07 Categories & Freight", "DIVIDE ( SUM ( FactOrderItems[IsLateItem] ), [Items (Delivered Orders)] )", "0.00%", "Items in late orders divided by items in delivered orders.");
UpsertMeasure("Total Freight BRL (Delivered)", "07 Categories & Freight", "CALCULATE ( SUM ( FactOrders[OrderFreightBRL] ), FactOrders[IsDeliveredWithDate] = 1 )", "#,##0.00", "Total freight charged on delivered orders, in Brazilian reais (BRL).");
UpsertMeasure("Mean Freight per Delivered Order BRL", "07 Categories & Freight", "DIVIDE ( [Total Freight BRL (Delivered)], [Delivered Orders] )", "#,##0.00", "Total Freight BRL (Delivered) divided by Delivered Orders, in BRL.");
UpsertMeasure("Freight Share of Order Value %", "07 Categories & Freight", "DIVIDE ( [Total Freight BRL (Delivered)], CALCULATE ( SUM ( FactOrders[OrderPriceBRL] ), FactOrders[IsDeliveredWithDate] = 1 ) + [Total Freight BRL (Delivered)] )", "0.00%", "Freight divided by item price plus freight, delivered orders only. Share of what the customer paid that was shipping.");
UpsertMeasure("Reviewed Delivered Orders", "08 Reviews", "SUM ( FactOrders[IsReviewed] )", "#,##0", "Delivered orders that have a customer review score.");
UpsertMeasure("Review Coverage %", "08 Reviews", "DIVIDE ( [Reviewed Delivered Orders], [Delivered Orders] )", "0.00%", "Reviewed Delivered Orders divided by Delivered Orders.");
UpsertMeasure("Avg Review Score", "08 Reviews", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsReviewed] = 1 ), FactOrders[ReviewScore] )", "0.00", "Average review score (1 to 5 stars) across reviewed delivered orders.");
UpsertMeasure("Avg Review Score (Late)", "08 Reviews", "CALCULATE ( [Avg Review Score], FactOrders[IsLate] = 1 )", "0.00", "Average review score for late orders that were reviewed.");
UpsertMeasure("Avg Review Score (On-Time)", "08 Reviews", "CALCULATE ( [Avg Review Score], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 )", "0.00", "Average review score for on-time delivered orders that were reviewed.");
UpsertMeasure("1-Star % (Late)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsOneStar] ), FactOrders[IsLate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 1 ) )", "0.00%", "Share of reviewed late orders rated 1 star.");
UpsertMeasure("1-Star % (On-Time)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsOneStar] ), FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ) )", "0.00%", "Share of reviewed on-time delivered orders rated 1 star.");
UpsertMeasure("5-Star % (Late)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsFiveStar] ), FactOrders[IsLate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 1 ) )", "0.00%", "Share of reviewed late orders rated 5 stars.");
UpsertMeasure("5-Star % (On-Time)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsFiveStar] ), FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ) )", "0.00%", "Share of reviewed on-time delivered orders rated 5 stars.");

Info("Upserted 46 measures on FactOrders. Verify against outputs/summary.md before publishing anything.");
