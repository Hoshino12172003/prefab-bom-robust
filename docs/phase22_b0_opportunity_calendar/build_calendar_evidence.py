"""Write evidence registers only; no calendar instances or model inputs."""
import csv
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
PRIOR = ROOT / "docs/phase22_b0_industry_evidence"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def table(name, data):
    with (OUT / name).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def main():
    old = json.loads((PRIOR / "source_registry.json").read_text(encoding="utf-8"))
    sources = {}

    def source(key, title, org, year, url, locator, access="CURRENT_ORIGINAL_RELEVANT_BODY_VERIFIED", old_id=""):
        sources[key] = dict(source_id=key, title=title, issuer=org, publication_year=year,
                            original_url=url, locator=locator, access_status=access, prior_source_id=old_id,
                            audit_date="2026-11-30", external_file_sha256="NOT_CAPTURED_WEB_TEXT_VERIFICATION")

    source("OC01", "Series production gets underway: Plant Irlbach-Strasskirchen", "BMW Group", "2026-10-01",
           "https://newsroom.bmwgroup.com/global/series-production-gets-underway-bmw-group-officially-opens-plant-irlbach-strasskirchen",
           "Opening operating paragraph; How BMW builds Gen6 batteries, incoming measurement and final inspection")
    source("OC02", "High-precision production of battery modules in Horna Streda", "Porsche AG", "2026-03-17",
           "https://newsroom.porsche.com/en_AU/2026/innovation/porsche-tech-news-smart-battery-shop-41928.html",
           "Production stages/end-of-line/shipping; final JIS paragraph")
    source("OC03", "Mercedes-Benz Special Terms", "Mercedes-Benz AG", "2025-04 file edition; MBST17/21 and29/15",
           "https://docmaster.supplier.mercedes-benz.com/DMPublic/en/doc/ALD00002454.2025-04.EN.pdf",
           "MBST17/21 sections1.1-1.3,2.1; MBST29/15 sections1.6,1.8,3.4")
    source("OC04", "Logistics Manual for Suppliers, Release1.3", "KIRCHHOFF Automotive", "2025-12-02",
           "https://www.kirchhoff-automotive.com/huEN/company/purchasing/downloads/north-america?cHash=db5e51efaa4056aa4ae80ba1691541a2&did=309&download=KA_SUPPLIER_Logistics_Manual__V_1.3_01.pdf&no_cache=1",
           "Cover date; p.5 section3.3.1 clauses2,3,12")
    source("OC05", "Standard-Wochenlieferabruf", "DRAEXLMAIER Group", "NULL_UNDATED_EXAMPLE",
           "https://www.draexlmaier.com/fileadmin/Supplier_Portal_New/Documents/SLC/Logistic/EN/Forms_of_delivery/Standard-Wochenlieferabruf.pdf",
           "p.1 example; Uebertragungsfrequenz/Lieferfrequenz/Anlieferfenster/TagA-B rows")
    source("OC06", "Manual Time Slot Booking Cargoclix", "DRAEXLMAIER Group", "2026-03-01",
           "https://www.draexlmaier.com/fileadmin/Supplier_Portal_New/Documents/SLC/Logistic/DE/Distribution_Center/Manual_Time_Slot_Booking_Cargoclix_en.pdf",
           "Printed slides/pages4-6: closed/out-of-period/booked/bookable fields and selection")
    source("OC07", "Download Logistics: Distribution Center", "DRAEXLMAIER Group", "NULL_LIVE_PAGE",
           "https://www.draexlmaier.com/en/supplier-portal/download-center/download-logistics",
           "Distribution Center opening hours and booking paragraph; Transport restricted-access paragraph")
    source("OC08", "General Purchase Terms, Appendix2", "Valmet Automotive Group", "2021-06",
           "https://www.valmet-automotive.com/wp-content/uploads/2021/10/va_group_general_purchase_terms_jun_2021.pdf",
           "Printed p.6, sections10.1-10.2; delivery inspection and notification")
    source("OC09", "Additional requirements of MA to Supplier Logistics Manual", "Bosch Division MA", "2024-03-28",
           "https://assets.bosch.com/media/global/bosch_group/purchasing_and_logistics/information_for_business_partners/downloads/logistics_docs/delivery-requirements-ma-attachment-en-world.pdf",
           "Version1.0, clauses1.1,2.1 and exclusive MA distribution-warehouse scope")
    for key, old_id, locator in [
        ("OC10", "S01", "pp.9-10 sections2.2.1-2.2.3; prior source-body verification; this pass header open then fetch timeouts"),
        ("OC11", "S04", "Table9.4 baseline320 operatingdays,3x8h shifts; engineering-model assumption"),
        ("OC12", "S02", "Chapter5 pp.104-106 prelaunch inventory/reserved capacity; not dated plant schedule"),
        ("OC13", "S08", "Opening transport paragraphs: up to12 roundtrips/day; three-shift operation")]:
        entry = old[old_id]
        access = "CURRENT_ORIGINAL_RELEVANT_BODY_VERIFIED" if old_id == "S08" else "PRIOR_VERIFIED_BODY_LOCAL_IDENTITY_RECHECKED; NOT_REOPENED_IN_FULL_THIS_PASS"
        if old_id == "S01":
            access = "PRIOR_BODY_VERIFIED; CURRENT_HEADER_OPEN_OK_SUBSEQUENT_FETCH_TIMEOUT"
        source(key, entry["title"], entry["authors_or_organization"], entry["publication_year"],
               entry["source_url"], locator, access, old_id)
    with (OUT / "source_registry.json").open("x", encoding="utf-8") as stream:
        json.dump(sources, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

    evidence = []

    def item(key, category, sid, grade, company_scope, constraint, unit, meaning, transfer, missing, strength):
        s = sources[sid]
        evidence.append(dict(evidence_id=key, category=category, source_id=sid, original_source=s["title"],
                             issuer=s["issuer"], publication_year=s["publication_year"], original_url=s["original_url"],
                             locator=s["locator"], applicable_enterprise_or_industry=company_scope,
                             concrete_time_constraint=constraint, unit=unit, constraint_semantics=meaning,
                             evidence_grade=grade, grade_definition="A current case;B battery operations;C other auto/academic proxy;D unverified hypothesis",
                             transferability=transfer, current_case_support=False, current_case_value="NULL",
                             missing_calendar_fields=missing, supports_calendar_at_source=strength,
                             source_access=s["access_status"], audit_date="2026-11-30", formal_parameter_assigned=False))

    item("P01", "PRODUCTION", "OC01", "B", "BMW Gen6 HV-battery assembly, Irlbach-Strasskirchen", "Series assembly starts with two shifts", "shifts; clock timesNULL",
         "OPERATING_SHIFT_REGIME_NOT_BATCH_START_LIST", "Supports shift-aware opportunities only; not current reserved slots",
         "shift hours; dates; product slots; spare quota; cutoff", "QUALITATIVE_OPERATING_REGIME")
    item("P02", "PRODUCTION", "OC02", "B", "Porsche module factory and external complete-battery assembler", "Testing precedes shipping", "sequence; durationNULL",
         "QUALITY_COMPLETION_PRECEDENCE", "Modules are not sourcePack; no scheduling quantities transferred",
         "batch size; setup; completion calendar; buffer-order eligibility", "PROCESS_SEQUENCE_ONLY")
    item("P03", "PRODUCTION", "OC03", "C", "Mercedes-Benz general production-material suppliers", "Normal/max-shift output reported for specified periods", "period-specific quantities; actualdatesNULL",
         "CAPACITY_PLANNING_REQUIREMENT_NOT_PREPARATION_ALLOCATION", "No named battery plant or buffer reserve identified",
         "reserved protection capacity; allowedstarts; normal occupancy", "SYSTEM_REQUIRES_PERIOD_INFORMATION")
    item("P04", "PRODUCTION", "OC04", "C", "KIRCHHOFF general automotive suppliers", "First four days to two calendar weeks treated as frozen releases", "days (four-day basis unspecified);calendar weeks",
         "DEMAND_RELEASE_FREEZE_NOT_PHYSICAL_PRODUCTION_WINDOW", "No conversion into current W or plant startup ban",
         "part agreement; actual release dates; start permissions", "RELEASE_RULE_ONLY")
    item("P05", "PRODUCTION", "OC10", "C", "Bosch supplier contracts generally", "Production/material release four/eight weeks, with deviations", "weeks",
         "PURCHASE_COMMITMENT_NOT_EARLIEST_START", "Prior source retained; no current first-start date inferred",
         "order-specific issuance; buffer order; resource authorization", "CONTRACT_CONTEXT_ONLY")
    item("P06", "PRODUCTION", "OC11", "C", "BatPaC engineering baseline", "Model uses320 days and three8-hour shifts", "model days/year;hours/shift",
         "ENGINEERING_ASSUMPTION_NOT_OPERATING_CALENDAR", "Cannot manufacture actual Pack opportunity dates from it",
         "actual operating dates; current-case line allocation", "NOT_OPERATIONAL_CALENDAR")
    item("P07", "PRODUCTION", "OC12", "C", "Automotive prelaunch/reserved-capacity academic context", "Finite prelaunch opportunity and reserved capacity discussed", "qualitative; datedslotsNULL",
         "ACADEMIC_RESOURCE_RESERVATION_MECHANISM", "Mechanism support; not a measured current production lock-in schedule",
         "agreed reserve dates; quotas; price; case linkage", "NO_NUMERIC_CALENDAR")

    item("T01", "TRANSPORT", "OC13", "B", "BMW Leipzig cell/module warehouse shuttle", "Three shifts; up to twelve roundtrips per truck per day", "roundtrips/day;shifts",
         "OBSERVED_SERVICE_PATTERN_NOT_FIXED_DEPARTURE_TIMETABLE", "Cell/module inbound movement is not T1 Pack-to-OEM",
         "departure times; payload; dedicated reserve; fullPack lane", "OPERATING_FREQUENCY_ONLY")
    item("T02", "TRANSPORT", "OC02", "B", "Porsche battery supply to Bratislava assembly", "Final battery delivery follows JIS supply", "sequence; departureintervalNULL",
         "DEMAND_SEQUENCED_SUPPLY_NOT_GENERIC_PERIODIC_SLOT", "Supports coupling to assembly; no current calendar or batch size",
         "exact departures; arrivals; normal vs protection orders", "SEQUENCING_MECHANISM_ONLY")
    item("T03", "TRANSPORT", "OC03", "C", "Mercedes-Benz pick-up-sheet suppliers", "Pick-up day controls collection after PUS issued", "per-calloff date",
         "BOOKED_COLLECTION_DAY", "Normal call-off does not authorize additional protective inventory",
         "actualPUS; buffer quantities; exception permissions", "DATE_FIELD_NOT_CASE_VALUES")
    item("T04", "TRANSPORT", "OC05", "C", "DRAEXLMAIER standard weekly call-off example", "Example delivery frequency once per week", "week; actualweekdayNULL",
         "EXAMPLE_DELIVERY_CONCEPT_NOT_UNIVERSAL_LANE_CALENDAR", "Example supports periodic alternatives; cannot impose weeklyPack dispatch",
         "current lane; weekdays; arrival dates; routing order", "EXPLICIT_EXAMPLE_ONLY")
    item("T05", "TRANSPORT", "OC04", "C", "KIRCHHOFF freight-paid consolidation", "Accumulate full loads or reasonable consolidation", "qualitative load;numericminimumNULL",
         "CONSOLIDATION_RULE_NOT_KNOWN_MINIMUM_PACK_BATCH", "No positive minimumquantity or Pack payload derived",
         "load units; route agreement; minimum size; service deadlines", "QUALITATIVE_LOADING_REQUIREMENT")
    item("T06", "TRANSPORT", "OC03", "C", "Mercedes-Benz collection/loading suppliers", "Loading coordinated with the agreed window", "agreed timewindow;clockNULL",
         "LOADING_WINDOW_NOT_TRANSIT_LEAD_OR_COST", "Does not identify pre-buffer transport capacity or weekday travel changes",
         "actualwindow; start/finish; reserved quantity; lane transit", "WINDOW_RULE_ONLY")

    item("R01", "RECEIVING", "OC07", "C", "DRAEXLMAIER distribution centers, not identified OEMPack receiving", "Vilsbiburg Mon-Thu06-22 Fri06-20; Bremen Mon-Thu06-17 Fri06-15", "localclock; closures separate",
         "SITE_OPENING_WINDOWS", "Exact at cited DCs only; no source-period conversion or OEMzp7 linkage",
         "holidays; date-specific closures; actual booking; current receiver", "SPECIFIC_OTHER_SITE_HOURS")
    item("R02", "RECEIVING", "OC06", "C", "DRAEXLMAIER Cargoclix users", "Closed/paused/out-of-period/booked slots unavailable; open slots selectable", "booking window;datesNULL",
         "FEASIBLE_SLOT_MENU_WITH_ENDOGENOUS_SELECTION", "Opportunity menu can be external; choosing a slot is not a fixed exogenous schedule",
         "actual free slots; quantity caps; protection-order access", "OPERATING_BOOKING_PROCEDURE")
    item("R03", "RECEIVING", "OC03", "C", "Mercedes-Benz general delivery call-offs", "Call-off days mean receiving arrivals; advance/excess needs consent", "per-calloff arrivalday; approvalgate",
         "ARRIVAL_REQUIREMENT_AND_ADVANCE_DELIVERY_PERMISSION", "Protective extra orders need separate permission; do not assume current case refusal",
         "receiver call-off; extra-order consent; available receiving slots", "CONTRACTUAL_PERMISSION_MECHANISM")
    item("R04", "RECEIVING", "OC08", "C", "Valmet goods contracts generally", "Acceptance if agreed; ten working days is defect-notice limit", "working days for notice; usablelagNULL",
         "TITLE_ACCEPTANCE_AND_INSPECTION_NOTICE_NOT_HOLDING_DURATION", "Legal title, quality release and production usability are distinct; not batteryOEM timing",
         "operational release timestamp; actual inspection duration; ownership account", "NO_USABLE_STOCK_CALENDAR")
    item("R05", "RECEIVING", "OC01", "B", "BMW incomingcells and battery end-of-line quality", "Incoming voltage checks and final battery inspection exist", "process order; durationsNULL",
         "QUALITY_STAGE_SEQUENCE_NOT_OEM_PACK_RECEIPT_LAG", "Does not justify adding a day to frozen transportlead1",
         "OEMPack acceptance timing; process inclusion inlead; current site mapping", "BATTERY_PROCESS_GATE_ONLY")
    item("R06", "RECEIVING", "OC09", "C", "Bosch MA distribution warehouses only", "Warehouse-specific windows and advance/shipment notification", "location rule; actualclockNULL",
         "RECEIVING_INFORMATION_AND_LOCATION_SCOPE", "Aftermarket warehouses do not establish OEMbattery operating windows",
         "site-specific annex; part compatibility; usability release", "OTHER_AUTO_WAREHOUSE_PROXY")

    for category, name in [("PRODUCTION", "production_opportunity_evidence.csv"),
                           ("TRANSPORT", "transportation_opportunity_evidence.csv"),
                           ("RECEIVING", "oem_receiving_evidence.csv")]:
        table(name, [r for r in evidence if r["category"] == category])
    table("evidence_transferability.csv", [dict(evidence_id=r["evidence_id"], source_id=r["source_id"],
          evidence_grade=r["evidence_grade"], original_url=r["original_url"], current_case_support=False,
          current_case_value="NULL", transferability=r["transferability"],
          rejected_inference=r["missing_calendar_fields"], formal_calendar_inserted=False,
          interpretation="New grading scale, not the former industry audit scale") for r in evidence])

    # The old 18 sources/23 records and 42 parameters are reviewed, never rewritten.
    relevant = {"S01": "Release commitments not date-specific start slots", "S02": "Reservation mechanism without dated plant slots",
                "S03": "Warning time is not opportunity calendar", "S04": "Engineering shift assumption not operations",
                "S05": "Annual nameplate no slot list", "S06": "Annual nameplate no reserved start dates",
                "S07": "Group utilization no dedicated capacity calendar", "S08": "Battery-component shuttle pattern; lane mismatch",
                "S09": "Handling/storage not dispatch calendar", "S10": "Freight estimate not departure availability"}
    source_review = []
    for key, source_old in old.items():
        grade = "B" if key in ("S05", "S06", "S07", "S08", "S09") else "C"
        source_review.append(dict(prior_source_id=key, title=source_old["title"], original_url=source_old["source_url"],
                                 previous_grade=source_old["evidence_grade"], new_scale_context_grade=grade,
                                 calendar_review=relevant.get(key, "Cost/process/background evidence; no actual opportunity dates"),
                                 current_case_calendar_recovered=False,
                                 access_scope="Local prior source registry and hashed evidence reviewed; selected originals reopened as recorded"))
    table("prior_sources_calendar_review.csv", source_review)
    table("prior_evidence_calendar_review.csv", [dict(prior_evidence_id=r["evidence_id"], prior_source_id=r["source_id"],
          original_url=r["source_url"], previous_grade=r["evidence_grade"],
          calendar_relevance=relevant.get(r["source_id"], "No source-case calendar dates"),
          actual_calendar_values_imported=False) for r in rows(PRIOR / "evidence_quality_and_transferability.csv")])
    old_parameters = rows(ROOT / "docs/phase22_b0_data_feasibility/b0_parameter_source_register.csv")
    table("parameter_register_calendar_review.csv", [dict(parameter_name=r["parameter_name"], symbol=r["symbol"],
          prior_classification=r["classification"], original_value=r["current_value"], original_source=r["source_file"],
          calendar_value_recovered="NULL", formal_parameter_replaced=False,
          review="Source physical relations retained; external calendars not linked to this anonymous case") for r in old_parameters])

    scenarios = [
        ("SC00", "Free-timing reference", "No added opportunity dates", "MATHEMATICAL_REFERENCE", "NONE", "Retain all legal JIT dates", "Valid P0 assumptions; not measured company freedom"),
        ("SC01", "Physical leads only", "Complete after20/1/1; by0-", "STRICT_DERIVATION", "LOCAL_BASELINE", "No conversion of leads to batch/dispatch dates", "20/21/22 are structural not warning windows"),
        ("SC02", "Dedicated production opportunities", "given allowedstarts A_P and quotas c_e", "D_SCENARIO_ASSUMPTION_NOT_FROZEN", "P01|P03", "Only independently justified/approved resource opportunities", "Two shifts do not define clock boundaries or bufferspare"),
        ("SC03", "Dispatch opportunity menu", "given departures A_F and booked quantity", "D_SCENARIO_ASSUMPTION_NOT_FROZEN", "T02|T03|T04", "No arbitrary weekday or phase; retain every legal option", "Weekly example does not imply this lane weekly"),
        ("SC04", "Receiving slot menu", "given receiving intervals A_R; choose allowed slot", "D_SCENARIO_ASSUMPTION_NOT_FROZEN", "R01|R02", "Calendar menu exogenous; booking choice firststage", "Do not treat selected appointment as outside decision control"),
        ("SC05", "Advance-order permission", "approved extra-buffer quantity/eligibility", "D_SCENARIO_ASSUMPTION_NOT_FROZEN", "R03", "Normal call-off not reused as protective-order authorization", "Unknown permission neither automatictrue nor automaticfalse"),
        ("SC06", "Receiving release boundary", "arrival<=usable release<=0 when evidence says separate", "UNKNOWN_SEMANTIC_GATE", "R04|R05", "Check whether release included in source lead1 before any extension", "No added positive inspection period or ten-day hold"),
        ("SC07", "Consolidation/batch", "minimum quantity or fixed batch if documented", "UNKNOWN_NOT_ADOPTED", "T05", "Numeric minimum staysNULL; no invented positivebatch", "Full-load preference is not measured Pack minimum"),
        ("SC08", "Joint opportunity sensitivity", "source-supported symbolic A_P,A_F,A_R families", "D_SCENARIO_ASSUMPTION_NOT_FROZEN", "SC02|SC03|SC04", "Prespecify independent basis; include overlap and JIT-feasible families", "Do not choose phases to make a position win")]
    table("calendar_scenario_design.csv", [dict(scenario_id=key, name=name, definition=definition, parameter_class=kind,
          mechanism_evidence_ids=basis, baseline_value="NULL", lower_bound="NULL", upper_bound="NULL",
          current_case_value="NULL", selection_rule=rule, limitation=limit, execution_authorized=False,
          status="DESIGN_ONLY; NOT_A_CALENDAR_INSTANCE") for key, name, definition, kind, basis, rule, limit in scenarios])

    comparisons = [
        ("Mathematical completeness", "P0 exact only under freeconcentrated quotas; all physical leads retained", "Complete if actual eligible opportunities and resource bounds known", "Complete after explicit hypotheticalcalendar and ledger fixed"),
        ("Evidence", "Transparent timing assumption; no empiricalfreedom claim", "Current case evidence absent:BLOCK", "B/C mechanisms motivate shapes; D numeric assumptions not reality"),
        ("Exposure", "Minimum siteholding can be0; pipeline exposurepositive", "Computable from actual accepted flowdates; feeaccount still needed", "Conditional on chosen dates and feeaccount; not measuredH"),
        ("Buffer form", "C/T/O physically distinct; form/position partlyconfounded", "Preserves source kit/Pack relations; cannot assume all opportunities feasible", "Same materialstates; hypotheses no newBOM"),
        ("Position", "Risk/path/cost tradeoffs possible; no siteholding advantage forced", "Requires sameaccount optimalset analysis; slots alone do not prove advantage", "Only conditional set differences; no outcome-based calendarselection"),
        ("Multiple optima", "Endpoint and scheduling ties remain", "R0/R1 projections and timeplans still may be nonunique", "Allties and JIT-feasible cases retained; noepsilon selection"),
        ("Data", "Window,total dedicatedquota,supply,budget still need declaredvalues", "Case orders/booking/openings/quota/acceptance/permissions missing", "Explicit calendarfamily,phase,scope,quantity and sourceunitmapping need approval"),
        ("Size", "Endpointprojection small; optionalO(W) arithmetic", "O(events+activities) sharedprep; downstreamblocks unchanged conditionaloninterface", "Same percellsize; scenario count not independentnetworks"),
        ("Management meaning", "Resource-allocation limiting case, not firm scheduling fact", "Could support namedcase operational interpretation after provenance", "Conditions under which timing opportunity limits buffering; not actualenterprise policy"),
        ("Publication risk", "Overclaiming holding effects despiteJIT", "Proxycalendars mislabeled actual; normalorder dates misused", "Artificialphase choices manufacture advantage; need negativecases and setreports")]
    table("b0_calendar_route_comparison.csv", [dict(dimension=dim, Free_timing_B0=a, Calendar_constrained_B0=b,
          Scenario_calendar_B0=c, execution_state="NOT_IMPLEMENTED; NO_FORMAL_EXPERIMENT") for dim, a, b, c in comparisons])

    access = [dict(source_id=s["source_id"], original_url=s["original_url"], date=s["audit_date"],
                   result=s["access_status"], scope=s["locator"], claims_adopted="Only evidence rows in this package") for s in sources.values()]
    access.extend([
        dict(source_id="ACCESS01", original_url="https://supplier.mercedes-benz.com/docs/DOC-1495", date="2026-11-30", result="OPEN_RETURNED_NO_READABLE_BODY", scope="Search excerpt only; body unavailable", claims_adopted="NONE; use verified MBST PDF and DRA manual instead"),
        dict(source_id="ACCESS02", original_url="https://supplier.mercedes-benz.com/docs/DOC-1495?language=en", date="2026-11-30", result="UNAVAILABLE", scope="Alternate access attempt", claims_adopted="NONE"),
        dict(source_id="ACCESS03", original_url=old["S01"]["source_url"]+"?audit=20261130", date="2026-11-30", result="UNAVAILABLE_QUERY_AFTER_ORIGINAL_FETCH_TIMEOUTS", scope="Original header opened; subsequent queries/find timedout", claims_adopted="No new calendarfacts; retained prior verified releasecontext only"),
        dict(source_id="ACCESS04", original_url="https://manuals.plus/mercedes-benz/ald00001293-electronic-data-interchange-manual", date="2026-11-30", result="THIRD_PARTY_DISCOVERY_NOT_ADOPTED", scope="Official primary copy not recovered for this item", claims_adopted="No sample08/12/16/20 timetable or AV/TV example imported"),
        dict(source_id="ACCESS05", original_url="https://www.draexlmaier.com/en/supplier-portal/download-center/download-logistics", date="2026-11-30", result="TRANSPORT_DETAILS_REQUIRE_REGISTERED_SUPPLIER_LOGIN", scope="Public openinghours andbookingmanual read; private routing not accessed", claims_adopted="No private lane/calendar/slotbookings claimed")])
    table("source_access_log.csv", access)
    print(json.dumps(dict(sources=len(sources), evidence=len(evidence), production=7, transport=6, receiving=6,
                          grade_A=sum(r["evidence_grade"] == "A" for r in evidence),
                          grade_B=sum(r["evidence_grade"] == "B" for r in evidence),
                          grade_C=sum(r["evidence_grade"] == "C" for r in evidence),
                          prior_sources=18, prior_evidence=23, original_parameters=42, scenario_designs=len(scenarios))))


if __name__ == "__main__":
    main()
