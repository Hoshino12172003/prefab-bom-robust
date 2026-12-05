"""Write traceability tables, not executable model or experiment data."""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent


def table(name, fields, data):
    with (OUT / name).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(dict(zip(fields, row)) for row in data)


def main():
    fields = ["event_id", "event", "quantity_variable", "time_relation", "input_state", "output_state", "unit",
              "information_time", "formula", "qualification_rule", "evidence_type", "source", "formal_implementation"]
    data = [
        ("E01", "Component acquisition and dispatch", "u_s", "s in -W..-1;s+20<=0", "qualified supplier kit", "U_in_transit", "kit",
         "PRE_REVEAL_COMMON", "F01,F05,F07", "supply qualification and dedicated resource required", "SOURCE_RELATION_PLUS_DESIGN",
         "src/prefab_v25/data.py:5;src/prefab_v25/source.py:128-136", "NOT_IMPLEMENTED"),
        ("E02", "PROD component receipt", "A_U_t=u_(t-20)", "t=s+20", "U_in_transit", "C", "kit;SKU_i=b_i*kit",
         "PRE_REVEAL_COMMON", "F01,F02", "only actual completed upstream movement", "SOURCE_LEAD_DERIVATION",
         "XLSB arcs row12;source.py battery lead gate", "NOT_IMPLEMENTED_PRE_PERIOD"),
        ("E03", "Pack production start", "p_s", "after component receipt;complete=s+1", "C:10/6/4 components", "WIP", "Pack-equivalent",
         "PRE_REVEAL_COMMON", "F02,F09", "deduct inputs once;not yet completedPack", "SOURCE_BOM_PLUS_DESIGN",
         "XLSB BOM;source.py battery recipe gate", "NOT_IMPLEMENTED_PRE_PERIOD"),
        ("E04", "Pack production complete", "A_P_t=p_(t-1)", "t=s+1>=s+L_P", "WIP", "T1_qualified_Pack", "Pack",
         "PRE_REVEAL_COMMON", "F01,F03", "completed qualified output only;no added processing wait", "SOURCE_FIXED_LEAD_PLUS_A_Q",
         "XLSB arcs row9;model.py:48-49 post receipt convention", "NOT_IMPLEMENTED_PRE_PERIOD"),
        ("E05", "T1 transport dispatch", "f_s", "after actualPack completion;arrival=s+1", "T1_qualified_Pack", "V_in_transit", "Pack",
         "PRE_REVEAL_COMMON", "F03,F09", "cannot dispatchWIP or retain samePack atT1", "SOURCE_IDENTITY_RECIPE_PLUS_DESIGN",
         "XLSB operations1:1;arcs row7", "NOT_IMPLEMENTED_PRE_PERIOD"),
        ("E06", "OEM physical arrival", "A_F_t=f_(t-1)", "t=s+1>=s+L_F;t<=0", "V_in_transit", "receipt qualification boundary", "Pack",
         "PRE_REVEAL_COMMON", "F01,F04", "arrival is necessary;unknown acceptance not automaticallytrue", "SOURCE_LEAD_PLUS_SEMANTIC_GATE",
         "model.py:48-49;docs/phase22_b0_opportunity_calendar/event_flow_design.md", "NOT_IMPLEMENTED_PRE_PERIOD"),
        ("E07", "OEM qualified usable event", "qualified A_F_t", "usable=arrival only under A_Q;before reveal", "arrived and qualified", "O", "Pack",
         "PRE_REVEAL_COMMON", "F04,F06;A_Q", "actual unaccepted/unknown units excluded;no invented inspection duration", "MODEL_CONVENTION_NOT_EMPIRICAL_TIME",
         "direct_diagnostics.py:55;model.py inventory-state use", "NEW_INPUT_QUALIFICATION_NOT_CERTIFIED"),
        ("E08", "Reveal boundary", "x=(C0,T0,O0)", "0- receipts/qualification then tau0", "completed protection states", "common first-stage state", "kit;Pack;Pack",
         "PRE_TO_POST_BOUNDARY", "F05,F06", "U0=WIP0=V0=0;no unresolved release in usablebuffer", "FROZEN_BOUNDARY_PLUS_DERIVATION",
         "docs/phase22_model_extension_design/pre_disruption_state_transition_equations.md:E07-E12", "STATIC_TERMINAL_INTERFACE_EXISTS_ONLY"),
        ("E09", "L1 post-reveal release", "K_t=floor(gamma_t*C0)", "relative postt1..14", "terminal component stock under L1", "new usable components b_i*(K_t-K_prev)", "kit;component units",
         "POST_REVEAL_SCENARIO_DEPENDENT", "F16_interface", "no duplicate usable componentopening", "FROZEN_CODE",
         "artifacts/v25_phase22_20261110_222857/direct_diagnostics.py:60-76", "EXISTS_IN_FORMAL_RECOURSE")]
    table("pre_disruption_event_flow.csv", fields, data)

    fields = ["state_id", "state", "meaning", "balance_or_definition", "unit", "exposure", "terminal_rule", "formula",
              "source", "data_or_assumption", "status"]
    data = [
        ("S01", "C", "balanced componentkits atPROD", "C_s=C_prev+u_(s-20)-p_s", "kit", "H_C=sum C_s*Delta_s",
         "physicalC0;usable afterreveal viaL1 only", "F02,F06,F10", "source.py batteryBOM;data.py BUFFER_EFFECTS", "DESIGN_USING_SOURCE_BOM", "CONDITIONAL_DESIGN"),
        ("S02", "I_C_i", "individual componentSKU", "I_C_i=b_i*C;b=(10,6,4)", "component units", "H_i=b_i*H_C",
         "do not add separately ifsamekit alreadycounted", "F02", "XLSB BOM;source.py:128-136", "SOURCE_COEFFICIENT", "PASS_MAPPING_ONLY"),
        ("S03", "T", "completed qualifiedPack atT1", "T_s=T_prev+p_(s-1)-f_s", "Pack", "H_T=sum T_s*Delta_s",
         "T0 entersT1 initialPack", "F03,F06,F10", "data.py:8-20;direct_diagnostics.py:55", "DESIGN_WITH_A_Q", "CONDITIONAL_DESIGN"),
        ("S04", "O", "arrived qualified usablePack atOEM", "O_s=O_prev+qualified f_(s-1)", "Pack", "H_O=sum O_s*Delta_s",
         "O0 accepted-ready before0;not intransit/unaccepted", "F04,F06,F10", "model.py:48-49;direct_diagnostics.py:55", "A_Q_ASSUMPTION_REAL_TIME_UNKNOWN", "CONDITIONAL_NOT_EMPIRICAL_CERTIFICATION"),
        ("S05", "U", "upstream components intransit", "U_s=sum u_r for r<=s<r+20", "kit", "H_U=20N",
         "U0=0", "F09,F11", "XLSB upstreamlead20", "STRICT_DERIVATION", "NOT_ADDITIONAL_STOCK"),
        ("S06", "WIP", "processing notcompleted", "W_s=sum p_r for r<=s<r+1", "Pack-equivalent", "H_W=P",
         "WIP0=0;neverinjectasT", "F09,F11", "XLSB productionlead1", "STRICT_DERIVATION", "NOT_FINISHED_PACK"),
        ("S07", "V", "Pack transport intransit", "V_s=sum f_r for r<=s<r+1", "Pack", "H_V=F",
         "V0=0;neverinjectasO", "F09,F11", "XLSB transportlead1", "STRICT_DERIVATION", "NOT_OEM_STOCK"),
        ("S08", "C_locked_post", "unreleased fractionafterreveal", "locked_i,t=b_i*(C0-floor(gamma_t*C0))", "component units", "not a prepH term",
         "retainphysicalspace;newusable increments only", "F16_interface", "direct_diagnostics.py:65-76", "FROZEN_CODE", "KEEP_UNCHANGED")]
    table("inventory_state_transition.csv", fields, data)

    fields = ["buffer_form", "node", "material_unit", "bom_or_conversion", "minimum_full_path_periods", "risk_after_reveal",
              "remaining_path_to_oem", "Q_site_holding", "QR_possible_effect", "physical_identifiability", "economic_identifiability",
              "new_Q_value", "source", "claim_limit"]
    data = [
        ("Cell/kit", "battery-supplier_prod", "kit,notliteralCell", "10/6/4 components perPack", 20, "L1release,L2production,L3transport",
         "production1+transport1", "minimum0 underP0 conditions", "ratecoupling may alterreachableendpoints;Cwaiting notforcedby c/f alone",
         "PASS_SOURCE_FORM", "CONDITIONAL_PARAMETERS_AND_SETS", "NULL_NOT_COMPUTED", "data.py:5-21;source.py batterygate",
         "C->T changesformandlocation;noindependent fullfactorialcausality"),
        ("T1 Pack", "battery-supplier_inv", "Pack", "1kit->1completedPack", 21, "L3transport",
         "transport1", "minimum0 underP0 conditions", "finiteperperiodproduction canforcepositiveH_T withoutcalendar",
         "PASS_SOURCE_FORM", "CONDITIONAL_PARAMETERS_AND_SETS", "NULL_NOT_COMPUTED", "source.py batterygate;direct_diagnostics.py:55",
         "T>0 inone returnedpolicy notproofeconomicnecessity"),
        ("OEM Pack", "zp7", "qualifiedusablePack", "1:1Pack movement", 22, "no directL1-L3;wholeBOM/due constraintsremain",
         "0 beforeOEMassembly0", "minimum0 underP0 andA_Q", "finiteperperioddispatch canforcepositiveH_O withoutcalendar",
         "PASS_SOURCE_STATE;A_Q_REQUIRED", "CONDITIONAL_PARAMETERS_AND_SETS", "NULL_NOT_COMPUTED", "source.py transportidentity;model.py:48-49",
         "physicalarrivalalone notempiricalacceptancecertificate")]
    table("buffer_form_identifiability.csv", fields, data)

    fields = ["position", "state_coordinate", "optimal_objective", "R0_min", "R0_max", "R1_min", "R1_max",
              "number_equal_service_equal_cost_policies", "unique_policy", "substitution_test", "theoretical_outer_bound",
              "scope", "status"]
    data = [
        ("PROD", "C0", "NULL_NOT_COMPUTED", "NULL", "NULL", "NULL", "NULL", "NULL_NOT_COMPUTED", "NOT_CERTIFIED",
         "changeC while preservefullBOM,floorrelease,resource,budgetandV/Gstar", "C0<=floor(B/a);sourcebounds andsupply maytighten",
         "NEW_B0_ONLY; notoldarchivedlabels", "PROTOCOL_ONLY"),
        ("T1", "T0", "NULL_NOT_COMPUTED", "NULL", "NULL", "NULL", "NULL", "NULL_NOT_COMPUTED", "NOT_CERTIFIED",
         "T->O needsW,preptransport,qualification,cost andsameoptimalset", "T0<=min(C_pre_sum,floor(B/a))",
         "NEW_B0_ONLY; notold(304,1,0)optimality", "PROTOCOL_ONLY"),
        ("OEM", "O0", "NULL_NOT_COMPUTED", "NULL", "NULL", "NULL", "NULL", "NULL_NOT_COMPUTED", "NOT_CERTIFIED",
         "samePack earlieravailability notsamepreparationcostorresources", "O0<=min(C_pre_sum,F_pre_sum,floor(B/a))",
         "NEW_B0_ONLY; oldeconomicpairisbackgroundnotnewcertificate", "PROTOCOL_ONLY")]
    table("buffer_position_identifiability.csv", fields, data)
    print("Design tables written: events9, states8, forms3, positions3; no model data assigned")


if __name__ == "__main__":
    main()
