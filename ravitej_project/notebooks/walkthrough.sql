-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Ravitej travel: walkthrough
-- MAGIC Made-up flight and hotel booking data, from raw files to questions in plain English.
-- MAGIC Run after the pipeline `ravitej_travel_medallion` and `sql/metric_view.sql`.

-- COMMAND ----------

-- MAGIC %md ## 1. Every booking row is accounted for
-- MAGIC Silver rows plus quarantined rows must equal Bronze rows.

-- COMMAND ----------

SELECT (SELECT count(*) FROM ravitej_travel.bronze.bookings) AS bronze_rows,
       (SELECT count(*) FROM ravitej_travel.silver.bookings) AS silver_rows,
       (SELECT count(*) FROM ravitej_travel.silver.quarantine_bookings) AS quarantine_rows

-- COMMAND ----------

-- MAGIC %md ## 2. Why rows were rejected

-- COMMAND ----------

SELECT reject_reason, count(*) AS row_count
FROM ravitej_travel.silver.quarantine_bookings
GROUP BY reject_reason
ORDER BY row_count DESC

-- COMMAND ----------

-- MAGIC %md ## 3. Governed metrics

-- COMMAND ----------

SELECT `Booking Type`,
       MEASURE(`Confirmed Bookings`) AS confirmed,
       MEASURE(`Cancelled Bookings`) AS cancelled,
       MEASURE(`Revenue`) AS revenue_inr,
       MEASURE(`Cancellation Rate`) AS cancellation_rate
FROM ravitej_travel.metrics.booking_metrics
GROUP BY ALL

-- COMMAND ----------

-- MAGIC %md ## 4. Goa hotel cancellations, 19 to 20 December 2026

-- COMMAND ----------

SELECT h.hotel_name, COUNT(*) AS cancels, SUM(c.refund_amount) AS refunds
FROM ravitej_travel.silver.cancellations c
JOIN ravitej_travel.silver.hotels h USING (hotel_id)
WHERE h.city = 'Goa' AND c.cancelled_on BETWEEN '2026-12-19' AND '2026-12-20'
GROUP BY h.hotel_name
ORDER BY cancels DESC

-- COMMAND ----------

-- MAGIC %md ## 5. Personal data is masked
-- MAGIC Only members of `ravitej_pii_readers` see full email and phone.

-- COMMAND ----------

SELECT customer_id, full_name, email, phone, country
FROM ravitej_travel.silver.customers
ORDER BY customer_id
LIMIT 5
