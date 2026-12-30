<h1 align="center"> 🪨 /💧 Consumption </h1>

<p align="center">
  <b>Six messy Excel exports in, one clean dataset and a three page quality control model out.</b><br>
  ETL pipeline and Power BI anomaly detection for material consumption at three concrete plants, 2024 to 2025.
</p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="pandas" src="https://img.shields.io/badge/pandas-3.0-150458?logo=pandas&logoColor=white">
  <img alt="NumPy" src="https://img.shields.io/badge/NumPy-2.4-013243?logo=numpy&logoColor=white">
  <img alt="PyYAML" src="https://img.shields.io/badge/PyYAML-config--driven-CB171E">
  <img alt="Power BI" src="https://img.shields.io/badge/Power_BI-DAX-F2C811">
  <img alt="VS Code" src="https://img.shields.io/badge/VS_Code-editor-007ACC?logo=visualstudiocode&logoColor=white">
  <img alt="Copilot" src="https://img.shields.io/badge/Copilot-code_assist-000000?logo=githubcopilot&logoColor=white">
  <img alt="Claude" src="https://img.shields.io/badge/Claude-assistant-D97757?logo=anthropic&logoColor=white">
  
</p>
  
<p align="center">
  <a href="#-overview">Overview</a> ·
  <a href="#-dashboard-video-preview">Dashboard Video Preview</a> ·
  <a href="#-pipeline">Pipeline</a> ·
  <a href="#-results">Results</a> ·
  <a href="#-key-decisions">Key Decisions</a> ·
  <a href="#-the-power-bi-model">Power BI model</a> ·
  <a href="#-anomaly-detection">Anomaly detection</a> ·
  <a href="#-setup--run">Setup & Run</a> ·
  <a href="#-limitations--next-steps">Limitations</a> ·
  <a href="#-repo-contents">Repo Contents</a> ·
  <a href="#-license">License</a>
</p>

---

## 📌 Overview

Each plant exports its consumption records as an Excel report that is not ready for analysis:

- repeated header rows in the middle of the data and total rows at the bottom;
- empty rows, text dates and a technical id column;
- free text product names (**173 distinct raw spellings**);
- column sets that differ from file to file (P_B1 2024 has 12 columns, the others 13);
- product names that differ between plants for the same product, for example `HM-20-15` against `HM-20-B-15`.

This project cleans each file with **one shared function**, merges them, standardises the product names with a **hand built dictionary**, exports a single table, and models it in Power BI as a star schema with per load anomaly detection.

**Stack:** Python 3.11+, pandas, openpyxl, PyYAML, Jupyter, Power BI (DAX, Power Query).

## 🎬 Dashboard Video Preview

**video_outliers page**

https://github.com/user-attachments/assets/5442b247-6fd6-4847-ae99-df37fca457dc

*1_metric_3_plants page**

https://github.com/user-attachments/assets/f6c1710f-3d0b-4026-a24c-5242b8ca3733

**video_3_metrics_1_plant page**

https://github.com/user-attachments/assets/c710ee1d-8348-4839-ac5f-39c461c1a341

## 🔄 Pipeline

```mermaid
flowchart LR
    A["📄 6 raw .xlsx<br/>3 plants x 2024/2025"] --> B["🧹 clean_plant()<br/>src/functions.py"]
    B --> C["🗂️ 6 cleaned CSVs<br/>data/processed/"]
    C --> D["🔗 Merge<br/>04_merge.ipynb"]
    E["📖 Manual product dictionary<br/>docs/"] --> D
    D --> F["✅ consumption_dataset_ready.csv<br/>data/export/"]
    F --> PBI["📊 Power BI<br/>star schema, 3 pages"]
```

`clean_plant()` applies the same steps to every file:

1. drops fully empty rows and repeated embedded header rows (`Dosif. m3`);
2. drops the two trailing total rows;
3. parses the date column as a datetime, day first, and drops rows with impossible future dates (year >= 2026);
4. drops the technical delivery note id column.

Each plant then gets its own notebook for the steps specific to that file.

## 📊 Results

| Metric | Value |
|:--|:--|
| **Input** | 6 raw Excel files (P_A1, P_A2, P_B1 for 2024 and 2025) |
| **Output** | 19,845 loads x 17 columns |
| **Period** | 2024-01-02 to 2025-12-30, 493 production days |
| **Volume** | 137,175 m³ |
| **Rows per plant** | P_A1 14,318 · P_A2 2,995 · P_B1 2,532 |
| **Plant volume** | P_A1 101,999 m³ · P_A2 19,555 m³ · P_B1 15,621 m³ |
| **Products** | 173 raw names mapped by hand to 108 standard names. Per plant catalogues of 85, 55 and 50 |
| **Materials** | 11, plus a corrective |

The output has one row per load with `date`, `plant`, `product`, `note`, `volume` and the consumption of each material: cements, aggregates, water, admixtures and corrective.

> [!NOTE]
> I ran the full chain (`01_testing` to `04_merge`, plus the exploration notebook) in a clean virtual environment on Windows with Python 3.13. The regenerated export is identical to the one in `data/export/`.

## 🧠 Key Decisions

| Decision | Why / how |
|:--|:--|
| **One shared cleaning function** | `clean_plant` lives in `src/` and is imported by every cleaning notebook, so a rule is fixed in one place. |
| **Function tested before use** | `01_testing` runs `clean_plant` on P_A1 2025; its output is the input of `P_A1_25_cleaning`. |
| **Product names standardised manually** | The 173 raw names were exported, mapped by hand and applied with a dictionary. When a name carried an extra remark, such as a structural element, it was split with `#` into a separate `note` column instead of being lost. 4,258 rows carry a note. A cross check against the billing export confirmed the mapping was needed. |
| **Different schemas handled at merge** | Files do not share the same columns. The merge keeps all columns and fills missing consumption values with `0.0`. |
| **Dates stay as datetimes** | Kept as datetimes in the cleaning layer; formatting is left to the export. |
| **Config outside the code** | File paths are read from `config/config.yaml`, resolved relative to the project root. |
| **Exploration kept separate** | `05_draft_exploration` flags P_A1 2025 records whose cement consumption deviates more than 20% from their product's median, 144 rows. It is a draft and does not feed the final dataset. |

## 📊 The Power BI model

Star schema over the load level fact table, with plant, product and calendar dimensions. Every material is normalised per m³ before comparison.
### Model reference

**Grain.** One row is one load. `load_id` is unique on its own across all 19,843 rows, so no composite key is needed. Verified against the model, not inferred from the column name: `date` + `plant` + `product` yields only 5,721 distinct combinations, so the table is neither daily nor daily-per-product.

`load_id` is a surrogate assigned over a declared sort order, not a delivery note number. It identifies a row inside this model and is stable across reruns, but it carries no meaning at the plant and cannot be used to tell the 67 duplicate rows apart.

**Source.** The model reads `data/export/consumption_db.csv`, written by `src/build_model_input.py` from the pipeline export. That step adds `load_id`, `plant_zone` and `product_category`, corrects four product names and excludes two loads, so its output differs from `consumption_dataset_ready.csv`. Run it before refreshing; the file is not committed.

**Units.** Not declared in the source. Inferred from magnitudes per m³ and consistent with the unit conversions the total measures apply.

| Material | Unit | Per m³ across the dataset |
|:--|:--|--:|
| Cement 42.5 R, 3a 42, 4 AV | kg | 143.4 · 23.5 · 98.8 |
| Aggregate 0-4, 8-14, 12-20 | kg | 1,212.3 · 363.1 · 408.9 |
| Water | L | 144.5 |
| Complast MR, Dynamon SX, Dynamon auto, Auramix | L | 0.80 · 1.00 · 0.15 · 0.95 |
| Corrective 02 | kg | 0.28 |

Cements, aggregates and water together give roughly 2,395 kg/m³, the expected density of concrete, and a water to cement ratio of 0.54. Measures named `(Tons)` or `Total ...` divide by 1,000; measures named `Avg ...` and `Median ...` do not, so they return kg or L per m³, not tons per m³.

Power Query types six columns as `Int64` and rounds each row half to even on load. `src/build_model_input.py` applies the same rounding, so the file and the model agree to the unit.

**Relationships.** Three, all one to many, all single direction from the dimension to the fact table.

| From | To | Cardinality | Filter | Why |
|:--|:--|:--|:--|:--|
| `consumption_db[date]` | `Calendar[Date]` | Many to one | Single | Marked date table, so time intelligence resolves against one calendar rather than the fact table's own dates |
| `consumption_db[plant]` | `dim_plant[plant]` | Many to one | Single | Carries `plant_zone`, which groups P_A1 and P_A2 under P_A for zone level totals |
| `consumption_db[product]` | `dim_product[product]` | Many to one | Single | Carries `product_category` and its display label, so slicers read in words without touching the fact table |

Single direction throughout is deliberate. Both directions would let a filter travel back up into a dimension and widen the group an anomaly is judged against, which is the one thing the detection rule depends on.

**Three disconnected tables.** `Metric Selector`, `Material Selector` and `Anomaly Filter` have no relationship to anything, by design. Each holds a list of choices, not data: relating them would filter the fact table and return blanks for every row that does not match the label. Instead, measures read the selection with `SELECTEDVALUE` or `VALUES` and switch behaviour. The cost is that every measure driven by one has to handle "nothing selected" and "several selected" itself, which is the root of the single select limit documented below.

**Four measures worth reading.**

`Avg Arid 0-4` and `Median Arid 0-4` look like a pair and are not the same calculation.

```dax
Avg Arid 0-4    = DIVIDE(SUM(consumption_db[arid_04]), SUM(consumption_db[volume]))
Median Arid 0-4 = MEDIANX(consumption_db, DIVIDE(consumption_db[arid_04], consumption_db[volume]))
```

The average is one ratio of two totals, so large loads weigh more. The median is the middle of 19,843 per load ratios, so every load weighs the same. The gap between them is a signal about consistency, not a rounding difference.

`Outlier Count (Any Selected Material)` counts loads flagged in at least one selected material.

```dax
SUMX(
    consumption_db,
    VAR SelectedMaterials = VALUES('Material Selector'[Material])
    VAR MaxFlag = MAXX(SelectedMaterials, SWITCH(TRUE(), /* material to flag column */ ))
    RETURN IF(MaxFlag > 0, 1, 0)
)
```

`MAXX` over the selection is what turns AND into OR: a load counts once if any selected material flags it, and still once if several do. `SELECTEDVALUE` cannot express that, which is why the earlier `Is Anomaly (Selected Material)` silently fell back to one material whenever more than one was chosen.

`Expected Consumption (Median x Load Volume)` rebuilds a load's own baseline.

```dax
VAR MedianPerM3 =
    CALCULATE(
        SWITCH(M, /* selected material to its median measure */ ),
        REMOVEFILTERS(consumption_db),
        consumption_db[product] = CurrentProduct,
        consumption_db[plant]   = CurrentPlant
    )
RETURN MedianPerM3 * LoadVolume
```

`REMOVEFILTERS` drops the row context down to one load, then the two equality filters put back exactly the group the comparison needs. Without the first, the median would be the median of that single load and every deviation would read 0%.

`HasSelection (Detail Table)` returns 1 only once plant, product, material or the per load outlier count is filtered. Applied as a visual level filter, it stops the load level detail table rendering 19,843 rows before anyone has narrowed anything. A date range alone does not count, because a date range is always present.

| Page | What it answers |
|:--|:--|
| **3 Metrics · 1 Plant** | Total, average and median consumption per m³ side by side for one plant, plus each product's share of production |
| **1 Metric · 3 Plants** | One metric across all three plants at once, so recipe differences and product mix are visible on one screen |
| **Outliers** | Which loads fell outside the normal range of their own product and plant, which days deserve attention first, and the percentage deviation per material down to the individual load |

**Why both average and median are shown.** Several medians are exactly 0 while their averages are clearly positive. That is not a defect: it means more than half the loads use none of that material, which is expected, since not every product uses every cement type or every admixture. The median correctly reports "typically zero" and the average is pulled up by the subset that does use it. Shown together, the gap between them is itself a signal: a wide gap means the recipe is executed inconsistently from load to load, even when the typical value looks right.

![Star schema of the Power BI model](dashboard/schema_model_screenshot.png)

## 🎯 Anomaly detection

**The rule.** For each load, the material to volume ratio is compared against the P25 and P75 of its **own product and its own plant**:

```
IQR    = P75 − P25
bounds = [P25 − k × IQR, P75 + k × IQR]
```

`k` is user selectable: **1.5x** (the standard box plot threshold, catches the most), **2.0x** (fewer false positives), **3.0x** (extreme cases only).

**Why per product and per plant.** Each plant runs its own catalogue, 84, 54 and 49 products, and the same product can be made with different cement types in different plants. A single global baseline would flag normal production as anomalous and hide real deviations.

**Impact Score,** Its tier cut offs were calibrated against values produced with one material selected. With all 11 selected at once both factors aggregate and the score rises far beyond the calibrated range, so every row reads Very High and the ranking stops discriminating. Rather than re deriving thresholds for a second, unvalidated scale under time pressure, the selector is constrained to single select for this measure only. The underlying cross material measures remain correct and available elsewhere.

```
Impact Score = Outlier Count × Outlier %
```

Multiplying the two avoids two symmetric false alarms: a quiet day where one flagged load out of five looks alarming, and a busy day where ten flagged loads out of two hundred looks worse than it is. A day only ranks high when both factors are elevated. Labelled across five tiers, None to Very High, with cut offs derived from the actual distribution of scores in this dataset rather than assumed.

**% Deviation** in the detail table compares each load against its group's median ratio, scaled to that load's volume:

```
% Deviation = (Real − Expected) / Expected
```

Two patterns in that column are expected rather than defects. A **blank** means the product's median ratio for that material is 0, so the material is not part of its normal recipe: read the Real column instead, and a nonzero Real there is itself an anomaly. **−100%** means the material is normally used but this load recorded none of it, which is the mathematical floor of the metric. There is no ceiling on the positive side, so values above +100% simply mean the load used more than double what was expected.

> [!IMPORTANT]
> **Three design limits in this page, documented rather than hidden.**
>
> **Impact Score measures scale, not severity.** Fifteen loads barely outside the range score higher than two loads far outside it, even though the second case is more serious in practice. A true per load severity measure was attempted, built as a dynamic measure recalculating P25/P75 against the matching group on the fly. It produced reproducible inconsistencies: the same load was flagged or not depending on the filter context the visual passed in, because percentile calculations nested inside dynamically filtered expressions do not reliably preserve the intended group context when evaluated across many rows at once. Detection was fixed by precomputing the percentiles as calculated columns, one P25/P75 pair per material per product and plant group. Extending the same approach to a distance based severity score is the documented next step.
>
> **Impact Score is scoped to single material selection.** Its tier cut offs were calibrated against values produced with one material selected. With all 11 selected at once both factors aggregate and the score rises far beyond the calibrated range, so every row reads Very High and the ranking stops discriminating. Rather than re deriving thresholds for a second, unvalidated scale under time pressure, the selector is constrained to single select for this measure only. The underlying cross material measures remain correct and available elsewhere.
>
> **Cross table row selection does not sum.** Selecting a row in one plant's table and a different row in another makes the summary cards go blank rather than adding both selections. Verified with Performance Analyzer by capturing the generated query: two visuals filtering the same column are merged with AND, not OR, producing a logically impossible condition that resolves to an empty set before any measure evaluates. No measure logic can recover a filter context that never arrives. Fixing it would mean driving row selection from a guaranteed unique key such as `load_id`, which changes the interaction model of every table on the page, and was judged disproportionate.

## 🚀 Setup & Run

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp config/config.example.yaml config/config.yaml
jupyter notebook
```

Run the notebooks in numerical order: `00` builds the cleaning function, `01` tests it, `02` and `03` clean each plant for each year, `04` merges, standardises the product names and exports. `05` is a separate draft and does not feed the export.

The six raw Excel exports are not published.

## 🚧 Limitations & Next Steps

**Known limitations**

- **Anomalies are judged against each group's own history, not against a design recipe.** The dataset holds no target values, so a recipe that is consistently wrong would never be flagged. This detects deviation from habit, not from specification.
- **67 fully identical rows remain in the export.** No step removes duplicates. They look like separate deliveries sharing a date, plant, product and dosing, but they cannot be told apart because `clean_plant` drops the delivery note id. Dropping that column is the reason this cannot be resolved today.
- **No automated tests or validation checks.** `clean_plant` only prints audit counts.
- **`clean_plant` hard codes two rules**, the year cut off (`< 2026`) and "drop the last 2 rows".
- **The merge and the product standardisation are still in notebooks**, not in `src/`.
- **Billing volume does not reconcile with consumption volume.** The billing export (`products_years.csv`) is consistently 5.7% to 16.3% higher, and the gap is unexplained. The model uses the consumption dataset only, so its figures should not be placed next to billing figures until that is understood.
- **One off extraction, no automatic refresh.**

**Next steps**

- [ ] Precompute the percentile bounds in Power Query, then build a distance based severity score per load, normalised by each group's IQR so cement and water are comparable.
- [ ] Group the 11 materials into families (aggregates, cement, admixtures, water) and recalibrate the Impact Score thresholds against that scale, validating against the real distribution rather than assuming cut offs.
- [ ] Decide how to handle the 67 duplicate rows: inspect them, then remove or document them.
- [ ] Stop dropping the delivery note id, so duplicates can be resolved.
- [ ] Add tests and validation for `clean_plant`: column contract, date range, duplicate check.
- [ ] Move the merge and product mapping logic into `src/`.
- [ ] Investigate the gap between billing and consumption volume.
- [ ] Automate the extraction so the model refreshes without manual exports.

**Recommendation handed to the business**

The plant software is not configured consistently to record which silo holds which cement, so the same cement type, 42.5 R, is recorded under different names across plants. Unifying those names would preserve traceability and make an audit read cleanly.

## 📁 Repo Contents

```text
consumption_project/
├── config/
│   └── config.example.yaml        # template with relative paths; copy to config.yaml (not published)
├── dashboard/                     # page captures and the star schema screenshot
├── data/
│   ├── raw/                       # original plant Excel exports, 2024 and 2025, not published
│   ├── import/products_years.csv  # billing lookup table, not read by any notebook at the moment
│   ├── processed/                 # cleaned per-plant CSVs, merged file, product list, anomaly extract
│   └── export/                    # final dataset: consumption_dataset_ready.csv
├── docs/                          # manual product dictionary and supporting workbooks
├── notebooks/
│   ├── 00_building_cleaning_function.ipynb
│   ├── 01_testing.ipynb                      # tests clean_plant on P_A1 2025
│   ├── 02_cleaning_25/                       # one cleaning notebook per plant, 2025
│   ├── 03_cleaning_24/                       # one cleaning notebook per plant, 2024
│   ├── 04_merge.ipynb                        # merge, product standardisation, export
│   └── 05_draft_exploration/                 # draft anomaly analysis of P_A1 2025 cement
├── outputs/
│   └── column_comparison.csv/.xlsx           # which columns each cleaned file has
├── src/
│   ├── functions.py                          # clean_plant, the shared cleaning function
├── requirements.txt                          # pinned dependencies (Python 3.11+)
└── LICENSE
```

## 📄 License

The code is released under the [MIT License](LICENSE).

The datasets in `data/` are shared with permission from their owner for portfolio purposes only. They are not covered by the MIT License and are not licensed for reuse.

---

<sub>*Data note: real production records from a concrete producer, published with the written permission of the company's CEO.*</sub>
