CREATE OR REPLACE VIEW ravitej_travel.metrics.booking_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: ravitej_travel.silver.bookings
comment: "Governed booking, revenue and cancellation metrics. Money is in INR."
joins:
  - name: dim_hotel
    source: ravitej_travel.silver.hotels
    on: source.hotel_id = dim_hotel.hotel_id
  - name: dim_flight
    source: ravitej_travel.silver.flights
    on: source.flight_id = dim_flight.flight_id
dimensions:
  - name: Booked On
    expr: booked_on
  - name: Booked Month
    expr: DATE_TRUNC('MONTH', booked_on)
  - name: Booking Type
    expr: booking_type
    comment: "flight or hotel"
  - name: Hotel Name
    expr: dim_hotel.hotel_name
  - name: Hotel City
    expr: dim_hotel.city
  - name: Route
    expr: dim_flight.route
  - name: Airline
    expr: dim_flight.airline
measures:
  - name: Total Bookings
    expr: COUNT(1)
    comment: "All bookings, confirmed and cancelled together"
  - name: Confirmed Bookings
    expr: COUNT(1) FILTER (WHERE status = 'confirmed')
  - name: Cancelled Bookings
    expr: COUNT(1) FILTER (WHERE status = 'cancelled')
  - name: Revenue
    expr: SUM(amount_inr) FILTER (WHERE status = 'confirmed')
    comment: "Confirmed bookings only"
    synonyms: ["sales", "earnings"]
  - name: Lost Revenue
    expr: SUM(amount_inr) FILTER (WHERE status = 'cancelled')
    comment: "Value of cancelled bookings"
  - name: Cancellation Rate
    expr: COUNT(1) FILTER (WHERE status = 'cancelled') * 1.0 / COUNT(1)
$$
