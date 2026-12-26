-- 1. every Bronze booking row is in Silver or in Quarantine
SELECT (SELECT count(*) FROM ravitej_travel.bronze.bookings) AS bronze_rows,
       (SELECT count(*) FROM ravitej_travel.silver.bookings) AS silver_rows,
       (SELECT count(*) FROM ravitej_travel.silver.quarantine_bookings) AS quarantine_rows;

-- 2. why rows were rejected
SELECT reject_reason, count(*) AS row_count FROM ravitej_travel.silver.quarantine_bookings GROUP BY 1 ORDER BY 1;

-- 3. Goa hotel cancellations last weekend
SELECT h.hotel_name, COUNT(*) AS cancels, SUM(c.refund_amount) AS refunds
FROM ravitej_travel.silver.cancellations c
JOIN ravitej_travel.silver.hotels h USING (hotel_id)
WHERE h.city = 'Goa' AND c.cancelled_on BETWEEN '2026-12-19' AND '2026-12-20'
GROUP BY h.hotel_name ORDER BY cancels DESC;

-- 4. the metric view
SELECT `Booking Type`, MEASURE(`Total Bookings`) AS bookings, MEASURE(`Revenue`) AS revenue_inr,
       ROUND(MEASURE(`Cancellation Rate`), 3) AS cancel_rate
FROM ravitej_travel.metrics.booking_metrics GROUP BY ALL ORDER BY 1;

-- 5. masking: emails and phones are hidden unless you are in ravitej_pii_readers
SELECT customer_id, email, phone FROM ravitej_travel.silver.customers ORDER BY customer_id LIMIT 3;
