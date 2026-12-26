"""Writes the 10 made-up Ravitej source files into ./data (stdlib only, seeded)."""
import csv
import json
import pathlib
import random
from collections import Counter
from datetime import date, timedelta

random.seed(42)
OUT = pathlib.Path(__file__).resolve().parent / "data"
TODAY = date(2026, 12, 26)
START = TODAY - timedelta(days=180)
WEEKEND = (date(2026, 12, 19), date(2026, 12, 20))
RATES = {"INR": 1.0, "USD": 85.0, "EUR": 92.0}
CITIES = ["Goa", "Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Jaipur", "Kochi", "Chennai"]
FIRST = ["Aarav", "Diya", "Kabir", "Meera", "Rohan", "Isha", "Vivaan", "Anaya", "Arjun", "Sara"]
LAST = ["Sharma", "Reddy", "Iyer", "Khan", "Das", "Patel", "Nair", "Singh", "Rao", "Bose"]


def day(a=START, b=TODAY - timedelta(days=1)):
    return a + timedelta(days=random.randint(0, (b - a).days))


def save(name, rows):
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{name:16s}{len(rows):>7d}")


customers = [{"customer_id": f"C{i:05d}", "full_name": f"{random.choice(FIRST)} {random.choice(LAST)}",
              "email": f"user{i}@example.com", "phone": f"+91-90000-{i:05d}",
              "country": random.choices(["IN", "US", "DE", "AE"], [80, 9, 6, 5])[0],
              "signed_up_on": day(date(2024, 1, 1))} for i in range(1, 3001)]

goa_names = ["Palm Tide Resort", "Casa Marigold", "Blue Heron Stay", "Coral Lantern Inn", "Saffron Sands"]
hotels = []
for city in CITIES:
    for j in range(5):
        name = goa_names[j] if city == "Goa" else f"{city} {['Grand', 'Court', 'Residency', 'Suites', 'House'][j]}"
        hotels.append({"hotel_id": f"H{len(hotels) + 1:03d}", "hotel_name": name, "city": city,
                       "star_rating": random.randint(3, 5)})

flights = []
for i in range(1, 121):
    origin, dest = random.sample(CITIES, 2)
    flights.append({"flight_id": f"F{i:04d}", "airline": random.choice(["SkyKite", "IndigoLeaf Air", "Monsoon Jet"]),
                    "origin": origin, "destination": dest, "base_fare_inr": random.randrange(2500, 11000, 100)})

room_rates = [{"hotel_id": h["hotel_id"], "room_type": t, "nightly_rate_inr": h["star_rating"] * base}
              for h in hotels for t, base in (("standard", 900), ("deluxe", 1400), ("suite", 2300))]

bookings, payments, cancellations = [], [], []


def add_booking(hotel=None, flight=None, booked=None, cancelled_on=None):
    n = len(bookings) + 1
    booked = booked or day()
    currency = random.choices(["INR", "USD", "EUR"], [88, 8, 4])[0]
    if hotel:
        check_in = booked + timedelta(days=random.randint(1, 40))
        nights = random.randint(1, 5)
        check_out, inr = check_in + timedelta(days=nights), hotel["star_rating"] * 1200 * nights
    else:
        check_in, check_out = booked + timedelta(days=random.randint(1, 60)), ""
        inr = flight["base_fare_inr"] * random.randint(1, 3)
    amount = round(inr / RATES[currency], 2)
    row = {"booking_id": f"B{n:06d}", "customer_id": random.choice(customers)["customer_id"],
           "booking_type": "hotel" if hotel else "flight", "hotel_id": hotel["hotel_id"] if hotel else "",
           "flight_id": flight["flight_id"] if flight else "", "booked_on": booked, "check_in": check_in,
           "check_out": check_out, "amount": amount, "currency": currency,
           "status": "cancelled" if cancelled_on else "confirmed"}
    bookings.append(row)
    payments.append({"payment_id": f"P{n:06d}", "booking_id": row["booking_id"], "amount": amount,
                     "currency": currency, "method": random.choice(["upi", "card", "netbanking"]), "paid_on": booked})
    if cancelled_on:
        done = cancelled_on + timedelta(days=random.choice([2, 3, 4, 5, 7, 12, 18]))
        cancellations.append({"booking_id": row["booking_id"], "cancelled_on": cancelled_on,
                              "reason": random.choice(["change of plans", "price", "partner cancelled", "weather"]),
                              "refund_amount": round(inr * random.choice([1, 0.8, 0.5]), 2),
                              "refund_completed_on": done if done < TODAY else ""})


for _ in range(20000):
    hotel = random.choice(hotels) if random.random() < 0.5 else None
    flight = None if hotel else random.choice(flights)
    booked = day()
    cancelled_on = None
    if random.random() < 0.09:
        cancelled_on = min(booked + timedelta(days=random.randint(0, 10)), TODAY - timedelta(days=1))
        # the Goa weekend story below is planted exactly, so keep random noise out of it
        if hotel and hotel["city"] == "Goa" and cancelled_on in WEEKEND:
            cancelled_on = None
    add_booking(hotel, flight, booked, cancelled_on)

planted_from = len(bookings)
for name, count in (("Palm Tide Resort", 14), ("Casa Marigold", 9), ("Blue Heron Stay", 6), ("Saffron Sands", 2)):
    hotel = next(h for h in hotels if h["hotel_name"] == name)
    for _ in range(count):
        when = random.choice(WEEKEND)
        add_booking(hotel=hotel, booked=when - timedelta(days=random.randint(1, 20)), cancelled_on=when)

# planted data-quality problems, each row gets exactly one
bad = random.sample(range(planted_from), 500)
for k, i in enumerate(bad):
    b, p, kind = bookings[i], payments[i], k % 5
    if kind == 0:
        b["customer_id"] = "C99999"
    elif kind == 1 and b["booking_type"] == "hotel":
        b["check_out"] = b["check_in"] - timedelta(days=1)
    elif kind == 2:
        b["amount"] = p["amount"] = -abs(b["amount"])
    elif kind == 3:
        b["currency"] = p["currency"] = "RS?"
    else:
        p["amount"] = round(b["amount"] + 500, 2)
duplicates = [dict(bookings[i]) for i in random.sample([i for i in range(planted_from) if i not in set(bad)], 120)]

reviews = [{"review_id": f"R{i:05d}", "booking_id": b["booking_id"],
            "rating": random.choices([1, 2, 3, 4, 5], [5, 8, 17, 35, 35])[0], "reviewed_on": day()}
           for i, b in enumerate(random.sample(bookings, 4000), 1)]
tickets = []
for i, c in enumerate(random.sample(cancellations, 700), 1):
    opened = min(c["cancelled_on"] + timedelta(days=random.randint(0, 8)), TODAY - timedelta(days=1))
    tickets.append({"ticket_id": f"T{i:05d}", "booking_id": c["booking_id"], "opened_on": opened,
                    "category": random.choices(["refund delayed", "wrong charge", "cancellation help"], [6, 2, 3])[0],
                    "priority": random.choice(["low", "medium", "high"]),
                    "status": random.choice(["open", "resolved", "resolved"])})

for name, rows in (("customers", customers), ("hotels", hotels), ("flights", flights), ("room_rates", room_rates),
                   ("bookings", bookings + duplicates), ("payments", payments), ("cancellations", cancellations),
                   ("reviews", reviews), ("support_tickets", tickets)):
    save(name, rows)

folder = OUT / "searches"
folder.mkdir(parents=True, exist_ok=True)
with open(folder / "searches.json", "w", encoding="utf-8") as f:
    for i in range(1, 30001):
        f.write(json.dumps({"search_id": f"S{i:06d}", "customer_id": random.choice(customers)["customer_id"],
                            "product": random.choice(["flight", "hotel"]), "city": random.choice(CITIES),
                            "searched_on": str(day())}) + "\n")
print(f"{'searches':16s}{30000:>7d}")
print("planted:", dict(Counter(k % 5 for k in range(len(bad)))), "duplicates:", len(duplicates))
