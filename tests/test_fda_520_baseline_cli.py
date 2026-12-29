from open_ectd_validator.cli import _parser


def test_cli_accepts_fda_approved_label_baseline_path():
    args = _parser().parse_args([
        "submission-folder",
        "--fda-approved-label-baseline",
        "approved-label-baseline.json",
    ])
    assert args.fda_approved_label_baseline_path == "approved-label-baseline.json"
