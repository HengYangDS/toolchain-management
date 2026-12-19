"""`toolchain`: read the host's software against its catalog."""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime

from toolchain_management import brewfile, catalog, census, process, reconcile, status

USAGE_ERROR = 2


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        prog="toolchain", description="Read the host's software against its catalog."
    )
    verbs = root.add_subparsers(
        dest="verb", required=True, metavar="{status,reconcile,census,export}"
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--catalog", help="the catalog directory; default: the configuration file")
    report = argparse.ArgumentParser(add_help=False, parents=[common])
    report.add_argument("--json", action="store_true", help="print JSON instead of the report")
    verbs.add_parser("status", parents=[report], help="the catalog, a reconcile summary, owners")
    rec = verbs.add_parser("reconcile", parents=[report], help="declared against installed")
    rec.add_argument("--channel", action="append", choices=tuple(catalog.CHANNELS))
    cen = verbs.add_parser("census", parents=[report], help="newer versions, age and holds")
    cen.add_argument("--channel", action="append", choices=census.CHANNELS)
    cen.add_argument("--actor", help="refresh Homebrew metadata as this declared actor")
    exp = verbs.add_parser("export", parents=[common], help="print a Brewfile from the catalog")
    exp.add_argument("file", choices=("brewfile", "brewfile-uv"))
    return root


def main(argv: Sequence[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        loaded = catalog.load(catalog.locate(args.catalog, os.environ))
    except catalog.CatalogError as error:
        print(f"cannot load the catalog: {error}", file=sys.stderr)
        return USAGE_ERROR
    return VERBS[args.verb](loaded, args)


def emit(result: dict, text: str, as_json: bool) -> None:
    print(json.dumps(result, ensure_ascii=False, indent=1) if as_json else text)


def run_status(loaded: catalog.Catalog, args: argparse.Namespace) -> int:
    result = status.status(loaded, reconcile.reconcile(loaded, run=process.run))
    emit(result, status.report(result), args.json)
    return 1 if result["differing"] else 0


def run_reconcile(loaded: catalog.Catalog, args: argparse.Namespace) -> int:
    channels = tuple(args.channel or catalog.CHANNELS)
    result = reconcile.reconcile(loaded, channels, run=process.run)
    emit(result, reconcile.report(result), args.json)
    return 1 if reconcile.differing(result) else 0


def run_census(loaded: catalog.Catalog, args: argparse.Namespace) -> int:
    refresh = args.actor is not None and args.actor in loaded.policy.actors
    if args.actor is not None and not refresh:
        print(
            f"{args.actor} is not in execution.actors; Homebrew metadata is not refreshed",
            file=sys.stderr,
        )
    try:
        age = census.read_age(loaded.policy.age_source, process.run)
    except (RuntimeError, ValueError) as error:
        print(f"cannot read the release age: {error}", file=sys.stderr)
        return 1
    read = census.readers(loaded, process.run, process.fetch_json, process.gh_json, refresh)
    result = census.census(
        tuple(args.channel or census.CHANNELS), datetime.now(UTC), age, read, refresh
    )
    emit(result, census.report(result), args.json)
    return 1 if any(channel["error"] for channel in result["channels"].values()) else 0


def run_export(loaded: catalog.Catalog, args: argparse.Namespace) -> int:
    render = brewfile.brewfile if args.file == "brewfile" else brewfile.brewfile_uv
    sys.stdout.write(render(loaded))
    return 0


VERBS = {
    "status": run_status,
    "reconcile": run_reconcile,
    "census": run_census,
    "export": run_export,
}
