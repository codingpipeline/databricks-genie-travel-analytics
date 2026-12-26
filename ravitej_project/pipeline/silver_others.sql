CREATE OR REFRESH MATERIALIZED VIEW customers (
  customer_id STRING COMMENT 'Customer key',
  full_name STRING,
  email STRING MASK ravitej_travel.governance.mask_email,
  phone STRING MASK ravitej_travel.governance.mask_phone,
  country STRING COMMENT 'ISO country code',
  signed_up_on DATE
)
WITH ROW FILTER ravitej_travel.governance.country_filter ON (country)
AS SELECT customer_id, full_name, email, phone, country, CAST(signed_up_on AS DATE) AS signed_up_on
FROM bronze.customers;

CREATE OR REFRESH MATERIALIZED VIEW hotels COMMENT 'Partner hotels' AS
SELECT hotel_id, hotel_name, city, CAST(star_rating AS INT) AS star_rating FROM bronze.hotels;

CREATE OR REFRESH MATERIALIZED VIEW flights COMMENT 'Partner flights' AS
SELECT flight_id, airline, origin, destination, concat(origin, ' - ', destination) AS route,
       CAST(base_fare_inr AS INT) AS base_fare_inr
FROM bronze.flights;

CREATE OR REFRESH MATERIALIZED VIEW room_rates AS
SELECT hotel_id, room_type, CAST(nightly_rate_inr AS INT) AS nightly_rate_inr FROM bronze.room_rates;

CREATE OR REFRESH MATERIALIZED VIEW payments AS
SELECT p.payment_id, p.booking_id, CAST(p.amount AS DECIMAL(12,2)) AS amount, p.currency, p.method,
       CAST(p.paid_on AS DATE) AS paid_on
FROM bronze.payments p JOIN bookings b ON b.booking_id = p.booking_id;

CREATE OR REFRESH MATERIALIZED VIEW cancellations
COMMENT 'Cancellations of trusted bookings. refund_amount is in INR. refund_days is null while a refund is pending.'
AS SELECT c.booking_id, b.booking_type, b.hotel_id, b.flight_id,
       CAST(c.cancelled_on AS DATE) AS cancelled_on, c.reason,
       CAST(c.refund_amount AS DECIMAL(12,2)) AS refund_amount,
       try_cast(c.refund_completed_on AS DATE) AS refund_completed_on,
       datediff(try_cast(c.refund_completed_on AS DATE), CAST(c.cancelled_on AS DATE)) AS refund_days
FROM bronze.cancellations c JOIN bookings b ON b.booking_id = c.booking_id;

CREATE OR REFRESH MATERIALIZED VIEW reviews AS
SELECT r.review_id, r.booking_id, CAST(r.rating AS INT) AS rating, CAST(r.reviewed_on AS DATE) AS reviewed_on
FROM bronze.reviews r JOIN bookings b ON b.booking_id = r.booking_id;

CREATE OR REFRESH MATERIALIZED VIEW support_tickets COMMENT 'Support tickets raised about cancelled bookings' AS
SELECT t.ticket_id, t.booking_id, CAST(t.opened_on AS DATE) AS opened_on, t.category, t.priority, t.status
FROM bronze.support_tickets t JOIN bookings b ON b.booking_id = t.booking_id;

CREATE OR REFRESH MATERIALIZED VIEW searches AS
SELECT search_id, customer_id, product, city, CAST(searched_on AS DATE) AS searched_on FROM bronze.searches;
