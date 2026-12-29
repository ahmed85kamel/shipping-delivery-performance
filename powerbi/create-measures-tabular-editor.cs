// Shipping & Delivery Performance (Olist real data) — Tabular Editor C# script
// Creates/updates the measures listed in dax-measures.csv on table FactOrders.
// HOW TO USE: open the .pbix in Power BI Desktop, open Tabular Editor
// (External Tools), paste this script into Advanced Scripting, run it,
// then save the model back to Power BI Desktop and refresh.
// STATUS: this script was NOT executed in Power BI / Tabular Editor as part
// of this project session, and no .pbix file was built. Review before use.
// Source data: Brazilian E-Commerce Public Dataset by Olist, CC BY-NC-SA 4.0.

var table = Model.Tables["FactOrders"];

void UpsertMeasure(string name, string folder, string dax, string format)
{
    var measure = table.Measures.FirstOrDefault(m => m.Name == name);
    if (measure == null) measure = table.AddMeasure(name);
    measure.Expression = dax;
    measure.DisplayFolder = folder;
    measure.FormatString = format;
}

UpsertMeasure("All Orders", "01 Headline", "COUNTROWS ( FactOrders )", "#,##0");
UpsertMeasure("Delivered Orders", "01 Headline", "SUM ( FactOrders[IsDeliveredWithDate] )", "#,##0");
UpsertMeasure("Non-Delivered Orders", "01 Headline", "[All Orders] - SUM ( FactOrders[IsDeliveredStatus] )", "#,##0");
UpsertMeasure("Late Orders", "01 Headline", "SUM ( FactOrders[IsLate] )", "#,##0");
UpsertMeasure("On-Time Orders", "01 Headline", "[Delivered Orders] - [Late Orders]", "#,##0");
UpsertMeasure("Late %", "01 Headline", "DIVIDE ( [Late Orders], [Delivered Orders] )", "0.00%");
UpsertMeasure("On-Time %", "01 Headline", "DIVIDE ( [On-Time Orders], [Delivered Orders] )", "0.00%");
UpsertMeasure("Median Delivery Days", "02 Delivery Time", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[DeliveryDays] )", "0.00");
UpsertMeasure("P90 Delivery Days", "02 Delivery Time", "PERCENTILEX.INC ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[DeliveryDays], 0.90 )", "0.00");
UpsertMeasure("Mean Delivery Days", "02 Delivery Time", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[DeliveryDays] )", "0.00");
UpsertMeasure("Median Delay Days (Late Only)", "02 Delivery Time", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsLate] = 1 ), FactOrders[DelayDays] )", "0.0");
UpsertMeasure("P90 Delay Days (Late Only)", "02 Delivery Time", "PERCENTILEX.INC ( FILTER ( FactOrders, FactOrders[IsLate] = 1 ), FactOrders[DelayDays], 0.90 )", "0.0");
UpsertMeasure("Median Approval Days", "03 Stages", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[ApprovalDays] )", "0.00");
UpsertMeasure("Median Handling Days", "03 Stages", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[HandlingDays] )", "0.00");
UpsertMeasure("Median Transit Days", "03 Stages", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[TransitDays] )", "0.00");
UpsertMeasure("Mean Handling Days", "03 Stages", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[HandlingDays] )", "0.00");
UpsertMeasure("Mean Transit Days", "03 Stages", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[TransitDays] )", "0.00");
UpsertMeasure("Median Handling Days (Late)", "03 Stages", "CALCULATE ( [Median Handling Days], FactOrders[IsLate] = 1 )", "0.00");
UpsertMeasure("Median Handling Days (On-Time)", "03 Stages", "CALCULATE ( [Median Handling Days], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 )", "0.00");
UpsertMeasure("Median Transit Days (Late)", "03 Stages", "CALCULATE ( [Median Transit Days], FactOrders[IsLate] = 1 )", "0.00");
UpsertMeasure("Median Transit Days (On-Time)", "03 Stages", "CALCULATE ( [Median Transit Days], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 )", "0.00");
UpsertMeasure("Median Promise Days", "04 Promise", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[PromiseDays] )", "0.00");
UpsertMeasure("Median Buffer Days", "04 Promise", "MEDIANX ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[BufferDays] )", "0.0");
UpsertMeasure("Buffer P10 Days", "04 Promise", "PERCENTILEX.INC ( FILTER ( FactOrders, FactOrders[IsDeliveredWithDate] = 1 ), FactOrders[BufferDays], 0.10 )", "0.0");
UpsertMeasure("Promise Minus Typical Actual Days", "04 Promise", "[Median Promise Days] - [Median Delivery Days]", "0.00");
UpsertMeasure("Same-State Late %", "05 Routes", "CALCULATE ( [Late %], DimRoute[SameState] = TRUE () )", "0.00%");
UpsertMeasure("Cross-State Late %", "05 Routes", "CALCULATE ( [Late %], DimRoute[SameState] = FALSE () )", "0.00%");
UpsertMeasure("Excess Late Orders vs Overall", "05 Routes", "[Late Orders] - [Delivered Orders] * CALCULATE ( [Late %], ALL ( DimRoute ) )", "#,##0.0");
UpsertMeasure("Seller Delivered Orders (Pairs)", "06 Sellers", "SUM ( FactOrderSeller[IsDeliveredWithDate] )", "#,##0");
UpsertMeasure("Seller Late Orders (Pairs)", "06 Sellers", "SUM ( FactOrderSeller[IsLate] )", "#,##0");
UpsertMeasure("Seller Late % (Pairs)", "06 Sellers", "DIVIDE ( [Seller Late Orders (Pairs)], [Seller Delivered Orders (Pairs)] )", "0.00%");
UpsertMeasure("Share of All Late Orders %", "06 Sellers", "DIVIDE ( [Seller Late Orders (Pairs)], CALCULATE ( [Seller Late Orders (Pairs)], ALL ( DimSeller ) ) )", "0.00%");
UpsertMeasure("Items (Delivered Orders)", "07 Categories & Freight", "SUM ( FactOrderItems[IsDeliveredItem] )", "#,##0");
UpsertMeasure("Late Item %", "07 Categories & Freight", "DIVIDE ( SUM ( FactOrderItems[IsLateItem] ), [Items (Delivered Orders)] )", "0.00%");
UpsertMeasure("Total Freight BRL (Delivered)", "07 Categories & Freight", "CALCULATE ( SUM ( FactOrders[OrderFreightBRL] ), FactOrders[IsDeliveredWithDate] = 1 )", "#,##0.00");
UpsertMeasure("Mean Freight per Delivered Order BRL", "07 Categories & Freight", "DIVIDE ( [Total Freight BRL (Delivered)], [Delivered Orders] )", "#,##0.00");
UpsertMeasure("Freight Share of Order Value %", "07 Categories & Freight", "DIVIDE ( [Total Freight BRL (Delivered)], CALCULATE ( SUM ( FactOrders[OrderPriceBRL] ), FactOrders[IsDeliveredWithDate] = 1 ) + [Total Freight BRL (Delivered)] )", "0.00%");
UpsertMeasure("Reviewed Delivered Orders", "08 Reviews", "SUM ( FactOrders[IsReviewed] )", "#,##0");
UpsertMeasure("Review Coverage %", "08 Reviews", "DIVIDE ( [Reviewed Delivered Orders], [Delivered Orders] )", "0.00%");
UpsertMeasure("Avg Review Score", "08 Reviews", "AVERAGEX ( FILTER ( FactOrders, FactOrders[IsReviewed] = 1 ), FactOrders[ReviewScore] )", "0.00");
UpsertMeasure("Avg Review Score (Late)", "08 Reviews", "CALCULATE ( [Avg Review Score], FactOrders[IsLate] = 1 )", "0.00");
UpsertMeasure("Avg Review Score (On-Time)", "08 Reviews", "CALCULATE ( [Avg Review Score], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 )", "0.00");
UpsertMeasure("1-Star % (Late)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsOneStar] ), FactOrders[IsLate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 1 ) )", "0.00%");
UpsertMeasure("1-Star % (On-Time)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsOneStar] ), FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ) )", "0.00%");
UpsertMeasure("5-Star % (Late)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsFiveStar] ), FactOrders[IsLate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 1 ) )", "0.00%");
UpsertMeasure("5-Star % (On-Time)", "08 Reviews", "DIVIDE ( CALCULATE ( SUM ( FactOrders[IsFiveStar] ), FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ), CALCULATE ( [Reviewed Delivered Orders], FactOrders[IsLate] = 0, FactOrders[IsDeliveredWithDate] = 1 ) )", "0.00%");

Info("Upserted 46 measures on FactOrders. Verify against outputs/summary.md before publishing anything.");
