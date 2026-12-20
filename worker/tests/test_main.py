from gate_worker.main import parse_args


def test_parse_args_defaults():
    args = parse_args([])
    assert args.source == "0"
    assert args.api_url == "http://localhost:8000"
