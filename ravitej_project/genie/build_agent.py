"""Creates (or updates) the Ravitej Travel Analyst Genie Agent and runs its benchmarks.

python build_agent.py          create/update the agent
python build_agent.py --eval   also run the 10 benchmark questions
"""
import json
import pathlib
import sys
import time
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from run_sql import WAREHOUSE, api, run  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ID_FILE = HERE / ".space_id"
S = "ravitej_travel.silver"
MV = "ravitej_travel.metrics.booking_metrics"


def uid(text):
    return uuid.uuid5(uuid.NAMESPACE_URL, "ravitej/" + text).hex


def items(pairs, key):
    return sorted(({"id": uid(key + q), "question": [q], **extra} for q, extra in pairs), key=lambda x: x["id"])


INSTRUCTIONS = [
    "Ravitej is a made-up online flight and hotel booking company. All money is in INR.\n",
    f"For bookings, revenue, lost revenue and cancellation rate use the metric view {MV} with MEASURE().\n",
    "Total Bookings includes cancelled ones. For confirmed bookings use the measure Confirmed Bookings.\n",
    "Revenue counts confirmed bookings only. Use bookings.amount_inr, never bookings.amount, when adding money.\n",
    "For cancellations, refunds and refund delay use silver.cancellations. A refund is pending when refund_completed_on is null.\n",
    "Cancellation dates use cancellations.cancelled_on, not the booking date.\n",
    "refund_amount is the amount due. It has been paid only when refund_completed_on is not null. "
    "When asked how much was refunded, show paid and pending amounts separately.\n",
    "'Last weekend' means the most recent Saturday and Sunday before today.\n",
    "'Partner' means a hotel (hotels.hotel_name) or an airline (flights.airline).\n",
]

EXAMPLES = [
    ("Which hotels in a city had the most cancellations between two dates?",
     f"SELECT h.hotel_name, COUNT(*) AS cancels, SUM(c.refund_amount) AS refunds FROM {S}.cancellations c "
     f"JOIN {S}.hotels h ON c.hotel_id = h.hotel_id WHERE h.city = 'Goa' "
     "AND c.cancelled_on BETWEEN '2026-12-19' AND '2026-12-20' GROUP BY h.hotel_name ORDER BY cancels DESC"),
    ("What is the revenue by booking type?",
     f"SELECT `Booking Type`, MEASURE(`Revenue`) AS revenue FROM {MV} GROUP BY ALL ORDER BY revenue DESC"),
]

BENCHMARKS = [
    ("How many confirmed and cancelled bookings do we have?",
     f"SELECT status, COUNT(*) AS bookings FROM {S}.bookings GROUP BY status ORDER BY status"),
    ("What is the total confirmed revenue in INR?",
     f"SELECT SUM(amount_inr) AS revenue FROM {S}.bookings WHERE status = 'confirmed'"),
    ("What is the cancellation rate for hotel and flight bookings?",
     f"SELECT booking_type, COUNT(*) FILTER (WHERE status = 'cancelled') / COUNT(*) AS cancel_rate FROM {S}.bookings GROUP BY booking_type"),
    ("Which 3 Goa hotels had the most cancellations between 19 and 20 December 2026?",
     f"SELECT h.hotel_name, COUNT(*) AS cancels FROM {S}.cancellations c JOIN {S}.hotels h ON c.hotel_id = h.hotel_id "
     "WHERE h.city = 'Goa' AND c.cancelled_on BETWEEN '2026-12-19' AND '2026-12-20' GROUP BY h.hotel_name ORDER BY cancels DESC LIMIT 3"),
    ("What are the top 5 routes by confirmed revenue?",
     f"SELECT f.route, SUM(b.amount_inr) AS revenue FROM {S}.bookings b JOIN {S}.flights f ON b.flight_id = f.flight_id "
     "WHERE b.status = 'confirmed' GROUP BY f.route ORDER BY revenue DESC LIMIT 5"),
    ("Which airline has the most cancelled bookings?",
     f"SELECT f.airline, COUNT(*) AS cancels FROM {S}.cancellations c JOIN {S}.flights f ON c.flight_id = f.flight_id "
     "GROUP BY f.airline ORDER BY cancels DESC LIMIT 1"),
    ("What is the average number of days taken to complete a refund?",
     f"SELECT AVG(refund_days) AS avg_refund_days FROM {S}.cancellations WHERE refund_days IS NOT NULL"),
    ("How many refunds are still pending and what is their total amount?",
     f"SELECT COUNT(*) AS pending, SUM(refund_amount) AS amount FROM {S}.cancellations WHERE refund_completed_on IS NULL"),
    ("How many open support tickets are there in each category?",
     f"SELECT category, COUNT(*) AS tickets FROM {S}.support_tickets WHERE status = 'open' GROUP BY category ORDER BY tickets DESC"),
    ("How many booking rows were quarantined for each reason?",
     f"SELECT reject_reason, COUNT(*) AS row_count FROM {S}.quarantine_bookings GROUP BY reject_reason ORDER BY row_count DESC"),
]


def space():
    tables = [{"identifier": f"{S}.{t}"} for t in
              ("bookings", "cancellations", "flights", "hotels", "quarantine_bookings", "reviews", "support_tickets")]
    for t in tables:
        if t["identifier"].endswith("hotels"):
            t["column_configs"] = [{"column_name": c, "enable_format_assistance": True, "enable_entity_matching": True}
                                   for c in ("city", "hotel_name")]
    return {
        "version": 2,
        "config": {"sample_questions": items(
            [(q, {}) for q in ("Which Goa hotels had the most cancellations last weekend?",
                               "Which routes lost the most revenue to cancellations?",
                               "Which partners cancel most?",
                               "Why are refunds delayed?")], "sample")},
        "data_sources": {"tables": tables, "metric_views": [{"identifier": MV}]},
        "instructions": {
            "text_instructions": [{"id": uid("text"), "content": INSTRUCTIONS}],
            "example_question_sqls": items([(q, {"sql": [s]}) for q, s in EXAMPLES], "example"),
        },
        "benchmarks": {"questions": items(
            [(q, {"answer": [{"format": "SQL", "content": [s]}]}) for q, s in BENCHMARKS], "bench")},
    }


def main():
    for question, sql in EXAMPLES + BENCHMARKS:  # never ship SQL that does not run
        run(sql)
    body = {"title": "Ravitej Travel Analyst",
            "description": "Ask about flight and hotel bookings, cancellations, refunds and data quality. Demo data.",
            "warehouse_id": WAREHOUSE, "serialized_space": json.dumps(space())}
    if ID_FILE.exists():
        space_id = ID_FILE.read_text().strip()
        api("patch", f"/api/2.0/genie/spaces/{space_id}", body)
    else:
        space_id = api("post", "/api/2.0/genie/spaces", body)["space_id"]
        ID_FILE.write_text(space_id)
    print("space", space_id)

    if "--eval" in sys.argv:
        base = f"/api/2.0/genie/spaces/{space_id}/eval-runs"
        started = api("post", base, {})
        run_id = started.get("eval_run_id") or started["id"]
        while True:
            state = api("get", f"{base}/{run_id}")
            if state["eval_run_status"] in ("DONE", "EVALUATION_CANCELLED", "EVALUATION_TIMEOUT", "EVALUATION_FAILED"):
                break
            time.sleep(20)
        (HERE / "last_eval.json").write_text(json.dumps(state, indent=2))
        print(json.dumps(state, indent=2))
        print(json.dumps(api("get", f"{base}/{run_id}/results"), indent=2)[:6000])


if __name__ == "__main__":
    main()
