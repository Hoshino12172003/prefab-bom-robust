"""Write verified research metadata and parameter proposals, never model inputs."""
import csv
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
DATE = "2026-11-30"


def table(name, rows):
    with (OUT/name).open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    assert not (OUT/"source_registry.json").exists(), "Refuse overwrite"
    sources = {}

    def S(key, title, author, year, url, locator, grade, access="ORIGINAL_FULLTEXT_RELEVANT_SECTIONS_VERIFIED", doi=""):
        sources[key] = dict(source_id=key, title=title, authors_or_organization=author,
                            publication_year=year, source_url=url, doi=doi, locator=locator,
                            evidence_grade=grade, access_status=access, verified_date=DATE)

    S("S01", "Supplier Logistics Manual, Version 6.0", "Bosch", "2024-04",
      "https://assets.bosch.com/media/global/bosch_group/purchasing_and_logistics/information_for_business_partners/downloads/logistics_docs/supplier-manual.pdf",
      "pp.9-10, sections2.2.1-2.2.3; source text lines196-221", "A")
    S("S02", "Strategies for Disaster Preparedness and Disruption Risk Mitigation", "Ece Sanci, University of Michigan", "2019",
      "https://deepblue.lib.umich.edu/bitstream/handle/2027.42/151487/ecesanci_1.pdf?isAllowed=y&sequence=1",
      "Chapter5, pp.104-106, pre-launch inventory and reserved capacity; source lines5110-5180", "B")
    S("S03", "Preparing for Disruptions Through Early Detection", "Yossi Sheffi; MIT Sloan Management Review", "2015",
      "https://ctl.mit.edu/sites/default/files/Preparing%20for%20Disruptions%20Through%20Early%20Detection.pdf",
      "pp.32-34, Detection Lead Time; source lines53-69", "B")
    S("S04", "Battery Performance and Cost Modeling for Electric-Drive Vehicles: A Manual for BatPaC v5.0", "Kevin W. Knehr; Joseph J. Kubal; Paul A. Nelson; Shabbir Ahmed; Argonne", "2022",
      "https://publications.anl.gov/anlpubs/2022/07/176234.pdf",
      "Tables9.4/9.6 pp.106-107; sections9.3.3-9.3.6 pp.111-112; sections9.5-9.6 and Table9.11 pp.116-121", "B", doi="10.2172/1877590")
    S("S05", "Powerful battery systems from Braunschweig: Volkswagen Group Components fires up the next production stage", "Volkswagen Group", "2021-04-15",
      "https://www.volkswagen-group.com/en/press-releases/powerful-battery-systems-from-braunschweig-volkswagen-group-components-fires-up-the-next-production-stage-17138",
      "Body paragraphs on two250000 lines,500000 MEB annual capability and full first-stage loading; lines218-226", "A")
    S("S06", "Production launch of the MINI Countryman Electric at BMW Group Plant Leipzig", "BMW Group", "2024-03-01",
      "https://newsroom.bmwgroup.com/global/production-launch-of-the-mini-countryman-electric-at-bmw-group-plant-leipzig",
      "Made at Plant Leipzig: high-voltage batteries, paragraphs on ramp-up/two lines; lines34-38", "A")
    S("S07", "2024 Annual Report", "Contemporary Amperex Technology Co., Limited (CATL)", "2025-03 (reporting2024)",
      "https://www.catl.com/uploads/1/file/public/202503/20250317094543_6ig9e0mwng.pdf",
      "printed p.21, section3 operating discussion, different products/business production-sales table; lines990-1040", "A")
    S("S08", "Lower-emissions transport: Electric trucks for electric components", "BMW Group", "2024-10-18",
      "https://newsroom.bmwgroup.com/global/lower-emissions-transport-electric-trucks-for-electric-components",
      "Opening transport paragraphs; lines21-22", "A")
    S("S09", "Automotive Logistics Center Bremen factsheet", "Deutsche Bahn AG / DB Cargo Logistics", "2022-02-07",
      "https://www.deutschebahn.com/resource/blob/7264920/3de1116f7ac2f51458f41222ecb34291/220207_factsheet_ALC_Bremen-data.pdf",
      "Battery center section,240 modules/day and840 PHEV/670 BEV battery slots; lines24-39", "A")
    S("S10", "Understanding the Economics of Aged Traction Batteries: Market Value and Dynamics", "Merlin Frank; Sebastian Preussner; Natalia Soldan Cattani; Moritz Frieges; Heiner Hans Heimes; Achim Kampker", "2024-05-14",
      "https://www.mdpi.com/2313-0105/10/5/162",
      "Section4 repurposing cost paragraph preceding Figure8; lines330-334", "B", doi="10.3390/batteries10050162")
    S("S11", "Configuring a greener closed-loop supply chain: A case study of an electric vehicle battery manufacturer", "Jighyasu Gaur; Mehdi Amini; Kannan Govindan", "2026 volume77(3)695-715; online2025-05-24",
      "https://www.tandfonline.com/doi/pdf/10.1080/01605682.2025.2497855",
      "Tables2/5 and section5.2, printed pp.701/705-706; source lines855-856 and1710-1755", "B", doi="10.1080/01605682.2025.2497855")
    S("S12", "BMW Group Report 2024", "BMW Group", "2025 (reporting2024)",
      "https://www.bmwgroup.com/en/report/2024/downloads/BMW-Group-Report-2024-en.pdf?page=314",
      "printed p.53 Strategic management at Group level; source lines2640-2647", "A")
    S("S13", "The Monthly Metric: Inventory Carrying Cost", "Dan Zeiger; Institute for Supply Management", "2022-01-24",
      "https://www.ismworld.org/supply-management-news-and-reports/news-publications/inside-supply-management-magazine/blog/2022/2022-01/the-monthly-metric-inventory-carrying-cost/",
      "Meaning of the Metric, four components and no consensus benchmark; lines87-96", "C")
    S("S14", "Cost Analysis and Projections for U.S.-Manufactured Automotive Lithium-ion Batteries", "Kevin Knehr; Joseph Kubal; Shabbir Ahmed; Argonne", "2024-01",
      "https://publications.anl.gov/anlpubs/2024/01/187177.pdf",
      "Objective p.3; Labor rate sensitivity pp.24-25; AppendixA2/Table19; lines744-823 and1131-1149", "B")
    S("S15", "Summary of Updates & Changes in BatPaC 5.0", "Argonne National Laboratory; hosted by NHTSA", "2022",
      "https://static.nhtsa.gov/nhtsa/downloads/CAFE/2023-NPRM-LD-2b3-2027-2035/Argonne-Databases/Documentation/BatPaC%205_2022_Summary%20of%20Updates%20%26%20Changes.pdf",
      "pp.4-5, Figure1b and accompanying EV paragraph; lines121-161", "B")
    S("S16", "Summary of Updates / Changes in BatPaC 4.0", "Argonne National Laboratory; hosted by NHTSA", "2020-10",
      "https://static.nhtsa.gov/nhtsa/downloads/CAFE/2021-NPRM-LD-2024-2026/Argonne%20Databases/Documentations/Summary%20of%20Updates%20and%20Changes%20in%20BatPaC%204%20(Oct%202020).pdf",
      "printed p.9, Figure5 row20, NMC622-G seven EV designs; source lines245-265", "B")
    S("S17", "The transition to electrified vehicles: Evaluating the labor demand of manufacturing conventional versus battery electric vehicle powertrains", "Turner Cotterman; Erica R.H. Fuchs; Kate S. Whitefoot; Christophe Combemale", "2024",
      "https://par.nsf.gov/servlets/purl/10522396",
      "Author manuscript March24,2024; section5.3/Figures5-6 pp.18-22; publisher Energy Policy188 article114064", "B",
      access="AUTHOR_MANUSCRIPT_FULLTEXT_VERIFIED; PUBLISHER_403", doi="10.1016/j.enpol.2024.114064")
    S("S18", "Production Process of Battery Modules and Battery Packs, 5th edition", "PEM RWTH Aachen University and VDMA", "2026-02 imprint (URL2026-03)",
      "https://vdma.eu/documents/34570/35405938/Production%2BProcess%2Bof%2BBattery%2BModules%2Band%2BBattery%2BPacks%2B%282026-03%29.pdf/c0b5ed59-8713-074d-5db2-fab4fee69410?filename=Production+Process+of+Battery+Modules+and+Battery+Packs+%282026-03%29.pdf",
      "Design and Operating Principle; Conventional/Modern Battery Systems; source lines107-225; ISBN978-3-947920-73-0", "B")
    evidence = []

    def E(key, source, topic, quantity, unit, scope, use, limitations, transferable=False, transfer_grade="C", kind="CONTEXT_ONLY"):
        evidence.append(dict(evidence_id=key, **sources[source], topic=topic,
                             observed_value=quantity, unit=unit, applicable_object=scope,
                             quantity_kind=kind, direct_current_instance_support=transferable,
                             transfer_grade=transfer_grade, permitted_use=use, transfer_limitations=limitations))

    E("E01", "S01", "preparation_window", "4 production release;8 material release", "weeks",
      "Bosch supplier contracts, subject to deviations", "Order visibility and financial release anchors only",
      "Not battery-specific warning time W, not risk probability; no automatic28/56-day W bounds", kind="CONTRACT_RELEASE_PERIOD")
    E("E02", "S02", "preparation_window", "few weeks; no calibrated interval", "qualitative weeks",
      "Automotive critical-part pre-launch programme", "Supports finite pre-build allocation independent of perfect forecasts",
      "2019 thesis is distinct from later2022 journal; no borrowed battery window point", kind="PROGRAMME_PREBUILD_CONTEXT")
    E("E03", "S03", "preparation_window", "positive,zero,negative detection lead time", "relative time; not a numeric range",
      "Multiple industries; classic detection framework", "Define W separately from lead and time-to-recover",
      "Warning before downstream impact can occur after upstream event; no universal battery W", kind="WARNING_TIME_DEFINITION")
    E("E04", "S04", "preparation_window", "1-2 days aging;1-2 weeks formation", "day;week",
      "Modeled CELL manufacturing before accepted cells", "Reject use as Pack assembly or B0 preparation window",
      "Cell fabrication/formation precedes purchased qualified cells; cannot add to frozen20/1/1", kind="CELL_PROCESS_TIME_NOT_W")
    E("E05", "S04", "preparation_window", "5 minutes per pack per station;5 stations", "minute/pack/station",
      "Baseline100-kWh NMC811-G assembly model", "Local pack assembly takt context only",
      "Station rate is not end-to-end elapsed production lead or risk warning W", kind="MODELED_STATION_RATE")
    E("E06", "S05", "production_capacity", "250000+250000=500000", "MEB battery systems/year",
      "Braunschweig2021 expanded full-ramp capability", "Observable annual nameplate systems scale",
      "First-stage lines reported fully loaded; no dated spare allocation or current-source294 replacement", kind="NAMEPLATE_CAPACITY")
    E("E07", "S06", "production_capacity", "up to300000 across2 lines", "HV batteries/year",
      "Leipzig2024 ramp-up", "Independent OEM nameplate reference",
      "Annual capability is not realized output or pre-window reserve; no calendar-day division", kind="NAMEPLATE_CAPACITY")
    E("E08", "S07", "production_capacity", "capacity676;production516;utilization76.33%", "GWh/year;percent",
      "CATL2024 aggregate battery systems", "Distinguish capacity,output and utilization empirically",
      "Multiple plants/products and energy units;1-utilization not allocable Pack reserve", kind="AGGREGATE_OPERATING_DATA")
    E("E09", "S04", "production_capacity", "500000;320 operating days;3x8hour shifts", "packs/year;operating days/year;hour",
      "Modeled100-kWh baseline plant", "Internal engineering-model denominator only",
      "Not an observed current plant calendar or supply commitment", kind="MODEL_BASELINE_CAPACITY")
    E("E10", "S08", "transportation_capacity", "2 trucks;8km round trip;up to12 trips/truck/day", "truck;km;round trip/day",
      "Cell/module warehouse-to-battery-hall shuttle Leipzig2024", "Transport-resource accounting example",
      "Not T1 Pack to OEM; payload and booked-loads unknown; no F_pre in Pack/day", kind="OBSERVED_SHUTTLE_OPERATION")
    E("E11", "S09", "transportation_capacity", "around240 modules/day;840 PHEV and670 BEV storage slots", "module/day;battery slot",
      "Bremen logistics sequencing center2022", "Handling/storage observations, JIT/JIS context",
      "Modules not Packs; slots not trips; actual normal work not spare allocation", kind="HANDLING_AND_STORAGE_NOT_SPARE_TRANSPORT")
    E("E12", "S04", "processing_cost", "170000 module+150000 pack labor hours over500000 packs;25/hour", "worker-hour/year;USD/worker-hour",
      "BatPaC2022 baseline manufacturing components", "Derived0.64 worker-hour/pack and16 USD direct-labor component",
      "Not full incremental cost; excludes purchased non-cell items and other expenses; not elapsed cycle", kind="MODEL_LABOR_COMPONENT")
    E("E13", "S04", "processing_cost", "Method2 purchases cells; deducts cell-only labor/capital/area", "account structure",
      "Table9.11 external cell procurement", "Prevent double accounting and isolate non-cell conversion bundle",
      "Requires compatible product design and purchase boundary; cannot force current kit to literal cells", kind="COST_DECOMPOSITION_METHOD")
    E("E14", "S14", "processing_cost", "25 baseline;50 sensitivity", "2023 USD/worker-hour",
      "US modeled battery plant labor-rate experiment", "Documented labor sensitivity anchors",
      "Not an observed wage range or pure Pack fee; cannot blindly combine with another model version", kind="MODEL_SENSITIVITY_NOT_EMPIRICAL_INTERVAL")
    E("E15", "S15", "processing_cost", "Pack108;cell76;ratio27/19", "USD/kWh;dimensionless",
      "100-kWh NMC811-G EV example,250000 packs/year", "Reverify frozen normalized value ratio only",
      "Rounded model totals include profit/warranty; difference includes ancillary items, not pure processing", kind="MODEL_TOTAL_VALUE_RATIO")
    E("E16", "S16", "processing_cost", "1.44,1.40,1.36,1.34,1.57,1.37,1.30", "Pack/cell value ratio",
      "Seven different NMC622-G EV designs", "Reverify legacy model-design envelope1.30..1.57",
      "Not probability/confidence bounds for one design, not incremental processing ratio", kind="CROSS_DESIGN_MODEL_ENVELOPE")
    E("E17", "S10", "transport_cost", "200 per pack per transport;1000km;90% payload", "USD/pack/trip;km;percent",
      "Second-life traction Pack offers incl ADR transport and packaging", "Other-lifecycle monetary reference, not selected B0 cost",
      "Price year/tax not specified; unknown new-Pack lane, load, condition and pricing; cannot infer linear distance tariff", kind="SECOND_LIFE_QUOTE_BASED_ESTIMATE")
    E("E18", "S12", "holding_cost", "12%", "annual pre-tax Group WACC",
      "BMW2024 Group capital-performance metric", "Possible explicit opportunity-capital proxy anchor",
      "Not T1 funding rate or all-in battery holding; no storage,insurance or obsolescence component", kind="CORPORATE_CAPITAL_RATE_NOT_HOLDING")
    E("E19", "S11", "holding_cost", "3%", "per model period; calendar period not identified",
      "Arfat Auto executive parameter estimates, Table5", "Preserve reported rate and reject per-day/per-year re-interpretation",
      "Chemistry/product match unestablished; IH defined per-period, not annualized; no current node-specific value", kind="CASE_ESTIMATE_WITH_PERIOD_GAP")
    E("E20", "S13", "holding_cost", "20-30% target; no consensus benchmark", "source inventory-cost percentage; basis not matched",
      "General procurement carrying-cost discussion", "Cost-category checklist only, including WIP",
      "Not automotive-battery empirical holding interval; incompatible denominators cannot be pooled", kind="GENERIC_COST_CONTEXT")
    E("E21", "S04", "holding_cost", "15% of annual variable cost", "working-capital STOCK/annual-cost ratio",
      "Modeled plant working capital", "Prevent mistaking capital requirement for holding rate",
      "Not15% annual inventory holding, and not extra charge on all already-paid Pack material", kind="WORKING_CAPITAL_STOCK_NOT_HOLDING_RATE")
    E("E22", "S17", "processing_cost", "cell work separated from module/pack work", "worker-hours; no imported numeric B0 rate",
      "Energy Policy2024, author manuscript", "Labor-content/cycle-time distinction and sensitivity caveat",
      "Manuscript verified; publisher403; no private raw firm data available for current case", kind="ACADEMIC_SCOPE_CHECK")
    E("E23", "S18", "processing_cost", "cells+electrical/mechanical/thermal components -> functional Pack", "qualitative process structure",
      "PEM/VDMA5th-edition2026", "Validate missing non-cell purchased items in cost boundary",
      "No current-case price or cycle window; no alteration to frozen10/6/4 BOM", kind="PROCESS_BOUNDARY_NOT_NUMERIC_COST")

    with (OUT/"source_registry.json").open("x", encoding="utf-8") as file:
        json.dump(sources, file, ensure_ascii=False, indent=2)
    table("preparation_window_evidence.csv", [e for e in evidence if e["topic"] == "preparation_window"])
    table("production_capacity_evidence.csv", [e for e in evidence if e["topic"] == "production_capacity"])
    table("transportation_capacity_evidence.csv", [e for e in evidence if e["topic"] == "transportation_capacity"])
    table("evidence_quality_and_transferability.csv", evidence)
    costs = []
    for key, amount, currency, unit, price_year, materials, incremental, tax, correction in [
        ("E12", "16 derived direct-labor component;0.64 worker-hour/pack", "USD", "USD/Pack", "NULL_MODEL_VERSION2022_NOT_EXPLICIT_PRICE_BASE", False, "DIRECT_LABOR_ONLY_NOT_FULL_INCREMENT", "NULL", "Need wage/material/account index before transfer; no adjustment performed"),
        ("E13", "NULL", "NOT_SPECIFIED", "cost decomposition", "NOT_APPLICABLE", "CELL_PURCHASE_SEPARATE", "METHOD_NOT_AMOUNT", "NULL", "Use compatible same-version prices and product"),
        ("E14", "25 baseline;50 sensitivity", "USD", "USD/worker-hour", "2023", False, "LABOR_INPUT_ONLY", "NULL", "2023 real-dollar study; other years need compatible index"),
        ("E15", "108 Pack;76 cells", "USD", "USD/kWh", "NULL_MODEL_VERSION2022", True, False, "NULL", "Same-example ratio usable as proxy; no FX/index conversion done"),
        ("E16", "1.30..1.57 ratio", "dimensionless", "ratio", "NULL_MODEL_VERSION2020", True, False, "NULL", "Not a price index or confidence interval; do not mix design/currency baselines"),
        ("E17", "200", "USD", "USD/Pack/transport", "NULL_QUOTE_DATE_NOT_REPORTED", False, "BUNDLED_FREIGHT_AND_PACKAGING_NOT_ADVANCE_INCREMENT", "NULL", "Need fresh-lane quote, condition/route/load, FX and price-year evidence"),
        ("E18", "0.12", "NOT_APPLICABLE_RATE", "1/year", "2024 reporting year", "VALUE_BASE_REQUIRES_DEFINITION", "CAPITAL_OPPORTUNITY_RATE_ONLY", "PRE_TAX_RATE", "No inflation correction applied; inventory value and funding account must match"),
        ("E19", "0.03", "NOT_APPLICABLE_RATE", "1/model-period, calendar length NULL", "NULL", "VALUE_BASE_MUST_BE_MATCHED", "CASE_RATE_NOT_LOCAL_HOLDING", "NULL", "Cannot annualize without period and original-value basis"),
        ("E20", "20..30 quoted percentage", "NOT_APPLICABLE_RATE", "source inventory-cost percentage; not matched annual basis", "2022 article; data reference mixed", "NOT_APPLICABLE", "GENERIC_NOT_LOCAL", "NULL", "Not adopted as numerical battery holding interval"),
        ("E21", "0.15", "NOT_APPLICABLE_RATIO", "working capital/annual variable cost", "NULL_MODEL_VERSION2022", "MATERIAL_COST_PART_OF_DENOMINATOR", False, "NULL", "Do not use as annual holding rate"),
        ("E22", "NULL", "NOT_APPLICABLE", "worker-hour scope", "2024 paper, mixed inputs", False, "NOT_A_PRICE", "NULL", "No numeric cost transfer"),
        ("E23", "NULL", "NOT_SPECIFIED", "process boundary", "2026 guide, no price", "NON_CELL_ITEMS_MUST_BE_COSTED", "NOT_A_PRICE", "NULL", "No current-case cost assigned"),
    ]:
        e = next(e for e in evidence if e["evidence_id"] == key)
        costs.append(dict(**e, amount=amount, currency=currency, cost_unit=unit, price_year=price_year,
                          tax_inclusion=tax, includes_cell_material_value=materials,
                          is_incremental_cost=incremental, price_or_scope_adjustment=correction,
                          B0_coefficient_assigned=False))
    table("buffer_cost_evidence.csv", costs)
    print(json.dumps(dict(unique_sources=len(sources), evidence_rows=len(evidence), cost_rows=len(costs))))


if __name__ == "__main__":
    main()
