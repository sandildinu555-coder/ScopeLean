"""Translate one statement. Context is an optional JSON object."""
import argparse
import json
from . import translate, Context

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("statement")
parser.add_argument("--context", default="{}")
args = parser.parse_args()
try:
    ctx = Context(**json.loads(args.context))
except (ValueError, TypeError) as error:
    parser.error(str(error))
print(json.dumps(translate(args.statement, ctx).json(), ensure_ascii=False, indent=2))
