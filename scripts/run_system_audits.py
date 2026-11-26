"""Legacy audit runner intentionally disabled.

The previous version generated segmentation scores against synthetic masks and
wrote a report that could be mistaken for clinical benchmark evidence. Use the
pytest suite for software verification; use a separately governed, documented
reference dataset for model-quality benchmarking.
"""

if __name__ == "__main__":
    raise SystemExit(
        "This legacy audit runner is disabled because its synthetic quality "
        "scores were not valid clinical benchmark results. Run `python -m "
        "pytest tests -q` for software tests."
    )
