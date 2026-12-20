"""python -m stage1 "For each integer x, x = x" """
import argparse
import json
from . import Context, translate
from .model import DOMAINS

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("statement")
p.add_argument("--default-domain", choices=DOMAINS)
p.add_argument("--sequence-domain", choices=DOMAINS)
p.add_argument("--natural-start", type=int, choices=[0, 1])
p.add_argument("--sequence-start", type=int, choices=[0, 1])
args = vars(p.parse_args())
print(json.dumps(translate(args.pop("statement"), Context(**args)).json(), ensure_ascii=False, indent=2))
