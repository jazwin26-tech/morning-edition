"""Command interface for The Morning Edition."""

import argparse


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="morning-edition",
        description="The Morning Edition editorial system",
    )

    commands = parser.add_subparsers(
        dest="command", required=True
    )

    select = commands.add_parser(
        "select", help="Select articles"
    )
    select.add_argument("--date")

    commands.add_parser(
        "publish", help="Publish an EPUB edition"
    )

    investigate = commands.add_parser(
        "investigate", help="Investigate publications"
    )
    investigate.add_argument(
        "--department", action="append"
    )

    args = parser.parse_args(argv)

    if args.command == "select":
        from .editorial import select_articles
        select_articles(date=args.date)

    elif args.command == "publish":
        from .publisher import publish_edition
        publish_edition()

    elif args.command == "investigate":
        from .investigator import investigate_sources
        investigate_sources(args.department)


if __name__ == "__main__":
    main()
