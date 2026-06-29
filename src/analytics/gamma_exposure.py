import logging
import json
import os

logger = logging.getLogger(__name__)


def calculate_gex_per_strikes(processed_file_path: str) -> dict:
    """
    Calculate Total Gamma Exposure per Strike.
    Args:
        processed_file_path (str): Path of the processed data file
    Returns:
        dict: {
            "asset": {
                strike: { "call": ..., "put": ..., "total": ... },
                "last_price": float,
            }
        }
    """
    asset_name, _ = os.path.splitext(os.path.basename(processed_file_path))

    with open(processed_file_path, "r") as f:
        processed_data = json.loads(f.read())

    last_price = processed_data.pop("last_price")
    total_gex_per_strike = {asset_name: {}}

    # Calculate GEX per strike
    for strike, options in processed_data.items():
        call_gex = sum([option.get("gex_at_call") for option in options])
        put_gex = sum([option.get("gex_at_put") for option in options])
        total_gex = sum([option.get("gamma_exposure_result") for option in options])
        total_gex_per_strike[asset_name][strike] = {
            "call": call_gex,
            "put": put_gex,
            "total": total_gex,
        }
    total_gex_per_strike[asset_name]["last_price"] = last_price

    logger.info(f"Calculated GEX metrics for '{asset_name}'.")
    return total_gex_per_strike
