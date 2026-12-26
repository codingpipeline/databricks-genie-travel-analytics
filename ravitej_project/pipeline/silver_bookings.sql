-- Every Bronze booking row gets one verdict, then goes to Silver or to Quarantine.
CREATE PRIVATE MATERIALIZED VIEW bookings_checked (
  CONSTRAINT booking_id_unique    EXPECT (reject_reason IS DISTINCT FROM 'duplicate_booking'),
  CONSTRAINT customer_exists      EXPECT (reject_reason IS DISTINCT FROM 'unknown_customer'),
  CONSTRAINT dates_in_order       EXPECT (reject_reason IS DISTINCT FROM 'bad_dates'),
  CONSTRAINT amount_positive      EXPECT (reject_reason IS DISTINCT FROM 'bad_amount'),
  CONSTRAINT currency_valid       EXPECT (reject_reason IS DISTINCT FROM 'bad_currency'),
  CONSTRAINT payment_matches      EXPECT (reject_reason IS DISTINCT FROM 'payment_mismatch')
) AS
WITH numbered AS (
  SELECT *, row_number() OVER (PARTITION BY booking_id ORDER BY loaded_at) AS copy_no FROM bronze.bookings
),
paid AS (
  SELECT booking_id, SUM(try_cast(amount AS DECIMAL(12,2))) AS paid_amount FROM bronze.payments GROUP BY booking_id
)
SELECT
  b.booking_id, b.customer_id, b.booking_type, b.hotel_id, b.flight_id,
  try_cast(b.booked_on AS DATE) AS booked_on,
  try_cast(b.check_in AS DATE) AS check_in,
  try_cast(b.check_out AS DATE) AS check_out,
  try_cast(b.amount AS DECIMAL(12,2)) AS amount,
  b.currency, b.status, b.loaded_at,
  CASE
    WHEN b.booking_id IS NULL OR b.copy_no > 1 THEN 'duplicate_booking'
    WHEN c.customer_id IS NULL THEN 'unknown_customer'
    WHEN b.booking_type = 'hotel' AND NOT coalesce(try_cast(b.check_out AS DATE) > try_cast(b.check_in AS DATE), FALSE) THEN 'bad_dates'
    WHEN NOT coalesce(try_cast(b.amount AS DECIMAL(12,2)) > 0, FALSE) THEN 'bad_amount'
    WHEN NOT coalesce(b.currency IN ('INR', 'USD', 'EUR'), FALSE) THEN 'bad_currency'
    WHEN NOT coalesce(p.paid_amount = try_cast(b.amount AS DECIMAL(12,2)), FALSE) THEN 'payment_mismatch'
  END AS reject_reason
FROM numbered b
LEFT JOIN bronze.customers c ON c.customer_id = b.customer_id
LEFT JOIN paid p ON p.booking_id = b.booking_id;

CREATE OR REFRESH MATERIALIZED VIEW bookings
COMMENT 'Trusted bookings, one row per booking. amount_inr is converted at fixed demo rates (USD 85, EUR 92).'
AS SELECT
  booking_id, customer_id, booking_type, hotel_id, flight_id, booked_on, check_in, check_out, amount, currency,
  CAST(amount * CASE currency WHEN 'USD' THEN 85 WHEN 'EUR' THEN 92 ELSE 1 END AS DECIMAL(14,2)) AS amount_inr,
  status
FROM bookings_checked WHERE reject_reason IS NULL;

CREATE OR REFRESH MATERIALIZED VIEW quarantine_bookings
COMMENT 'Booking rows that failed a quality check, with the reason and load time'
AS SELECT * FROM bookings_checked WHERE reject_reason IS NOT NULL;
