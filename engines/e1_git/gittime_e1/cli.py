import argparse
import json
from dataclasses import asdict
from pathlib import Path

from gittime_e1.walk import GitWalk, open_repository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Inspect a repository through GitTime E1")
    parser.add_argument("repository", help="Local path or HTTPS git URL")
    parser.add_argument("--max-commits", type=int, default=5_000)
    parser.add_argument("--scratch-root", type=Path)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    repository = open_repository(args.repository, args.scratch_root)
    summary = GitWalk(repository, max_commits=args.max_commits).summary()
    print(json.dumps(asdict(summary), indent=2, default=str))


if __name__ == "__main__":
    main()
