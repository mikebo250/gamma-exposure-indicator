"""
Standalone worker — runs GEX analysis in a fresh subprocess.
Called by web/api.py to avoid asyncio/Playwright conflicts on Windows.
Usage: python web/worker.py '<json_request>'
"""
import json
import logging
import os
import sys

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    req = json.loads(sys.argv[1])

    # Import AFTER path setup — src/settings.py runs logging.basicConfig(stream=sys.stdout,
    # force=True) on import, which would pollute stdout. We re-redirect after the import.
    from src.app_manager import GEXIndicatorManager  # noqa: E402 (settings.py side-effect)

    # Force ALL logging back to stderr so stdout stays clean for the JSON result
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] [%(name)s] - %(levelname)s - %(message)s",
        stream=sys.stderr,
        force=True,
    )

    url = f"https://www.cboe.com/delayed_quotes/{req['ticker'].lower()}/quote_table"
    manager = GEXIndicatorManager(
        urls=[url],
        expiration_type=req.get("expiration_type", "all"),
        expiration_month=req.get("expiration_month", "all"),
        split_visualization=req.get("split_visualization", False),
        parse_only_zero_dte=req.get("parse_only_zero_dte", False),
        calc_flip_point=req.get("calc_flip_point", True),
    )
    metrics = manager.run(headless=True)
    asset_key = next(iter(metrics))
    data = metrics[asset_key]

    result = {
        "ticker": req["ticker"].upper(),
        "chart_json": data.get("chart_json", ""),
        "call_wall_strike": data.get("call_wall_strike"),
        "put_wall_strike": data.get("put_wall_strike"),
        "flip_point": data.get("flip_point"),
        "top_calls": data.get("top_calls", ""),
        "top_puts": data.get("top_puts", ""),
        "pine_script": data.get("pine_script", ""),
    }

    # Only line written to stdout — api.py reads this as JSON
    sys.stdout.write(json.dumps(result) + "\n")
    sys.stdout.flush()


if __name__ == "__main__":
    main()
