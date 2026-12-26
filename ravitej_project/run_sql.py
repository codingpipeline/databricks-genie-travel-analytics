"""Run SQL on the warehouse through the Databricks CLI.

python run_sql.py file.sql           run each statement in a file
python run_sql.py -q "SELECT 1"      run one statement
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

PROFILE = os.environ.get("DATABRICKS_PROFILE", "DEFAULT")


def _warehouse():
    if os.environ.get("RAVITEJ_WAREHOUSE_ID"):
        return os.environ["RAVITEJ_WAREHOUSE_ID"]
    r = subprocess.run(["databricks", "warehouses", "list", "--profile", PROFILE, "-o", "json"],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)[0]["id"]


WAREHOUSE = _warehouse()


def api(method, path, body=None):
    cmd = ["databricks", "api", method, path, "--profile", PROFILE]
    with tempfile.TemporaryDirectory() as tmp:
        if body:
            f = pathlib.Path(tmp) / "body.json"
            f.write_text(json.dumps(body), encoding="utf-8")
            cmd += ["--json", f"@{f}"]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout)


def run(sql):
    res = api("post", "/api/2.0/sql/statements",
              {"warehouse_id": WAREHOUSE, "statement": sql, "wait_timeout": "50s"})
    while res["status"]["state"] in ("PENDING", "RUNNING"):
        time.sleep(3)
        res = api("get", f"/api/2.0/sql/statements/{res['statement_id']}")
    if res["status"]["state"] != "SUCCEEDED":
        raise RuntimeError(f"{res['status'].get('error', {}).get('message')}\n--- {sql[:300]}")
    cols = [c["name"] for c in res.get("manifest", {}).get("schema", {}).get("columns", [])]
    return cols, res.get("result", {}).get("data_array", [])


def statements(text):
    """Split on ';' at line ends, leaving $$ ... $$ blocks whole."""
    out, buf, quoted = [], [], False
    for line in text.splitlines():
        if not quoted and line.strip().startswith("--"):
            continue
        buf.append(line)
        quoted ^= line.count("$$") % 2 == 1
        if not quoted and line.rstrip().endswith((";", "$$")) and not line.rstrip().endswith("AS $$"):
            out.append("\n".join(buf).strip().rstrip(";"))
            buf = []
    if "".join(buf).strip():
        out.append("\n".join(buf).strip())
    return [s for s in out if s]


if __name__ == "__main__":
    if sys.argv[1] == "-q":
        cols, rows = run(sys.argv[2])
        print(cols)
        for row in rows:
            print(row)
    else:
        for statement in statements(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")):
            run(statement)
            print("ok:", statement.splitlines()[0][:100])
