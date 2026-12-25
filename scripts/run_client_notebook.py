"""Execute the standard-Python cells of the client notebook in sequence for CI."""
import argparse
import json
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("notebook", type=Path)
args = parser.parse_args()
notebook = json.loads(args.notebook.read_text(encoding="utf-8"))
namespace = {"__name__": "__main__"}
for number, cell in enumerate(notebook["cells"], 1):
    if cell["cell_type"] == "code":
        print(f"Executing notebook cell {number}")
        exec(compile("".join(cell["source"]), f"{args.notebook}:cell{number}", "exec"), namespace)
print("Notebook client checks completed successfully.")
