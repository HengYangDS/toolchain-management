"""`toolchain`: read the host's software against its catalog, plan changes and apply them."""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime

from toolchain_management import (
    apply as applying,
)
from toolchain_management import (
    brewfile,
    catalog,
    census,
    gates,
    ownership,
    process,
    reconcile,
    status,
)
from toolchain_management import plan as planning

USAGE_ERROR = 2


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        prog="toolchain",
        description="Read, plan and apply the host's software against its catalog.",
    )
    verbs = root.add_subparsers(
        dest="verb", required=True, metavar="{status,reconcile,census,export,plan,apply}"
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--catalog", help="the catalog directory; default: the configuration file")
    report = argparse.ArgumentParser(add_help=False, parents=[common])
    report.add_argument("--json", action="store_true", help="print JSON instead of the report")
    # Sub-verbs accept the same flags after the verb without resetting what "plan" parsed.
    report_sub = argparse.ArgumentParser(add_help=False)
    report_sub.add_argument("--catalog", default=argparse.SUPPRESS, help="the catalog directory")
    report_sub.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    verbs.add_parser("status", parents=[report], help="the catalog, a reconcile summary, owners")
    rec = verbs.add_parser("reconcile", parents=[report], help="declared against installed")
    rec.add_argument("--channel", action="append", choices=tuple(catalog.CHANNELS))
    cen = verbs.add_parser("census", parents=[report], help="newer versions, age and holds")
    cen.add_argument("--channel", action="append", choices=census.CHANNELS)
    cen.add_argument("--actor", help="refresh Homebrew metadata as this declared actor")
    exp = verbs.add_parser("export", parents=[common], help="print a Brewfile from the catalog")
    exp.add_argument("file", choices=("brewfile", "brewfile-uv"))
    p = verbs.add_parser(
        "plan", parents=[report], help="plan upgrades or a rollback; changes nothing"
    )
    requests = p.add_subparsers(dest="request", required=True, metavar="{upgrade,rollback}")
    up = requests.add_parser(
        "upgrade", parents=[report_sub], help="upgrade named tools or all outdated"
    )
    up.add_argument("targets", nargs="*", metavar="channel:name")
    up.add_argument("--package", action="append", default=[], help="also move this uv package")
    rb = requests.add_parser("rollback", parents=[report_sub], help="plan the undo of a receipt")
    rb.add_argument("receipt", help="receipt id under <state_dir>/receipts/")
    ap = verbs.add_parser("apply", parents=[report], help="run a plan after its gates pass")
    ap.add_argument("plan", help="plan file, digest or digest prefix")
    ap.add_argument("--expect-digest", required=True, help="the digest the owner was shown")
    ap.add_argument("--actor", required=True, help="a declared actor from execution.actors")
    ap.add_argument("--ack", action="append", default=[], choices=gates.ACKABLE)
    ap.add_argument("--owner-words", default="", help="the owner's words when acknowledging age")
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
    discovered = ownership.discover(loaded, process.run)
    result = status.status(loaded, reconcile.reconcile(loaded, run=process.run), discovered)
    emit(result, status.report(result), args.json)
    return 1 if result["differing"] or status.unclaimed(result) else 0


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


def _plan_env(loaded: catalog.Catalog) -> planning.Env:
    state = planning.state_dir(loaded.policy)
    try:
        age = census.read_age(loaded.policy.age_source, process.run)
    except (RuntimeError, ValueError) as error:
        raise planning.PlanError(f"cannot read the release age: {error}") from error
    return planning.Env(
        catalog=loaded,
        state_dir=state,
        run=process.run,
        fetch=process.fetch_json,
        post=process.post_json,
        gh=process.gh_json,
        now=datetime.now(UTC),
        age_hours=age,
    )


def run_plan(loaded: catalog.Catalog, args: argparse.Namespace) -> int:
    try:
        env = _plan_env(loaded)
        if args.request == "upgrade":
            request = {
                "kind": "upgrade",
                "targets": list(args.targets),
                "packages": list(args.package),
            }
        else:
            request = {"kind": "rollback", "receipt": args.receipt}
        result = planning.build(env, request)
        path = planning.write(env, result)
    except (planning.PlanError, RuntimeError, OSError) as error:
        print(f"cannot plan: {error}", file=sys.stderr)
        return USAGE_ERROR
    emit(result, planning.report(result, path), args.json)
    return 0


def run_apply(loaded: catalog.Catalog, args: argparse.Namespace) -> int:
    try:
        env = _plan_env(loaded)
        result = applying.run(
            env, args.plan, args.expect_digest, args.actor, frozenset(args.ack), args.owner_words
        )
    except (planning.PlanError, applying.ApplyError, RuntimeError, OSError) as error:
        print(f"cannot apply: {error}", file=sys.stderr)
        return USAGE_ERROR
    emit(result, applying.report(result), args.json)
    return 0 if result["status"] == "ok" else 1


VERBS = {
    "plan": run_plan,
    "apply": run_apply,
    "status": run_status,
    "reconcile": run_reconcile,
    "census": run_census,
    "export": run_export,
}
