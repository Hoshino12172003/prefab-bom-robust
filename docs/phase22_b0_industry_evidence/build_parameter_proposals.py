"""Independent research tables. NULL is never a zero model input."""
import csv
import json
from build_evidence_tables import OUT, table


def main():
    sources = json.loads((OUT/"source_registry.json").read_text(encoding="utf-8"))
    parameters = []

    def P(key, name, symbol, role, base, lo, hi, unit, ids, reference, formula, limit, status):
        parameters.append(dict(parameter_id=key, parameter=name, symbol=symbol, parameter_role=role,
            baseline_value=base, lower_bound=lo, upper_bound=hi, unit=unit, source_ids=ids,
            source_urls=" | ".join(sources[s]["source_url"] for s in ids.split("|") if s in sources),
            reference_values_not_model_inputs=reference, derivation=formula,
            uncertainty_and_transfer_limit=limit, readiness=status, assigned_to_formal_model=False))

    P("P01", "Preparation window", "W", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "source period", "S01|S02|S03",
      "4/8-week releases and qualitative pre-launch time are not W", "W=tau-start of allowed preparation programme",
      "Current order/release/warning/programme start absent", "BLOCK_NO_CALIBRATED_RANGE")
    for key, label in [("P02", "short"), ("P03", "medium"), ("P04", "long")]:
        P(key, label+" preparation window", "W_"+label, "NEW_B0_TARGET", "NULL", "NULL", "NULL", "source period", "S01|S03",
          "Do not rename4/8-week releases as warning time", "Need independently justified regime endpoints",
          "No supported short/medium/long numerical bounds", "BLOCK")
    P("P05", "Production release anchor", "release_P", "CONTEXT_ANCHOR", 4, "NULL", "NULL", "week", "S01",
      "4weeks=28calendar days, not28source periods or guaranteedW", "4*7 calendar conversion only",
      "General Bosch contract, not current battery programme", "CONTEXT_ONLY")
    P("P06", "Material release anchor", "release_M", "CONTEXT_ANCHOR", 8, "NULL", "NULL", "week", "S01",
      "8weeks=56calendar days, not guaranteedW", "8*7 calendar conversion only",
      "Financial release differs from warning horizon", "CONTEXT_ONLY")
    P("P07", "Frozen physical leads", "L_U,L_P,L_F", "FROZEN_LOCAL_STRUCTURE", "20;1;1", "NOT_CHANGED", "NOT_CHANGED", "period", "",
      "Original XLSB arcs/source.py identity chain", "Source gate; no external replacement",
      "Not cell/module quantities or event calibration", "PASS_FROZEN_INHERITANCE")
    P("P08", "Zero-opening reachability", "W_C,W_T,W_O", "DERIVED_PHYSICAL_BOUNDARY", "20;21;22", "NOT_EMPIRICAL_WINDOW", "NULL", "period", "",
      "All new material follows source chain, completed bytau", "20;20+1;20+1+1",
      "Necessary path lengths do not prove supplies or capacity", "PASS_CONDITIONAL_DERIVATION")
    P("P09", "Pre total production", "C_total_pre", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "Pack/period", "S05|S06|S07",
      "Other plants500000/300000 systems/year; CATL aggregateGWh", "Need site/product/date calendar",
      "No operating-day,energy or normal-load mapping", "BLOCK")
    P("P10", "Allocated preparation production", "C_pre", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "Pack/period", "S02|S07",
      "Post294 not pre spare;76.33% aggregate utilization", "Obtain explicitly reserved preparation quota",
      "1-utilization is not a free allocation permission", "BLOCK")
    P("P11", "Allocated preparation transport", "F_pre", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "Pack/period", "S08|S09",
      "Truck cycles and modules/day not spare Pack capability", "Payload*reserved trips with load/turnaround/bookings",
      "No current route-specific payload and reserve", "BLOCK")
    P("P12", "Pre supplier commitment", "S_pre", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "kit/period", "",
      "Source input eligibility only", "Keep20u shared component capacity relation",
      "No dated delivery commitment", "BLOCK")
    P("P13", "Frozen post capabilities", "C_P_post,F_post", "FROZEN_LOCAL_STRUCTURE", "294;294", "NOT_CHANGED", "NOT_CHANGED", "Pack/period", "",
      "XLSB61..74 only", "Read actual source capacities",
      "Cannot extend to pre calendar", "PASS_FROZEN_INHERITANCE")
    P("P14", "Legacy Pack/content value proxy", "r_PC", "LEGACY_MODEL_PROXY", "27/19", 1.30, 1.57, "dimensionless", "S15|S16",
      "108/76 example; seven-design ratios1.44/1.40/1.36/1.34/1.57/1.37/1.30", "Rounded model ratio; min/max design examples",
      "Different versions/chemistries; not confidence bounds of current design", "CONDITIONAL_PROXY_ONLY")
    P("P15", "Non-cell value bundle", "theta_bundle", "DERIVED_CONTEXT_NOT_PURE_PROCESSING", "8/19", 0.30, 0.57, "ratio to content value", "S15|S16",
      "r-1 includes non-cell items and modeled overhead", "theta=r_PC-1 in old aggregate account only",
      "Not k_P; source kit not identified with literal cells", "CONTEXT_ONLY_NOT_A_B0_FEE")
    P("P16", "Incremental Pack processing", "k_P", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "capital/Pack", "S04|S14|S17|S18",
      "External-purchase decomposition and labor component exist", "Non-cell purchases+incremental labor/utilities/handling without rebuying cells",
      "Missing current energy,chemistry,expense scope,base year", "BLOCK")
    P("P17", "Modeled module/Pack labor", "ell_module_pack", "MODEL_COMPONENT_REFERENCE", 0.64, "NULL", "NULL", "worker-hour/Pack", "S04",
      "170000+150000 hours over500000packs", "(170000+150000)/500000",
      "Approximate coefficients, not elapsed lead or current technology", "CONTEXT_ONLY")
    P("P18", "Modeled labor component value", "c_labor_reference", "MODEL_COMPONENT_REFERENCE", 16, "NULL", "NULL", "model USD/Pack", "S04",
      "0.64worker-hour/Pack times25USD/worker-hour", "0.64*25, same2022 manual baseline",
      "Not total k_P or its empirical lower bound; constant-dollar base not specified", "CONTEXT_ONLY")
    P("P19", "Published wage sensitivity", "w_labor_reference", "MODEL_SENSITIVITY_REFERENCE", 25, 25, 50, "2023USD/worker-hour", "S14",
      "Source baseline and doubled-rate experiment", "Source-defined sensitivity, not observed wage sample interval",
      "No automatic cross-version costing", "CONTEXT_ONLY")
    P("P20", "Current new-Pack advance freight", "k_F", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "capital/Pack/advance move", "S10|S08",
      "200USD second-life offer is different lifecycle/lane", "Fixed dispatch+distance/weight/payload+packaging/service, when known",
      "No linear distance scaling or matched interval", "BLOCK")
    P("P21", "Upstream freight", "k_up", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "capital/kit", "",
      "Lead20 gives no price", "Audited delivered quote or separately documented fee",
      "Lane,load,date and terms absent", "BLOCK")
    P("P22", "Second-life freight reference", "freight_SL_reference", "OTHER_LIFECYCLE_REFERENCE", 200, "NULL", "NULL", "USD/Pack/transport", "S10",
      "1000km;90%payload;ADR and packaging included", "One quote-based estimate",
      "No price-year,tax or current new-Pack match", "CONTEXT_ONLY")
    for key, name, symbol, unit in [("P23", "Cell/kit holding", "h_C", "capital/(kit period)"),
                                    ("P24", "T1 Pack holding", "h_T", "capital/(Pack period)"),
                                    ("P25", "OEM Pack holding", "h_O", "capital/(Pack period)")]:
        P(key, name, symbol, "NEW_B0_TARGET", "NULL", "NULL", "NULL", unit, "S11|S12|S13",
          "3%undefined model-period,12%WACC,genericICC not poolable", "Matched finance*owned value*period/year plus separate site fees",
          "Calendar,owner valuation and node account absent", "BLOCK")
    P("P26", "OEM capital reference", "r_cap_reference", "CORPORATE_REFERENCE", 0.12, "NULL", "NULL", "1/year pre-tax", "S12",
      "BMW2024 GroupWACC", "Only a future explicitly adopted opportunity-capital proxy",
      "Not T1 borrowing or all-in holding", "CONTEXT_ONLY")
    P("P27", "Storage and handling extras", "h_site,k_handle", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "capital/item-period;capital/operation", "S09|S13",
      "Observed space and general cost categories, no local charges", "Separate nonduplicated inclusions",
      "DB slots do not identify rent", "BLOCK")
    P("P28", "Protection cash budget", "B_pre", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "common capital basis", "",
      "Original B=rK unchanged", "One flow acquisition+incremental conversion+transport+holding ledger",
      "No endpoint asset total plus same acquisition spending", "BLOCK_ACCOUNT_MAPPING")
    P("P29", "Frozen BOM", "b", "FROZEN_LOCAL_STRUCTURE", "10;6;4", "NOT_CHANGED", "NOT_CHANGED", "component units/Pack", "",
      "XLSB BOM, operations total20->1", "Keep exactly",
      "External architectures do not replace source recipe", "PASS_FROZEN_INHERITANCE")
    P("P30", "Pre site stock capacity", "U_site_pre", "NEW_B0_TARGET", "NULL", "NULL", "NULL", "item or volume", "S09",
      "Other-center670BEV slots not OEMzp7; old99999 sourceSKU only", "Need normal occupancy and item-volume mapping",
      "No transferable actual warehouse upper bound", "BLOCK")
    table("b0_parameter_ranges.csv", parameters)

    gaps = []
    data = [
        ("G01", "W", "Release/prelaunch/detection concepts separated", "Current allowed start and calendar/visibility", "Firm policy or separately approved window hypotheses", "No true short/medium/long calibration"),
        ("G02", "C_pre", "Nameplates and aggregate utilization verified", "Dated site/product normal loads and reserved share", "Contracted preparation quota or justified envelope", "No1-utilization as free capacity"),
        ("G03", "F_pre", "Shuttle and handling observations", "Pack payload,reserved trips,normal bookings", "Audited aggregate Pack quota", "No Pack spare from module/day or trucks"),
        ("G04", "Supplier timing", "20/1/1 unchanged;OEM requires22 with empty opening", "Procurement commitment and feasible dispatch", "Match supply to simple cumulative reachability", "No nonzero formation proof yet"),
        ("G05", "Processing fee", "External-cell cost decomposition verified", "Pack specifications and incremental expense boundary", "Matched bill or technology-specific proxy envelope", "Total-minus-cell not pure processing"),
        ("G06", "Freight", "Second-life bundled estimate located", "New-Pack route/mode/load/price-year/tax", "Matched quote or auditable cost primitives", "No invented interval around one price"),
        ("G07", "Holding", "WACC,3%case and genericICC differentiated", "Calendar,value,owner,site charges", "Compatible nonduplicated node accounts", "No pooled3%/12%/20-30% interval"),
        ("G08", "Units/prices", "Unit and region gaps explicit", "Pack kWh,mass,currency/base year/index", "Keep original units until supported conversion", "No USD/kWh to source component without mapping"),
        ("G09", "Budget", "Old capital unchanged", "New ledger comparability and reservation prices", "Account approval before evaluating binding", "Industry references do not prove budget tightness"),
        ("G10", "Access", "Publisher errors documented", "Ford2022 final full text unavailable here", "Use2019 author thesis distinctly", "Do not import unverified final-paper quantities"),
        ("G11", "Multiple optima", "Prior representative issue remains", "Separate remediation andR0/R1 review", "Retain old evidence and set-valued interpretation", "Industry evidence does not clear oldBLOCK"),
        ("G12", "Scope", "Buffer formation kept aggregate", "No need for machine sequences or route design", "Quotas and lead-aware aggregate material flow only", "No scheduling/VRP/new risk calibration")]
    for key, topic, progress, missing, closure, limit in data:
        gaps.append(dict(gap_id=key, topic=topic, verified_progress=progress, remaining_missing=missing,
                         closure_requirement=closure, claim_limit=limit, status="OPEN; NO_PARAMETER_FABRICATED"))
    table("b0_research_gap_register.csv", gaps)
    access = [dict(source_id=s["source_id"], source_url=s["source_url"], date="2026-11-30",
                   status=s["access_status"], verified_scope=s["locator"], external_file_sha256="NOT_CAPTURED_WEB_TEXT_VERIFICATION",
                   limitation="Relevant original sections checked; no byte-frozen external file or confidential data claim")
              for s in sources.values()]
    failures = [
        ("A01", "https://www.tandfonline.com/doi/full/10.1080/00207543.2021.1975058", "HTTP403_FULLTEXT_UNVERIFIED", "Ford2022 discovery only; no2/6-week numeric input adopted"),
        ("A02", "https://www.tandfonline.com/doi/pdf/10.1080/00207543.2021.1975058", "HTTP403_FULLTEXT_UNVERIFIED", "S02 thesis read separately, not claimed identical final paper"),
        ("A03", "https://www.sciencedirect.com/science/article/pii/S0301421524000843", "HTTP403_PUBLISHER", "S17 author manuscript throughNSF checked"),
        ("A04", "https://www.bmwgroup.com/en/report/2024/downloads/BMW-Group-Report-2024-en.pdf", "INITIAL_SIZE_LIMIT_THEN_S12_VERIFIED", "Same official report opened via queryURL; WACC printedp53, not querypage314"),
        ("A05", "https://www.catl.com/en/investors/financial.html", "UNAVAILABLE_PATH", "Direct officialS07 PDF opened"),
        ("A06", "https://www.nhtsa.gov/file-downloads/download?p=nhtsa%2Fdownloads%2FCAFE%2F2021-NPRM-LD-2024-2026%2FArgonne+Databases%2FDocumentations%2FSummary+of+Updates+and+Changes+in+BatPaC+4+%28Oct+2020%29.pdf", "INTERMITTENT_REDIRECT_FINAL_S16_VERIFIED", "Canonical original checked includingFigure5 row20")]
    for key, url, status, scope in failures:
        access.append(dict(source_id=key, source_url=url, date="2026-11-30", status=status,
                           verified_scope=scope, external_file_sha256="NOT_CAPTURED", limitation="Access limitation retained"))
    table("source_access_log.csv", access)
    prior = OUT.parent/"phase22_b0_data_feasibility/b0_parameter_source_register.csv"
    with prior.open(encoding="utf-8-sig", newline="") as file:
        original = list(csv.DictReader(file))
    review = []
    for row in original:
        name = row["parameter_name"]
        related = "LOCAL_FROZEN_OR_OPEN_GAP"
        if any(k in name.lower() for k in ("capacity", "production", "process")):
            related = "E06|E07|E08|E09|E12"
        if any(k in name.lower() for k in ("transport", "truck", "load", "freight")):
            related = "E10|E11|E17"
        if any(k in name.lower() for k in ("window", "release", "calendar", "reveal")):
            related = "E01|E02|E03|E04|E05"
        if any(k in name.lower() for k in ("cost", "price", "budget", "holding", "fee", "procurement", "ratio", "premium")):
            related = "E12|E13|E14|E15|E16|E17|E18|E19|E20"
        review.append(dict(parameter_name=name, original_classification=row["classification"],
                           original_source=row["source_file"], related_evidence_ids=related,
                           current_instance_value_replaced=False,
                           review_result="Context added; no new empirical current-instance or formal coefficient assigned"))
    assert len(review) == 42
    table("prior_parameter_register_review.csv", review)
    print(json.dumps(dict(parameter_rows=len(parameters), open_gaps=len(gaps), sources=len(sources),
                          access_records=len(access), original_parameters_reviewed=len(review))))


if __name__ == "__main__":
    main()
