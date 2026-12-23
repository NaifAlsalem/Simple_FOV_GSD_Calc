"""Command line: ``python -m leo_optics report FILE`` or ``... validate``."""
import argparse
import sys

from .missions import compare
from .payload import Payload


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m leo_optics")
    sub = parser.add_subparsers(dest="command", required=True)
    rep = sub.add_parser("report", help="performance report for a payload file")
    rep.add_argument("file", help="payload description (JSON)")
    sub.add_parser("validate", help="compare the model with published missions")
    args = parser.parse_args(argv)

    if args.command == "report":
        try:
            payload = Payload.from_json(args.file)
            rows = payload.report()
        except (OSError, TypeError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
        print(payload.name)
        section = None
        for group, label, text in rows:
            if group != section:
                print(f"\n{group}")
                section = group
            print(f"  {label:<34}{text}")
    else:
        print(f"{'Instrument':<22}{'Quantity':<24}{'Model':>10}"
              f"{'Published':>11}{'Diff':>8}")
        for name, quantity, model, published, unit in compare():
            print(f"{name:<22}{quantity:<24}{model:>10.3f}{published:>11g}"
                  f"{(model - published) / published:>8.1%}  {unit}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
