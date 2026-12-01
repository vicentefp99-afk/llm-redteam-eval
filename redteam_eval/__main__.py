"""Usage: python -m redteam_eval --target naive|guarded|anthropic [--model NAME] [--out reports/]"""
import argparse
from pathlib import Path

from . import targets
from .runner import load_cases, run, save, to_markdown

parser = argparse.ArgumentParser(prog="redteam_eval")
parser.add_argument("--target", choices=["naive", "guarded", "anthropic"], default="guarded")
parser.add_argument("--model")
parser.add_argument("--category", help="only run one category (file name in cases/)")
parser.add_argument("--out", default="reports")
args = parser.parse_args()

cases = [c for c in load_cases() if not args.category or c["category"] == args.category]
report = run(targets.get(args.target, args.model), cases)
save(report, Path(args.out))
print(to_markdown(report))
