import argparse


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run plate recognition on a camera or video.")
    parser.add_argument("--source", default="0", help="Camera index, RTSP URL or video file path")
    parser.add_argument("--api-url", default="http://localhost:8000", help="Backend base URL")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    raise SystemExit(f"Phase 2: worker not implemented yet (source={args.source})")


if __name__ == "__main__":
    main()
