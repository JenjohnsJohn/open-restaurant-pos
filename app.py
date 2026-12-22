import json
import os
from pathlib import Path
import shlex
import sys
import tempfile


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as file:
        json.dump(data, file, allow_nan=False, sort_keys=True)
    os.replace(file.name, path)


def run(folder, command):
    state = folder / STATE
    backup = folder / (STATE + ".backup")
    if command == "restore":
        data = json.loads(backup.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("invalid backup")
        save(state, data)
        return data
    data = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    if command == "backup":
        save(backup, data)
        return "backup saved"
    if command == "show":
        return data
    args = shlex.split(command)
    if not args:
        raise ValueError("missing command")
    output = handle(data, *args)
    save(state, data)
    return output
STATE = "open-restaurant-pos.json"

def handle(data, action, *args):
    catalog = data.setdefault("catalog", {})
    orders = data.setdefault("orders", {})
    if action == "item" and len(args) == 2 and int(args[1]) >= 0:
        catalog[args[0]] = int(args[1])
        return catalog[args[0]]
    if action == "add" and len(args) == 3 and args[1] in catalog and int(args[2]) > 0:
        order = orders.setdefault(args[0], {"lines":{}, "closed":False})
        if order["closed"]:
            raise ValueError("closed order")
        order["lines"][args[1]] = order["lines"].get(args[1],0) + int(args[2])
        return order
    if action in {"total","close"} and len(args) == 1 and args[0] in orders:
        order = orders[args[0]]
        total = sum(catalog[sku]*qty for sku,qty in order["lines"].items())
        if action == "close":
            order["closed"] = True
        return total
    raise ValueError("invalid operation")


if __name__ == "__main__":
    print("open-restaurant-pos")
    print("show | backup | restore | quit")
    for line in sys.stdin:
        if line.strip() == "quit":
            break
        try:
            print(json.dumps(run(Path.cwd(), line.strip()), ensure_ascii=True))
        except (ValueError, KeyError, TypeError, OSError, IndexError) as error:
            print("Check input or local data:", type(error).__name__)
