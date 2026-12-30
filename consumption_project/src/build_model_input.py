"""Builds the Power BI model input from the published pipeline export.

The Power BI model does not read `data/export/consumption_dataset_ready.csv`
directly. It reads a 20 column file, `consumption_db.csv`, that adds a load key,
a plant zone and a product category, and that carries four product name
corrections made after the export was written. Until now that step existed only
on one machine, so cloning this repository was not enough to rebuild the model.

This module is that missing step, written down. Run it after `04_merge` and
point Power BI at the file it writes.

Input :  data/export/consumption_dataset_ready.csv   19,845 rows x 17 columns
Output:  data/export/consumption_db.csv              19,843 rows x 20 columns
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# 1. Product name corrections applied after the export was written.
#
#    `HF-35` against `HF-3.5` is not a cosmetic difference: it is a tenfold
#    difference in the declared flexural strength class, so leaving both
#    spellings in place would split one product's anomaly baseline in two.
#    `HA-25-F-15-IIA` carries a cement type suffix that the standard catalogue
#    does not use; it is folded into the product it belongs to.
# --------------------------------------------------------------------------
PRODUCT_FIXES: dict[str, str] = {
    "HA-25-F-15-IIA": "HA-25-F-15",   # 690 rows
    "H-100/B/20 ": "H-100-B-20",      #   5 rows, slashes and a trailing space
    "HF-35-B-20": "HF-3.5-B-20",      #   3 rows
    "HF-35-B-20-XC2": "HF-3.5-B-20-XC2",  # 1 row
}

# --------------------------------------------------------------------------
# 2. Rows excluded from the model.
#
#    Two P_A1 loads of 2025-05-28, 1 m3 each, are absent from the file the model
#    reads. They are not exact duplicates, and nothing in the data explains the
#    exclusion; the reason was not recorded. They are listed here explicitly so
#    that the difference is visible and reversible rather than silent. Remove
#    the entries to put the two loads back.
# --------------------------------------------------------------------------
EXCLUDED_LOADS: list[dict[str, object]] = [
    {"date": "2025-05-28", "plant": "P_A1", "product": "HA-25-B-15", "volume": 1.0},
    {"date": "2025-05-28", "plant": "P_A1", "product": "arid-20", "volume": 1.0},
]

# --------------------------------------------------------------------------
# 3. Dimension attributes denormalised onto the fact table.
#
#    Power Query builds dim_plant and dim_product from these two columns, so
#    they have to exist in the fact file even though they are dimension
#    attributes. `uncategorized` is a real value, not a gap filler: HL-150-B-20
#    is a lightweight concrete that fits none of the five families.
# --------------------------------------------------------------------------
PLANT_ZONES: dict[str, str] = {"P_A1": "P_A", "P_A2": "P_A", "P_B1": "P_B"}

PRODUCT_CATEGORIES: dict[str, str] = {
    "granular_material": ["arid-04", "arid-15", "arid-20"],
    "dosed_mortar": [
        "MD-150-P-4", "MD-200-P-4", "MD-200-S-4",
        "MD-250-P-4", "MD-250-S-4", "MD-400-P-4",
    ],
    "dosed_concrete": [
        "D-100-B-15", "D-100-B-20", "D-200-P-15", "D-200-S-15", "D-200-S-20",
        "D-250-B-20", "D-250-F-15", "D-250-S-15", "D-250-S-20", "D-350-L-4",
        "D-350-S-20", "D-400-B-4", "D-400-P-4", "D-450-P-4",
    ],
    "non_structural_concrete": [
        "CT-C12-F3", "CT-C16-F3", "H-100-B-20", "H-15-B-20", "H-150-B-15",
        "H-150-B-20", "H-175-B-15", "H-175-B-20", "H-200-B-20", "H-250-B-15",
        "H-250-B-20",
    ],
    "uncategorized": ["HL-150-B-20"],
}

# --------------------------------------------------------------------------
# 4. Columns the Power BI query types as Int64.
#
#    Power Query rounds each row of these to a whole number on load, half to
#    even, so the export's decimals never reach the model. Doing it here instead
#    of leaving it to Power Query keeps the file and the model identical: the
#    three cement and aggregate totals differ by up to 2.5 units otherwise, and
#    the per m3 ratios every anomaly bound is built on inherit that difference.
#    Half to even is Power Query's own rule, not a choice made here.
# --------------------------------------------------------------------------
INT64_COLUMNS: list[str] = [
    "cement_42_5r", "cement_3a_42", "cement_4av",
    "arid_04", "arid_8_14", "corrective_02",
]

# Column order the Power BI query expects, in full.
OUTPUT_COLUMNS: list[str] = [
    "load_id", "date", "plant_zone", "plant", "product", "product_category",
    "note", "volume",
    "cement_42_5r", "cement_3a_42", "cement_4av",
    "arid_04", "arid_8_14", "arid_12_20", "water",
    "ad_complast_mr", "ad_dynamon_sx", "ad_aut_dynamon", "ad_auramix",
    "corrective_02",
]

# load_id is assigned over this ordering. It is declared rather than inherited
# from the merge order on purpose: an id that depends on the order the source
# files happened to be concatenated in is not reproducible, and the detail
# table on the Outliers page needs a key that survives a rerun.
SORT_KEYS: list[str] = ["date", "plant", "product", "volume", "note"]


def _category_lookup() -> dict[str, str]:
    """Inverts PRODUCT_CATEGORIES into product -> category."""
    return {
        product: category
        for category, products in PRODUCT_CATEGORIES.items()
        for product in products
    }


def build(export_path: Path, output_path: Path) -> pd.DataFrame:
    """Reads the published export and writes the model input."""
    df = pd.read_csv(export_path, dtype={"note": "string"})
    rows_in = len(df)

    # 1. Correct the four product names.
    df["product"] = df["product"].replace(PRODUCT_FIXES)

    # 2. Drop the excluded loads, one at a time so that the count is checked.
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    for load in EXCLUDED_LOADS:
        match = (
            (df["date"] == pd.Timestamp(str(load["date"])))
            & (df["plant"] == load["plant"])
            & (df["product"] == load["product"])
            & (df["volume"] == load["volume"])
        )
        found = int(match.sum())
        if found != 1:
            raise ValueError(
                f"Expected exactly one row matching {load}, found {found}. "
                "The export has changed; review EXCLUDED_LOADS before rerunning."
            )
        df = df.loc[~match]

    # 3. Add the dimension attributes.
    df["plant_zone"] = df["plant"].map(PLANT_ZONES)
    df["product_category"] = (
        df["product"].map(_category_lookup()).fillna("structural_concrete")
    )
    if df["plant_zone"].isna().any():
        unknown = sorted(df.loc[df["plant_zone"].isna(), "plant"].unique())
        raise ValueError(f"No zone defined for plant(s): {unknown}")

    # 4. Round the Int64 columns the way Power Query will, half to even.
    for column in INT64_COLUMNS:
        df[column] = np.rint(df[column].to_numpy(dtype="float64")).astype("int64")

    # 5. Assign the load key over a declared ordering.
    df["note"] = df["note"].fillna("")
    df = df.sort_values(SORT_KEYS, kind="mergesort").reset_index(drop=True)
    df["load_id"] = df.index

    df = df[OUTPUT_COLUMNS]
    df.to_csv(output_path, index=False, date_format="%Y-%m-%d")

    print(
        f"{export_path.name}: {rows_in:,} rows in\n"
        f"{output_path.name}: {len(df):,} rows x {len(df.columns)} columns out\n"
        f"  products: {df['product'].nunique()}\n"
        f"  volume:   {df['volume'].sum():,.1f} m3"
    )
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    default_export = (
        Path(__file__).resolve().parents[1]
        / "data" / "export" / "consumption_dataset_ready.csv"
    )
    parser.add_argument("--export", type=Path, default=default_export)
    parser.add_argument(
        "--output", type=Path, default=default_export.with_name("consumption_db.csv")
    )
    args = parser.parse_args()
    build(args.export, args.output)


if __name__ == "__main__":
    main()
