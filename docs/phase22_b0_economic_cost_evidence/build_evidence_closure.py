"""Build the evidence register and design-only reports; never construct a model."""
import csv
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
PREV = ROOT / "docs/phase22_b0_economic_objective"
DEST = OUT / "sources"
CPI = F(313689, 304702)
FX = F(10824, 10000)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_out(name, records):
    with (OUT / name).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def text_out(name, value):
    with (OUT / name).open("x", encoding="utf-8") as stream:
        stream.write(value.strip() + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value):
    return format(float(value), ".12g")


def main():
    retrieval = json.loads((OUT / "source_retrieval_log.json").read_text(encoding="utf-8"))
    retrieval += json.loads((OUT / "additional_retrieval_log.json").read_text(encoding="utf-8"))
    raw_url = {r["source_id"]: r["url"] for r in retrieval}
    sources = []

    def source(key, title, author, year, url, locator, status, scope, raw=None, limitation="Not current-case direct financial evidence"):
        path = DEST / (raw or (key + ".pdf"))
        sources.append(dict(source_id=key, title=title, author_or_institution=author,
            publication_year=year, original_link=url, page_or_paragraph=locator,
            access_date="2026-12-01", current_verification=status,
            local_original=str(path.relative_to(OUT)) if path.is_file() else "NULL",
            original_sha256=sha(path) if path.is_file() else "NULL", applicable_scope=scope,
            transfer_limitation=limitation, is_current_case_financial_observation=False))

    source("XLSB", "Original automotive production network workbook", "Original case dataset", "2020 filename; price year unknown",
        "LOCAL_ORIGINAL", "12 exact sheet headers and raw records; see baseline_reinspection.json", "REREAD_ALL_12_SHEETS_HASH_VERIFIED",
        "Current-case physical quantities; no prices/currency/payment terms", raw="__none__")
    sources[-1].update(local_original=str(ROOT.parent / "2020_dataset_OfAutomotiveProductionNetwork.xlsb"),
                       original_sha256=json.loads((OUT / "baseline_reinspection.json").read_text(encoding="utf-8"))["workbook_sha256"])
    source("FORMAL", "Frozen Phase2.2 prices, grids and Direct objective", "Project frozen archive", "2026-11-10",
        "LOCAL_ORIGINAL", "formal_cost_grid.csv;formal_budget_grid.csv;direct_diagnostics.py:47-79;design.py:162-182",
        "SOURCE_CONTENT_AND_PREVIOUS_HASH_CHAIN_VERIFIED", "Normalized proxy endpoint capital coefficients, not enterprise money", raw="__none__")
    sources[-1].update(local_original="../../artifacts/v25_phase22_20261110_222857/formal_cost_grid.csv",
                       original_sha256=sha(ROOT / "artifacts/v25_phase22_20261110_222857/formal_cost_grid.csv"))
    source("ANL22", "A Manual for BatPaC v5.0, ANL/CSE-22/1", "Knehr; Kubal; Nelson; Ahmed / Argonne", "2022",
        raw_url["ANL22"], "printed pp106-107 Tables9.4/9.6;pp116-121 Tables9.9-9.12;section9.6.4",
        "ORIGINAL_PDF_AND_RELEVANT_TEXT_VERIFIED", "Engineering plant model; unit cost and purchased-cell accounting")
    source("ANL24", "Cost Analysis and Projections for U.S.-Manufactured Automotive Lithium-ion Batteries, ANL/CSE-24/1",
        "Knehr; Kubal; Ahmed / Argonne", "2024-01", raw_url["ANL24"], "printed p3 price basis;pp24-25 labor sensitivity/footnotes; p36 Table19",
        "ORIGINAL_PDF_AND_RELEVANT_TEXT_VERIFIED", "2023-dollar U.S. engineering cost projections, not actual marginal plant costs")
    source("BP5", "Summary of Updates & Changes in BatPaC 5.0", "Argonne / NHTSA original host", "2022",
        raw_url["BP5"], "pp4-5 Figure1b and EV paragraph", "ORIGINAL_PDF_AND_FIGURE_TEXT_VERIFIED",
        "Rounded 100kWh EV engineering cell/pack value comparison; price base year not explicit")
    source("BP4", "Summary of Updates / Changes in BatPaC 4.0", "Argonne / NHTSA original host", "2020-10",
        raw_url["BP4"], "p9 Figure5 row20, seven designs", "ORIGINAL_PDF_AND_TABLE_VERIFIED",
        "Legacy cross-design ratios, retained for provenance only, outside preferred publication years")
    source("FRANK24", "Understanding the Economics of Aged Traction Batteries: Market Value and Dynamics",
        "Frank; Preussner; Soldan Cattani; Frieges; Heimes; Kampker", "2024-05-14", raw_url["FRANK24"],
        "p14, section4 paragraph before Figure8", "ORIGINAL_PDF_AND_RELEVANT_TEXT_VERIFIED",
        "Second-life battery quote-based transport: Germany,1000km,90%payload,ADR and packaging")
    source("BMW24", "BMW Group Report 2024", "BMW Group", "2025;reporting2024", raw_url["BMW24"],
        "printed p53, Strategic management at Group level", "ORIGINAL_PDF_AND_RELEVANT_TEXT_VERIFIED",
        "Group pre-tax WACC; opportunity capital, not inventory borrowing quote")
    source("CATL25", "Global Offering prospectus / Appendix I Accountants' Report", "CATL; accountants' report", "2025-05",
        raw_url["CATL25"], "Appendix I pI-73, borrowings note; pI-60 inventory categories; PDF439 and426",
        "ORIGINAL_PDF_AND_RELEVANT_TEXT_VERIFIED", "Group 2024 borrowings effective annual interest range; diverse borrowing instruments")
    source("THOMSEN25", "From mine to manufacturer: Assessing transport impacts in the battery supply chain",
        "Jesper Frost Thomsen; Simon Lux", "2025", raw_url["THOMSEN25"], "section2.5 Impact parameters; transport data/method references",
        "ORIGINAL_INSTITUTIONAL_PDF_VERIFIED", "Multi-stage raw-material/cell logistics; not matched T1-OEM Pack marginal freight")
    source("KIM26", "Cost figures for road freight transport, Table9, update2026", "Panteia for KiM / Netherlands transport ministry", "2026-05-28",
        raw_url["KIM26"], "PDFp8: Trekker+oplegger,Overige goederen,2024 column", "ORIGINAL_GOVERNMENT_PDF_AND_TABLE_VERIFIED",
        "2024 Dutch general-goods tractor-semitrailer carrier average cost; no battery-specific tariff")
    source("BUND25", "Exchange rate statistics,17February2025", "Deutsche Bundesbank", "2025-02-17", raw_url["BUND25"],
        "printed p26: Germany,EUR1=USD,annual average2024", "ORIGINAL_CENTRAL_BANK_PDF_AND_TABLE_VERIFIED",
        "2024 annual average EUR/USD conversion only; not customer transaction FX")
    source("BNEF24", "Lithium-Ion Battery Pack Prices See Largest Drop Since2017,Falling to$115/kWh", "BloombergNEF;Evelina Stoikou's team",
        "2024-12-10", "https://about.bnef.com/insights/commodities/lithium-ion-battery-pack-prices-see-largest-drop-since-2017-falling-to-115-per-kilowatt-hour-bloombergnef/",
        "Figure1 and opening/global-versus-BEV paragraphs; original battery11.jpg visually inspected",
        "ORIGINAL_HTML_AND_ORIGINAL_FIGURE_VERIFIED", "Global volume-weighted multi-application price survey,343data points; real2024USD",
        raw="BNEF24.html")
    source("BLS", "CPI-U annual and semi-annual indices", "U.S.Bureau of Labor Statistics", "2024 observations; current official table",
        "https://www.bls.gov/regions/mid-atlantic/data/ConsumerPriceIndexAnnualandSemiAnnual_Table.htm",
        "CPI-U,U.S.city average,all items,annual averages2023 and2024", "ORIGINAL_WEB_TABLE_VERIFIED_BROWSER;DIRECT_HTTP403_NOT_BYPASSED",
        "General U.S.purchasing-power conversion; not battery-price or wage-specific inflation", raw="__none__")
    source("ISM22", "The Monthly Metric: Inventory Carrying Cost", "Dan Zeiger / Institute for Supply Management", "2022-01-24",
        "https://www.ismworld.org/supply-management-news-and-reports/news-publications/inside-supply-management-magazine/blog/2022/2022-01/the-monthly-metric-inventory-carrying-cost/",
        "Meaning of the Metric,capital/service/risk/storage paragraphs; no-consensus paragraph",
        "ORIGINAL_WEB_ARTICLE_VERIFIED_BROWSER;HTTP200_CACHE_HAS_NO_ARTICLE_TEXT",
        "Accounting categories only; broad percentages lack matched battery state/time definition", raw="__none__")
    source("GAUR25", "Configuring a greener closed-loop supply chain: EV battery manufacturer case", "Gaur;Amini;Govindan",
        "online2025;issue2026", "https://www.tandfonline.com/doi/pdf/10.1080/01605682.2025.2497855",
        "Prior E19:Tables2/5;pp701/705-706;current original PDF/fulltext403", "NOT_REVERIFIED_ORIGINAL_ACCESS_DENIED",
        "Previous3%model-period input NOT admitted in this closure", raw="__none__")
    csv_out("economic_cost_source_register.csv", sources)
    source_by_id = {r["source_id"]:r for r in sources}
    old = read_csv(PREV / "economic_cost_ledger.csv")
    old_by_id = {r["parameter_id"]:r for r in old}
    evidence = []

    def ev(key, parameter, sid, value, unit, grade, scope, formula="NONE", converted="NULL", converted_unit="NULL",
           price_year="NULL", transfer="Not current-case actual cost; no automatic formal-model assignment",
           status="VERIFIED", legacy="NULL", usable=False, derived=False):
        src = source_by_id[sid]
        evidence.append(dict(evidence_id=key, parameter_id=parameter, legacy_ledger_id=legacy,
            legacy_original_value=old_by_id[legacy]["value"] if legacy in old_by_id else "NULL", source_id=sid,
            original_link=src["original_link"], author_or_institution=src["author_or_institution"], publication_year=src["publication_year"],
            page_or_paragraph=src["page_or_paragraph"], original_value=value, original_unit=unit, original_price_base_year=price_year,
            conversion_formula=formula, converted_value=converted, converted_unit=converted_unit,
            target_price_year="2024" if converted != "NULL" and "USD_2024" in converted_unit else "NULL",
            applicable_scope=scope, evidence_grade=grade, derived_from_other_company_or_model=derived,
            verification_result=status, transfer_limitations=transfer, current_case_model_value="NULL",
            can_enter_current_real_budget=False, usable_as_standalone_reference=usable))

    proxy_map = {"LEGACY_R":"BP5", "LEGACY_RANGE":"BP4", "REF_LABOR":"ANL22", "REF_FREIGHT":"FRANK24",
                 "REF_WACC":"BMW24", "REF_HOLD3":"GAUR25", "REF_WC15":"ANL22"}
    for row in old:
        key = row["parameter_id"]
        sid = proxy_map.get(key, "FORMAL" if key.startswith("LEGACY") else "XLSB")
        grade = {"PROXY":"INDUSTRY_PROXY", "SCENARIO_ASSUMPTION":"SCENARIO"}.get(row["classification"], row["classification"])
        value, status = row["value"], "ORIGINAL_SOURCE_RECHECKED"
        if key == "REF_HOLD3":
            grade, value, status = "NULL", "NULL", "UNVERIFIED_CURRENT_ACCESS403;PREVIOUS_REPORTED_3_PERCENT_NOT_ADOPTED"
        if row["value"] == "NULL":
            status = "ORIGINAL_FIELDS_CHECKED_NO_MATCHED_MONETARY_DATA"
        ev("L_"+key, key, sid, value, row["unit"], grade, row["scope"],
           formula=row["derivation_formula"], transfer=row["double_counting_risk"]+";"+row["future_admission"],
           status=status, legacy=key, derived=row["derived"] == "True")

    ev("E_CELL24", "cell_price_per_kWh_reference", "BNEF24", "78", "USD_2024/kWh", "INDUSTRY_PROXY",
       "2024 global cell-price segment in Figure1;343survey observations across applications", converted="78", converted_unit="USD_2024/kWh", price_year="2024",
       transfer="No kit-kWh mapping or matched procurement terms; cannot set a_kit", usable=True)
    ev("E_PACK24", "pack_price_per_kWh_reference", "BNEF24", "115", "USD_2024/kWh", "INDUSTRY_PROXY",
       "2024 global TOTAL pack price,including cell segment", converted="115", converted_unit="USD_2024/kWh", price_year="2024", usable=True,
       transfer="Not BEV-only price or T1 conversion fee; source separately reports BEV pack97; never subtract global cell78 from BEV97")
    ev("E_NONCELL24", "noncell_commercial_wedge_reference", "BNEF24", "37", "USD_2024/kWh", "INDUSTRY_PROXY",
       "Same Figure1 non-cell segment;NOT pure processing marginal expenditure", formula="115-78=37", converted="37", converted_unit="USD_2024/kWh", price_year="2024",
       transfer="Aggregate commercial price wedge,not matched tolling quote;may include overhead/profit/ancillary items", usable=True, derived=True)
    ev("E_PACKCELL_RATIO24", "pack_cell_total_value_ratio_reference", "BNEF24", "115/78", "dimensionless", "INDUSTRY_PROXY",
       "Same-source/year aggregate value ratio;independent of BP5 old engineering ratio", formula="115/78", converted=number(F(115,78)), converted_unit="dimensionless",
       price_year="2024", transfer="Does not establish processing r_P or case kit design;never combine with BP5 to form a price interval", usable=True, derived=True)
    ev("E_LABOR_LOW", "wage_reference_low", "ANL24", "25", "USD_2023/worker_hour", "INDUSTRY_PROXY",
       "Authors' Aug2023 U.S.battery manufacturing estimate;report price basis2023 dollars", formula="25*(313.689/304.702)",
       converted=number(25*CPI), converted_unit="USD_2024/worker_hour", price_year="2023", usable=True,
       transfer="General CPI reporting conversion,not actual wage escalation or full conversion cost;do not combine with ANL22hours across designs")
    ev("E_LABOR_HIGH", "wage_sensitivity_high", "ANL24", "50", "USD_2023/worker_hour", "INDUSTRY_PROXY",
       "Authors' negotiation sensitivity,not observed wage maximum", formula="50*(313.689/304.702)",
       converted=number(50*CPI), converted_unit="USD_2024/worker_hour", price_year="2023", usable=True,
       transfer="Scenario endpoint in same report,not empiricalindustry confidence bound")
    ev("E_FIN24", "annual_borrowing_rate_reference", "CATL25", "1.74|5.48", "percent/year", "INDUSTRY_PROXY",
       "Same company,2024 annual snapshot effective interest across borrowings", formula="percent/100", converted="0.0174|0.0548", converted_unit="1/year", price_year="NOT_A_PRICE",
       usable=True, transfer="Corporate mixed instruments/currencies;not inventory-specific loan andnot upper/lower bound on currentcase financing;no state ownership/payment assumption")
    ev("E_WIP_CAPITAL", "borrowing_cost_capitalization_rule", "CATL25", "NULL", "accounting_rule", "INDUSTRY_PROXY",
       "AppendixI Borrowing costs policy:qualifying assets require substantial time;other borrowing costs expensed",
       transfer="Does not establish that this model's one-source-period WIP qualifies;avoid capitalized-plus-expensed duplicate financing", usable=True)
    ev("E_TRUCK24", "carrier_cost_per_vehicle_km_reference", "KIM26", "2.75", "EUR_2024/vehicle_km", "INDUSTRY_PROXY",
       "2024 Netherlands general-goods tractor+semitrailer,78000km/year,2585effectivehours,13.2tonmeanload", formula="2.75*1.0824",
       converted=number(F(275,100)*FX), converted_unit="USD_2024/vehicle_km", price_year="2024", usable=True,
       transfer="Carrier average includes fixed/operating components,not tariff or marginal protected freight;case distance/load/ADR and incremental business baselineNULL")
    ev("E_TONKM24", "carrier_cost_per_tonne_km_reference", "KIM26", "0.208", "EUR_2024/tonne_km", "INDUSTRY_PROXY",
       "Alternative normalized same vehicle/cargo/year row;not additive to vehicle-km rate", formula="0.208*1.0824",
       converted=number(F(208,1000)*FX), converted_unit="USD_2024/tonne_km", price_year="2024", usable=True,
       transfer="Load/utilization already embedded in source factor;do not divide by another assumed utilization or add vehicle-km cost")
    ev("E_CPI", "general_price_conversion_factor", "BLS", "304.702|313.689", "CPI_U_1982_84_100", "DERIVED",
       "U.S.city annual average2023/2024 allitems", formula="313.689/304.702", converted=number(CPI), converted_unit="dimensionless",
       transfer="General deflator proxy choice;cannot assign unknown cost price year", usable=True, derived=True)
    ev("E_FX", "EUR_to_USD_2024_conversion", "BUND25", "1.0824", "USD/EUR", "INDUSTRY_PROXY",
       "Central-bank annual average2024 referenceFX", converted="1.0824", converted_unit="USD/EUR", price_year="2024",
       transfer="Not an enterprise realized currency hedge or invoiceFX", usable=True)
    ev("E_ICC_SCOPE", "all_in_holding_scope_reference", "ISM22", "NULL", "accounting_categories", "INDUSTRY_PROXY",
       "Capital,service,risk,storage/handling categories;source stresses no consensus benchmark",
       transfer="Reported20-30percent broad metric not matched to battery states or sourceperiod;no all-in holding rate admitted", usable=True)
    ev("E_METHOD2", "cell_purchase_conversion_scope", "ANL22", "NULL", "accounting_method", "INDUSTRY_PROXY",
       "Method2 separates thirdparty cell cost from remaining module/Pack operations",
       transfer="Engineering account structure only;not currentcase fee or quote;requires matching plant design", usable=True)
    ev("E_PACK_COMPONENTS", "noncell_components_and_overhead_scope", "ANL24", "NULL", "accounting_method", "INDUSTRY_PROXY",
       "Table19 identifies purchased items,BMS,labor,overhead,depreciation,financing,profit,warranty",
       transfer="Whole-plant breakdown cannot isolate incremental T1 Pack processing without matched cell/Pack counterfactual", usable=True)
    csv_out("economic_cost_evidence.csv", evidence)

    ranges = []
    def interval(key, target, low, mid, high, unit, grade, ids, method, use, risk, ready=False):
        ranges.append(dict(parameter_id=key, target_parameter=target, low=low, middle=mid, high=high, unit=unit,
            evidence_grade=grade, low_evidence_grade=grade if low != "NULL" else "NULL",
            middle_evidence_grade="SCENARIO" if "midpoint" in method else grade if mid != "NULL" else "NULL",
            high_evidence_grade=grade if high != "NULL" else "NULL", evidence_ids=ids, construction_method=method,
            middle_meaning="Arithmetic design midpoint,not observed median" if "midpoint" in method else "Reference anchor only,not median" if mid != "NULL" else "NULL",
            applicable_scope=use, uncertainty_and_transfer_limits=risk, suitable_as_current_case_cost=False,
            numeric_reference_usable=ready, formal_model_assignment=False))
    for key, target, value, eid in [("R_CELL24","a_kit","78","E_CELL24"), ("R_PACK24","total_pack_value","115","E_PACK24"),
                                    ("R_WEDGE24","kP_noncell_bundle_not_pure_processing","37","E_NONCELL24")]:
        interval(key,target,"NULL",value,"NULL","USD_2024/kWh","INDUSTRY_PROXY",eid,
                 "Same source/year point;no manufactured lower/upper interval","Global commercial reference only",
                 "Kit energy/design/payment mapping absent;not a currentcase coefficient",True)
    interval("R_WAGE24","labor_input_only",number(25*CPI),number(F(75,2)*CPI),number(50*CPI),"USD_2024/worker_hour",
             "INDUSTRY_PROXY", "E_LABOR_LOW|E_LABOR_HIGH|E_CPI", "Same-report25/50endpoints;arithmetic midpoint37.5thenCPIconversion",
             "Literature model labor sensitivity,not Pack conversion cost", "Low is authors' estimate;high is scenario;midpointSCENARIO;not empiricalquantiles",True)
    interval("R_FIN24","i_fin_reference", "0.0174", "0.0361", "0.0548", "1/year", "INDUSTRY_PROXY", "E_FIN24",
             "Same2024groupborrowing range;arithmetic midpoint(0.0174+0.0548)/2", "Financing component sensitivity reference only",
             "Mixed instruments;midpointSCENARIO;not rate for specific inventory/state/currency",True)
    interval("R_TRUCK24","kF_vehicle_km_reference", "NULL", number(F(275,100)*FX), "NULL", "USD_2024/vehicle_km",
             "INDUSTRY_PROXY", "E_TRUCK24|E_FX", "Single vehicle/cargo/year point converted at2024averageFX",
             "General freight cost reference", "Not marginal tariff;case distance,numberofPacks,ADR and handlingNULL",True)
    interval("R_TONKM24","kF_tonne_km_reference", "NULL", number(F(208,1000)*FX), "NULL", "USD_2024/tonne_km",
             "INDUSTRY_PROXY", "E_TONKM24|E_FX", "Alternative same-source point,not summedwithvehiclekm",
             "General freight cost reference", "Case mass/distanceNULL;not a currentcase quote",True)
    for key, target, unit in [("R_A_CASE","a_kit","USD_2024/kit"), ("R_KP_CASE","kP_incremental","USD_2024/Pack"),
                              ("R_KF_CASE","kF_incremental","USD_2024/Pack"), ("R_HC","hC","USD_2024/(kit*source_period)"),
                              ("R_HT","hT","USD_2024/(Pack*source_period)"), ("R_HO","hO","USD_2024/(Pack*source_period)"),
                              ("R_HW","hW","USD_2024/(Pack_equivalent*source_period)"), ("R_HV","hV","USD_2024/(Pack*source_period)"),
                              ("R_HU","hU","USD_2024/(kit*source_period)"), ("R_B_CASE","B_prepare","USD_2024"),
                              ("R_PERIOD","source_period_days","day/source_period"), ("R_ENERGY","kit_energy","kWh/kit")]:
        interval(key,target,"NULL","NULL","NULL",unit,"NULL","L_A_a|L_C_kP|L_E_kF|E_FIN24",
                 "No compatible complete case evidence;retainNULL", "Case coefficient not populated",
                 "Cannot bridge unit/ownership/incremental scope by arbitrary filling")
    csv_out("economic_parameter_ranges.csv", ranges)

    budgets = []
    for fraction in (F(0), F(1,4), F(1,2), F(1), F(2)):
        budgets.append(dict(budget_scenario_id="BETA_"+str(fraction).replace("/","_"), budget_type="PARAMETRIC_SCENARIO_NOT_ENTERPRISE_BUDGET",
            evidence_grade="SCENARIO", beta=str(fraction), formula="B=beta*a*D;D=3003", D=3003,
            reference_meaning="Material-value expenditure for D kits;not complete-service threshold",
            B_USD_2024="NULL", a_case_USD_2024_per_kit="NULL", executable=False,
            source="Original demands+BOM for D;beta is disclosed design assumption", selection_rule="Coarse dyadic scale fixed without solving or viewing newQ",
            held_fixed="Samecostaccount,physicalresources,Omega,A_Q;varyonlyB;notlegacyrK",
            possible_config_change="NOT_COMPUTED;mustcertifyR0_R1andglobalcost/servicefrontier",
            admission="Completecoherentcostvector+allphysicalinstancegates+humanreviewrequired"))
    csv_out("economic_budget_scenario_design.csv", budgets)

    text_out("economic_cost_unit_conversion.md", UNIT_TEXT)
    text_out("material_state_cost_accounting.md", ACCOUNT_TEXT)
    text_out("evidence_gap_analysis.md", GAP_TEXT)
    text_out("model_implementation_readiness.md", READINESS_TEXT)
    decision = dict(task="Phase2.2 Economic Cost Evidence Closure", date="2026-12-01", objective_A_unchanged=True,
        primary_objective="Maximize worst-case on-time service under preparation expenditure budget",
        secondary_objective="Minimize same preparation expenditure at certified primary optimum;noepsilon",
        REAL_CASE_COST_IDENTIFIABILITY="BLOCK_NO_MATCHED_CASE_FINANCIAL_OBSERVATIONS",
        INDUSTRY_PROXY_COST_IDENTIFIABILITY="PARTIAL_VALUE_FINANCE_AND_FREIGHT_REFERENCES;NOT_COMPLETE_VECTOR",
        PREPARATION_COST_COMPLETENESS="BLOCK_INCREMENTAL_PROCESSING_FREIGHT_AND_INCLUSION_SCOPE",
        HOLDING_COST_IDENTIFIABILITY="BLOCK_ALL_IN_STATE_RATES;PARTIAL_FINANCING_REFERENCE",
        PIPELINE_COST_IDENTIFIABILITY="BLOCK_OWNERSHIP_PAYMENT_AND_PERIOD_MAPPING;PHYSICAL_EXPOSURE_DERIVABLE",
        DOUBLE_COUNTING_RESOLVED="CONDITIONAL_ACCOUNTING_MATRIX_DEFINED;NUMERIC_ACCOUNT_NOT_CLEARED",
        REAL_BUDGET_IDENTIFIABILITY="BLOCK_NO_ENTERPRISE_AUTHORIZED_BUDGET",
        PARAMETRIC_BUDGET_FEASIBILITY="CONDITIONAL_NORMALIZED_DESIGN;NO_NUMERICAL_EXECUTION_APPROVAL",
        OBJECTIVE_A_IMPLEMENTATION_READINESS="BLOCK_NUMERIC_COST_AND_PHYSICAL_INSTANCE_GATES",
        MODEL_IMPLEMENTATION_READINESS="BLOCK",
        SOLVER_EXECUTION_AUTHORIZED=False,
        real_economic_model="BLOCK", industry_proxy_model="BLOCK_COMPLETE_NUMERIC_INSTANCE;PARTIAL_REFERENCES",
        parametric_scenario_model="CONDITIONAL_DESIGN_ONLY", physical_resource_model="CONDITIONAL_BENCHMARK;NOT_ECONOMIC_SUBSTITUTE",
        legacy_ledger_rows_reviewed=36, original_ledger_source_hashes_verified=36,
        original_current_case_sheets_reread=12, source_count=len(sources), evidence_rows=len(evidence), parameter_range_rows=len(ranges),
        observed_case_financial_parameters=0, original_reported_3percent_reverified=False,
        old_cost_value_overwrites=0, NULLs_imputed_as_zero=0, newly_fitted_parameters=0,
        shared_currency_target="USD_2024", shared_time_target="source_period;days_per_periodNULL",
        kit_kWh=None, actual_economic_budget=None,
        annual_rate_not_all_in_holding=True, price_wedge_not_pure_processing=True,
        FX_reference="2024annual1EUR=1.0824USD;Bundesbank", CPI_ratio_exact=str(CPI),
        currency_unit_does_not_create_case_transfer_validity=True,
        protected_existing_inputs=1673, formal_model_modifications=0, formal_data_modifications=0,
        BOM_modifications=0, uncertainty_modifications=0, L1_L2_L3_modifications=0, CCG_modifications=0,
        gurobi_environment_initializations=0, gurobi_calls=0, optimize_calls=0, ML_fits=0,
        formal_experiments=0, auto_merge=False, stop_state="AWAITING_HUMAN_REVIEW")
    text_out("economic_cost_evidence_decision.json", json.dumps(decision, ensure_ascii=False, indent=2))
    print(json.dumps(dict(sources=len(sources), evidence_rows=len(evidence), legacy_reviewed=36,
                         ranges=len(ranges), decision=decision["MODEL_IMPLEMENTATION_READINESS"])))


UNIT_TEXT = r"""
# 统一货币、物料、时间及成本归属口径

本轮目标货币为**2024年美元（USD_2024）**，不是假称原案例价格为2024美元。货币口径一致只完成可比性的一部分，不能补出kit能量、路线、产权、付款或增量成本。原数据源期的日长仍NULL，不擅自作一天。没有满足转换前提的值不进入同一费用向量。

## 1. 已核验的转换

|项|原始值/来源|转换公式|结果及使用边界|
|---|---|---|---|
|美元价格基期|BLS CPI-U全城市全项目年平均，2023=304.702、2024=313.689|USD_2024=USD_2023×313.689/304.702|系数约1.02949439124，精确分数见JSON；一般购买力代理，不是电池价格或工资专用指数|
|ANL24劳动输入|25/50 USD_2023/工时，printed pp24–25|分别乘上述系数|约25.7373597810 / 51.4747195621 USD_2024/工时；37.5的中点约38.6060396715，仅设计中点，不是工资中位数|
|欧元兑美元|Bundesbank 2025-02-17汇率统计p26，2024年平均1EUR=1.0824USD|EUR_2024金额×1.0824|同年转换，无再乘CPI；不是企业实际结汇价|
|道路承运人成本|KiM/Panteia 2026表9 PDFp8，2024一般货物牵引车+半挂：2.75EUR/车公里|2.75×1.0824|2.9766 USD_2024/车公里；承运人平均费用，不是本案报价或边际费用|
|另一运价单位|同车/货物/年份，0.208EUR/吨公里|0.208×1.0824|0.2251392 USD_2024/吨公里；与车公里系数二选一，不叠加|
|商业价值参考|BNEF2024原Figure1：Cell78、完整Pack115、非Cell段37|115−78=37；115/78|同一图、real2024USD/kWh；不得把115当作非Cell费用，也不得与单独BEV97混算|

原始链接、页码、原始单位和迁移限制见`economic_cost_source_register.csv`和`economic_cost_evidence.csv`。CPI原网页通过浏览工具核验；直接HTTP403未绕过。下载PDF、原HTML和BNEF原图逐文件记录SHA256；网页返回200但没有正文的ISM缓存不当作正文证据，相关会计描述以已核验原网页为准。

## 2. 未完成的单位桥接

一kit=(10,6,4)三组件数量，转1Pack；不是单个物理Cell。若未来审定每kit为E kWh且价值边界一致，a_kit=v_cell,kWh×E。当前E=NULL，不能把78USD/kWh直接写成78USD/kit，也不能未经授权把工程100kWh例子移植到本案。

由车公里转Pack费需kF=(c_vehiclekm×适当归属的路线公里+独立且未含费用)/实际承运Pack数；由吨公里转Pack费需c_tkm×Pack吨重×路线公里。两式只在相应费用范围匹配时适用，不能同时相加。源吨公里系数已嵌入其平均利用率，不再随意除以90%或另一载重率。距离、质量、包装体积、装载批量、回程归属、ADR增量、本案正常业务反事实均未齐，kF_case仍NULL。

年融资率i为1/年；如果另行声明简单应计、拥有并预付该资产、每源期d天，则h_fin,n=i×V_n×d/365，单位USD_2024/(状态单位·源期)。该日计息约定是情景，不是由年有效利率披露证明的合同条款。若合同采用有效复利，则对明确持有天数d用V[(1+i)^(d/365)−1]，不得与简单应计混用。未知d、V、付款与融资比例时不输出数值h。名义借款率不是实际年持有总费，也不通过CPI调整成“实际利率”。

## 3. 严禁的合并

ANL22的0.64工时/Pack及16模型美元人工只属于其特定工程基准，价格年份未明，不自动做CPI转换；不与ANL24另一版本工资拼成新Pack成本。BP5的76/108工程值与BNEF2024的78/115商业值保持独立，两者差异不组成行业成本上下界。Frank2024的200美元/Pack没有明确交易价格基年，保留原单位而统一价格值为NULL；不按出版年硬定基期。旧3%/模型期本轮未重验全文，也无源期映射，保持未采用。

利率、价格、工资和运费是不同参数；本轮只是统一合格参考的报告单位，**没有将它们混装成一套可运行企业费用向量**。需要情景赋值、权属或成本包含范围假设的步骤必须显式标SCENARIO；目前正式模型参数未赋值。
"""

ACCOUNT_TEXT = r"""
# 物料状态与增量准备支出归属矩阵

保持A及其服务优先、同账户支出次目标不变。预算采用待审定的新增准备支出/承诺账户，而非生命周期净损失、利润、峰值现金或营运资本存量。WACC机会资本与实际付息分账；缺资料时不设默认0。

\[
G_{prepare}=aN+k_PP+k_FF+\sum_n h^{paid}_nH_n+K^{paid}_{extra},
\quad N=C_0+T_0+O_0,\ P=T_0+O_0,\ F=O_0.
\]

以上恒等式只在既有Free-timing的固定路径、无期前消费/报废、零跨τ管道等前提下成立。原始三组件10/6/4按BOM扣减；τ前共同u/p/f不按风险分别安排，L1隔离累计放行、L2/L3风险后能力不变。

|状态/事件|互斥物理归属|价值与费用|需要核验及重复风险|
|---|---|---|---|
|Cell/kit库存C|PROD未投产组件；投产即扣除|新增材料取得aN一次；实际期间费用hC H_C|原普通库存93kit不自动免费纳入RSP-C；产权/既付款金额NULL；kit与逐组件费二选一|
|Pack加工在制W|已扣组件，未完成Pack|材料本金转W；新增加工kP P；必要且独立的实际融资|未完成不得计T；成品售价与材料本金不能重复购入；资本化融资与期间付息不能重复|
|T1 Pack库存T|完工后且未发运|转入材料+实际增加的加工价值；真实期间费hT H_T|完整Pack报价若已含取得本金，不再加a；生产能力配额不是加工费|
|运输在途V|发运时扣T，未到达O|运费kF F一次；在途占资按产权/付款范围|到货前不得计OEM可用库存；运价所含保险/包装/利息不另算；车/吨公里二选一|
|OEM Pack库存O|到达且A_Q可用，τ=0⁻完成才注入|物料价值转移；真实OEM期间费hO H_O|不再购入同批本金；未验收不得假装可用；不自加验收时长或最低驻留|
|补充上游管道U|取得后至组件到达前|H_U=20N的物理暴露；收费取决于付款/交货条件|20源期不是20天，实物在途不证明采购方已付款或借款|
|风险后追索yω|原完整网络/BOM/交期追索|不计入本账户|不得把风险后运营费用加进风险前准备支出或改变Oracle服务目标|

同一批材料的取得本金只出现一次；加工、运输、节点与管道不构成五次采购。N/P/F及互斥H记录的是不同活动或期间，而非五份独立资产。采购资产本金不是资产价值已经损失；报告不计算无证据的残值、采购收益或ROI。

固定提前期下H_U=20N、H_W=P、H_V=F是物理量关系。若费用已审且常量，可合并成(a+20hU)N+(kP+hW)P+(kF+hV)F；该共线关系不支持从总费用分别识别六个费率。WIP资本化价值可以随加工进度变化，本案分布未知，不强制成品价全程计息。CATL披露对合格资产的资本化规则只是会计方法代理，不证明一源期Pack加工属于合格资产。

ISM原文说明持有指标可能包括资本、保险、风险、存储和搬运，且无通用基准；因此任何all-in持有报价必须先拆其含项，不能再叠加借款率、WACC、仓租、保险等相同费用。BMW12%是机会资本率，CATL借款范围是实际其他企业债务融资；二者不能相加作为本案年持有率，也不能当作同一费率的低高端。

正常业务已承诺采购/加工/发运若会被保护作业替代，增量必须相对同一正常业务基线计算；当前没有该基线，不能把所有总制造成本称为边际准备支出，也不能把已有普通库存视作新增采购。取得本金与期间费用、现金承诺与机会资本、资产存量与支出流量持续分开。完整匹配总报价可替代明细，但必须证明含项、所有权、期间和不重叠；当前尚未取得。

**DOUBLE_COUNTING_RESOLVED仅为CONDITIONAL。** 已给出可验证的分账规则，并未证明一个尚不存在的数值费用向量已经清账；不凭矩阵完成就判PASS。
"""

GAP_TEXT = r"""
# 成本证据闭环与缺口分析

本轮恢复并逐项复核36条旧台账的本地原来源/哈希，重新读取原XLSB全部12表。对原金融代理追到本轮取得的原PDF或原网页；未取得原文的旧3%/模型期记录明确保留未复核状态，不沿用旧报告的“已核验”标签。详见economic_cost_evidence.csv的36条L_记录及新增E_记录。

研究轴：optimization；real-world/reproducibility；overclaimed-results；audit。没有做优化实验或更换目标函数。

|拟支持的结论|所需证据|本轮获得|仍缺证据/审查风险|
|---|---|---|---|
|本案新增Cell取得费|当前三组件10/6/4的采购/付款资料|原实物数量重新核验；BNEF同年Cell价值代理|当前价、kit能量、税及交货范围NULL；不能以行业均值冒充案例实测，Critical|
|增量Pack准备加工费|匹配工艺/辅料/成本动因及正常业务反事实|Argonne分项及Method2，独立工资敏感性；同年商业非Cell差额|商价差≠纯边际加工，旧人工分项≠完整成本；Critical|
|本案提前运输增量费|路线距离/质量/装载/ADR/合同及增量基线|原二手电池报价范围重验；新增同年通用承运人成本点+官方FX|路线/产品/成本类型不匹配，不能跨车型取min/max；Major|
|状态年持有总费|C/T/O仓储、保险、损耗、资金承担及期间|可靠会计构成；集团融资年率及WACC分别重验|节点费用差、所有权、源期日长NULL；无可迁移all-in率，Critical|
|WIP/在途真实占资|价值形成、付款、权属、借款比例与利率|物理暴露推导保留；其他企业借款与资本化规则|仅有H不等于有本案h；不能按成品全值双计，Major|
|完整经济预算|同币种/年份完整支出向量与授权金额|USD_2024转换规则、条件性β预算设计|真实B和完整数值成本仍NULL；不能报告企业最优/ROI，Critical|

## 1. 可以确认的新进展

BNEF2024原图明确同一real2024USD口径的Cell78、完整Pack115及非Cell段37 USD/kWh；原图已人工查看，旁文单列BEV97，不能混口径相减。该价格统计仍不是本案逐批报价或内部增量加工成本。

CATL2025招股书的2024借款年利率区间1.74%–5.48%已核原AppendixI pI-73。这比单用集团WACC更接近实际融资证据，但仍为其他企业、混合借款组合，不能当本案库存贷款上下界。区间中点仅是设计插值，非平均实际融资率。

KiM/Panteia2026给出2024同一通用货物牵引车/半挂的承运人成本2.75EUR/车公里、0.208EUR/吨公里；Bundesbank同年FX允许一致报告美元。它们是替代费用口径和单点，不被拼成电池路线高低区间，不能代表边际保护运费。

## 2. 没有闭合的关键缺口

没有任何当前案例财务直接观测值；原实物量OBSERVED不算财务OBSERVED。原始文件名2020也不说明采购价格年份。kit能量和期间日长均未知，金额/利率证据无法直接映射a_kit及h_n。旧3%原文403未重验，因此本轮不赋值；旧2020跨设计比值仅保留溯源，不作为2024增量费用区间。

公开行业平均通常无法给出企业特定的边际费用和保护作业反事实，继续搜集更多异质平均值不等于闭环。最小下一步不是自动训练/求解，而是人工审定：要采用哪个主体与费用账户、哪些现实未观测项可作为明示情景、是否能取得匹配总报价或内部成本动因。

## 3. 最小补充要求与优先级

Critical：a_kit或可靠能量/三组件价值映射；包含辅料且不含重复材料本金的kP；货运增量账；完整成本是否含资金/保险/仓储；真实B或明确标注的情景β；必要物理准备域及A_Q资格。若费用项确实不发生或已包含，须有适用性证据，不能用NULL=0。

Major：源期日长、付款/权属/贸易信用与融资比例、WIP资本化过程、正常作业替代范围。没有这些数据可做严格声明的简化机制边界，但不能冒称全经济成本。真实持有与管道费用依赖这些条件；生产/运输时间20/1/1不补出金融条件。

本轮没有新增或校准L1/L2/L3、风险类别、Gamma或风险轨迹。原模型、代码、BOM、正式数据、C&CG和既有结果保持不变；结果是成本证据PARTIAL，不是数值模型准入GO。
"""

READINESS_TEXT = r"""
# Free-timing B0经济成本证据与实施准入

日期2026-12-01。**目标A及其严格词典序次目标保留不变；当前完整数值模型实施仍BLOCK。** 本轮补强了同年商业价值、实际其他企业融资、运输成本和货币转换的证据链，但没有形成可直接输入本案的完整增量支出向量。

## 1. 四种路线

|路线|数据可实施性|是否可用于论文正式实验|
|---|---|---|
|真实经济预算模型|BLOCK：无本案完整成本、付款/权属和授权预算|当前不可以；不得称企业最优经济配置或现金ROI|
|行业代理参数模型|PARTIAL参考；完整数值实例BLOCK|只可在解决映射/费用范围并明确代理后使用；当前不能把零散价格拼成“校准完成”模型|
|参数化情景模型|CONDITIONAL设计：a>0的同账户归一化、明示非负增量比及β|最适合后续条件性论文路线；需人工批准完整情景域及物理实例，当前未授权实现/运行|
|物理资源约束模型|CONDITIONAL机制对照：不需货币参数但专用资源/供应/资格仍待冻结|可作为物理基准，不能替代有限经济预算主问题或声称真实剩余产能|

不重新选择A/B/C。C仅说明物理对照的资格，绝不把预算缺口藏进Pack配额。A第一层在G_prepare≤B下最大最坏按期服务；第二层固定已认证V*最小化**同一G_prepare**。无ε加权；R0/R1位置上下界与等价端点集合仍必须报告，不能以单一返回方案解释位置优势。

## 2. 参数区间和预算的准入含义

economic_parameter_ranges.csv区分：同年同源点（上下界NULL）、同研究事前情景端点及其算术中点、同公司同年度借款组合区间，以及真正缺失的本案参数。没有把不同年份、化学体系、运输车型、WACC/贷款或商价/工程成本拼成一个区间。低中高不代表经验分位数，所有案例适用标志均FALSE。

预算设计为β∈{0,1/4,1/2,1,2}，B=βaD，D=3003。β是研究者事前粗网格，不是行业预算证据；aD仅为D个kit材料价值基准，不保证形成全部可交付OEM缓冲，也不保证满服务。当前a_case=NULL，金额B_USD_2024=NULL；不从78USD/kWh硬换为kit价，不宣称预算已产生配置切换。

给定未来审定的完整成本和同一物理域，可计算C_req(v)=min{G(w):∀ω Qω(φ(w))≥v}，V(B)=max{整数v:C_req(v)≤B}。预算扩大会放松可行域，但是否换位、预算平台和绑定瓶颈必须由该完整模型及R0/R1证明；本轮没有计算服务、阈值或新最优解。保持其他成本和物理资源固定；不再用改变r同时改变B=rK的对照伪称纯价格效应。

## 3. 论文可作与不可作的结论

允许后续在明确情景范围内解释：缓冲形态×位置×风险位置的条件性物理作用、同账户预算/费用变化的服务前沿、经济等价与替代区域、对参数的稳定性。代理仅是研究锚点或参照，不是统计置信区间；泛化范围限定在冻结网络/BOM和明确情景假设。

不能声称：已复现当前企业真实剩余能力/现金预算、已估计本案例完整边际制造费、已证明某位置具有普遍经济优势、商价差就是加工费、年借款利率就是all-in年持有率、代理预算就是企业实际金额，或新增时间/经济项自动证明C&CG算法创新。即使无可靠企业日历，自由时间与合法JIT继续成立；不加最低驻留或人为日历制造差异。

## 4. 最终判定

|字段|状态|
|---|---|
|REAL_CASE_COST_IDENTIFIABILITY|BLOCK_NO_MATCHED_CASE_FINANCIAL_OBSERVATIONS|
|INDUSTRY_PROXY_COST_IDENTIFIABILITY|PARTIAL_VALUE_FINANCE_AND_FREIGHT_REFERENCES;NOT_COMPLETE_VECTOR|
|PREPARATION_COST_COMPLETENESS|BLOCK_INCREMENTAL_PROCESSING_FREIGHT_AND_INCLUSION_SCOPE|
|HOLDING_COST_IDENTIFIABILITY|BLOCK_ALL_IN_STATE_RATES;PARTIAL_FINANCING_REFERENCE|
|PIPELINE_COST_IDENTIFIABILITY|BLOCK_OWNERSHIP_PAYMENT_AND_PERIOD_MAPPING;PHYSICAL_EXPOSURE_DERIVABLE|
|DOUBLE_COUNTING_RESOLVED|CONDITIONAL_ACCOUNTING_MATRIX_DEFINED;NUMERIC_ACCOUNT_NOT_CLEARED|
|REAL_BUDGET_IDENTIFIABILITY|BLOCK_NO_ENTERPRISE_AUTHORIZED_BUDGET|
|PARAMETRIC_BUDGET_FEASIBILITY|CONDITIONAL_NORMALIZED_DESIGN;NO_NUMERICAL_EXECUTION_APPROVAL|
|OBJECTIVE_A_IMPLEMENTATION_READINESS|BLOCK_NUMERIC_COST_AND_PHYSICAL_INSTANCE_GATES|
|MODEL_IMPLEMENTATION_READINESS|BLOCK|
|SOLVER_EXECUTION_AUTHORIZED|FALSE|

## 5. 基线、保全与停止条件

分支v2.5-phase1-numerical-certification，HEAD02143f46cab6e6a173a0f495e21b20d21311096f；仍为artifacts/v25_phase22_20261110_222857冻结身份。前轮经济目标目录及其1651保护项共1673份既有文件再次核验；原36项来源哈希和12表直接读取。网络12节点11弧、87059BOM及三组件10/6/4不变；τ=0与20/1/1、L1预置组件累计放行而非Cell收货冲击、L2生产/L3运输语义保持。没有引用V3.3、Scenario Agent或旧Gate4A作为财务/数学依据。

新材料只写入此目录，外部原资料只用于证据，未赋值正式模型。Gurobi环境初始化/调用=0，optimize=0，ML fits=0，正式实验=0，PR自动合并=0。最终校验见closure_validation.json、solver_free_checks.txt和sha256_manifest.csv；静态检查通过不改变模型BLOCK。停止等待人工审查。
"""


if __name__ == "__main__":
    main()
