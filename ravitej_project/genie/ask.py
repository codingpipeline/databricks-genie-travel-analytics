"""Asks the Genie Agent the demo questions in one conversation and saves the real answers to answers.json."""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from run_sql import api  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
QUESTIONS = [
    "Which Goa hotels had the most cancellations last weekend?",
    "How much of their refund money is paid and how much is still pending?",
    "What are the top 5 flight routes by confirmed revenue?",
    "How many booking rows were quarantined for each reason?",
]


def main():
    base = f"/api/2.0/genie/spaces/{(HERE / '.space_id').read_text().strip()}"
    conversation, answers = None, []
    for question in QUESTIONS:
        began = time.time()
        if conversation:
            message = api("post", f"{base}/conversations/{conversation}/messages", {"content": question})["message_id"]
        else:
            start = api("post", f"{base}/start-conversation", {"content": question})
            conversation, message = start["conversation_id"], start["message_id"]
        url = f"{base}/conversations/{conversation}/messages/{message}"
        while (m := api("get", url))["status"] not in ("COMPLETED", "FAILED", "CANCELLED"):
            time.sleep(3)
        answer = {"question": question, "status": m["status"], "seconds": round(time.time() - began, 1),
                  "sql": "", "columns": [], "rows": [], "text": ""}
        for a in m.get("attachments", []):
            if "query" in a:
                result = api("get", f"{url}/attachments/{a['attachment_id']}/query-result")["statement_response"]
                answer["sql"] = a["query"]["query"]
                answer["columns"] = [c["name"] for c in result["manifest"]["schema"]["columns"]]
                answer["rows"] = result["result"].get("data_array", [])
            elif "text" in a:
                answer["text"] += a["text"]["content"]
        answers.append(answer)
        print(json.dumps(answer, indent=1))
    (HERE / "answers.json").write_text(json.dumps(answers, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
