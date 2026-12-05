"""Write design registers, not model inputs or an experiment execution queue."""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent
SOURCE = "src/prefab_v25/source.py:68; src/prefab_v25/data.py:5; original XLSB arcs/BOM/demands"
EQ = "docs/phase22_model_extension_design/pre_disruption_state_transition_equations.md:E01-E19"
FORMAL = "artifacts/v25_phase22_20261110_222857/formal_managerial_scenario_grid.csv"
REPORT = "b0_parametric_research_design.md"


def table(name, fields, values):
    with (OUT / name).open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(dict(zip(fields, row)) for row in values)


def main():
    fields = ["design_id", "row_type", "state_or_window", "path", "upstream_lead", "production_lead",
              "transport_lead", "completion_time", "window_value", "reachable_forms_by_time_only",
              "late_action_witness", "parameter_class", "condition", "unknown_operating_bound", "source", "status"]
    values = []
    for key, state, path, prod, trans, time, witness in [
        ("W01", "C@battery-supplier_prod", "upstream->PROD", 0, 0, 20, "u[-20]=C; receipt0"),
        ("W02", "T@battery-supplier_inv", "upstream->PROD->T1", 1, 0, 21, "u[-21]=T;p[-1]=T;receipt0"),
        ("W03", "O@zp7", "upstream->PROD->T1->OEM", 1, 1, 22, "u[-22]=O;p[-2]=O;f[-1]=O;receipt0")]:
        values.append((key, "PATH", state, path, 20, prod, trans, time, "NULL", state, witness,
                       "STRICT_DERIVATION_FROM_SOURCE", "Zero dedicated opening; receipts by0-; no crossing jobs",
                       "NULL", SOURCE + "; " + EQ, "NECESSARY_TIME_ONLY; SUFFICIENT_ONLY_UNDER_P0_QUOTAS"))
    for value, forms, condition in [(0, "NONE", "no prep period"), (19, "NONE", "first threshold minus1"),
                                    (20, "C", "first threshold"), (21, "C|T", "second threshold"),
                                    (22, "C|T|O", "third threshold"), (23, "C|T|O", "third threshold plus1; P0 plateau")]:
        values.append((f"W{value}", "STRUCTURAL_SCENARIO", f"W={value}", "same source paths", 20, 1, 1,
                       "NULL", value, forms, "latest-start construction in report", "SCENARIO_ASSUMPTION_WITH_DERIVED_LEVEL",
                       condition, "NULL_ENTERPRISE_W", REPORT + ":section3", "DESIGN_ONLY_NOT_EXECUTABLE"))
    values.append(("W99", "UNKNOWN", "P1 extra calendar breakpoints", "dated quota-dependent", 20, 1, 1,
                   "NULL", "NULL", "NULL", "NULL", "UNKNOWN", "Needs committed period quotas",
                   "NULL", REPORT + ":section3-5", "BLOCK_CALENDAR_UNSPECIFIED"))
    table("preparation_window_breakpoints.csv", fields, values)

    fields = ["parameter_id", "symbol", "meaning", "unit", "normalization", "theoretical_lower",
              "theoretical_upper", "baseline_value", "empirical_lower", "empirical_upper", "parameter_class",
              "derivation", "critical_surface", "conditions_and_limits", "source", "status"]
    values = [
        ("N01", "D", "Pack-equivalent BEV demand", "Pack", "1 Pack per BEV", 3003, 3003, 3003, 3003, 3003,
         "SOURCE_DATA", "sum Pack in3003VIN BOM", "NOT_A_CAPACITY", "Same frozen instance only", SOURCE, "PASS_SOURCE"),
        ("N02", "gamma_min_positive", "minimum positive frozenL1 release", "ratio", "NONE", "1/4", "1/4", "1/4", "NULL", "NULL",
         "STRICT_DERIVATION_OF_FROZEN_STRESS_ASSUMPTION", "min positive factor across55 profiles", "floor(gamma*C)",
         "Not a real-event estimate; use selectedOmega identity", FORMAL, "PASS_DOMAIN_CONSTANT"),
        ("N03", "C_cap", "terminal component service-usefulness ceiling", "kit", "C_cap/D=4", 0, 12012, "NULL", "NULL", "NULL",
         "STRICT_DERIVATION", "ceil(D/(1/4)); enough to releaseD at every positive factor", "C=C_cap",
         "Representative-preserving only; source stock constraints still apply; not all points feasible", REPORT + ":section4", "CONDITIONAL_SAFE_OUTER_BOUND"),
        ("N04", "C_pre_sum", "dedicated window-total pre-production quota", "Pack/window", "alpha=C_pre_sum/D", 0, 3003,
         "NULL", "NULL", "NULL", "SCENARIO_ASSUMPTION_WITH_DERIVED_RESEARCH_DOMAIN", "Nonnegative integer0..D; T+O<=D dominance",
         "T+O=C_pre_sum", "Not Pack/period or actual spare; zero-cost raw optima beyond dominance domain retained separately",
         REPORT + ":section4", "CONDITIONAL_NOT_CALIBRATED"),
        ("N05", "F_pre_sum", "dedicated window-total pre-transport quota", "Pack/window", "phi=F_pre_sum/D", 0, 3003,
         "NULL", "NULL", "NULL", "SCENARIO_ASSUMPTION_WITH_DERIVED_RESEARCH_DOMAIN", "O<=D suffices for service-relevant representatives",
         "O=F_pre_sum", "Not actual spare; forward transport1:1; no extra use", REPORT + ":section4", "CONDITIONAL_NOT_CALIBRATED"),
        ("N06", "alpha,phi", "demand-normalized quotas", "dimensionless", "quota/3003", 0, 1, "NULL", "NULL", "NULL",
         "STRICT_DERIVATION_OF_SCENARIO_DOMAIN", "integer quota grid has step1/3003", "integer active-set partitions",
         "Full research domain not sampled utilization percentages", REPORT + ":section4", "CONDITIONAL_DOMAIN_ONLY"),
        ("N07", "S_pre", "dedicated kit supply window commitment", "kit/window", "S_pre/D", 0, 15015, "NULL", "NULL", "NULL",
         "SCENARIO_ASSUMPTION_WITH_DERIVED_RESEARCH_DOMAIN", "C_cap+D=15015 outer useful-material ceiling", "C+T+O=S_pre",
         "No procurement or resource commitment observed; physical bounds may be tighter", REPORT + ":section4", "BLOCK_BASELINE_UNKNOWN"),
        ("N08", "U_pre", "shared upstream component-output quota", "component units/window", "U_pre/(20D)", 0, 300300,
         "NULL", "NULL", "NULL", "SCENARIO_ASSUMPTION_WITH_DERIVED_RESEARCH_DOMAIN", "20*(C_cap+D);20=10+6+4",
         "20(C+T+O)=U_pre", "Not per-SKU independent capacity; no source2058 transfer", REPORT + ":section4-5", "BLOCK_BASELINE_UNKNOWN"),
        ("N09", "material_demand_i", "finished-demand component requirement", "component units", "b_i*D", "30030;18018;12012", "30030;18018;12012",
         "30030;18018;12012", "NULL", "NULL", "STRICT_DERIVATION", "(10,6,4)*3003", "Not L1 stock cap",
         "Not actual purchases; L1 release can require more stock", SOURCE, "PASS_DERIVATION"),
        ("N10", "N_P_max", "max formable finishedPack for fixed parameters", "Pack", "denominator for eta", 0, 3003, "NULL", "NULL", "NULL",
         "STRICT_DERIVATION_CONDITIONAL_ON_SCENARIO", "P0 W>=21:min(D,S_pre,C_pre_sum,floor(U_pre/20)); else0",
         "F_pre_sum=N_P_max", "P1 requires same lead-aware quota network; calendars unknown", REPORT + ":section4", "CONDITIONAL_P0; P1_BLOCK"),
        ("N11", "eta", "transport quota / max formablePack", "dimensionless", "F_pre_sum/N_P_max", 0, 1, "NULL", "NULL", "NULL",
         "STRICT_DERIVATION_CONDITIONAL_ON_SCENARIO", "clip transport quota to usefulN_P_max; if denominator0 useNULL and flag",
         "eta=1", "Reporting normalization; denominator exogenous to chosen policy; no F=eta*(T+O) constraint", REPORT + ":section4", "CONDITIONAL"),
        ("N12", "c_s,fbar_s,up_s", "period-specific dedicated quota calendars", "Pack/period;components/period", "sum(c_s)=C_pre_sum;sum(fbar_s)=F_pre_sum",
         0, "NULL", "NULL", "NULL", "NULL", "UNKNOWN", "Do not repeat post294; no uniform weights assigned",
         "prefix material/production/dispatch bottlenecks", "Nested date-anchored calendars required for pureW comparisons", REPORT + ":section5", "BLOCK_P1_NUMERIC"),
        ("N13", "U_site_pre", "dedicated available site storage", "kit;Pack or compatible physical volume", "unit-specific",
         0, "NULL", "NULL", "NULL", "NULL", "UNKNOWN", "P0 nonbinding is explicit relaxation; P1 needs bounds",
         "inventory=storage limit", "Do not extend date-specific99999 as observed preparation capacity", EQ + ":E06", "BLOCK_P1_NUMERIC")]
    table("normalized_capacity_design.csv", fields, values)

    fields = ["cost_id", "parameter_or_boundary", "definition", "unit", "baseline_value", "lower_bound", "upper_bound",
              "parameter_class", "threshold_formula", "comparison_requirement", "identifiability_limit", "source", "status"]
    values = [
        ("K01", "a", "one delivered kit preparation price with declared inclusions", "money/kit", "NULL", "STRICTLY_POSITIVE", "NULL", "UNKNOWN",
         "unit of account only: a/a=1", "same currency,date,tax,ownership and account", "1 is not an observed monetary price", REPORT + ":section6", "BLOCK_ACCOUNT_MAPPING"),
        ("K02", "r_processing", "k_P/a", "dimensionless", "NULL", 0, "NULL", "SCENARIO_ASSUMPTION; FINITE_RANGE_UNKNOWN",
         "-(DeltaN+other normalized fees)/DeltaP", "same service and feasibility; DeltaP!=0", "Pack total minus Cell is not pure processing", REPORT + ":section6", "CONDITIONAL_SYMBOLIC"),
        ("K03", "r_transport", "k_F/a", "dimensionless", "NULL", 0, "NULL", "SCENARIO_ASSUMPTION; FINITE_RANGE_UNKNOWN",
         "-(DeltaN+r_P*DeltaP+other fees)/DeltaF", "same service; DeltaF!=0", "200USD second-life quote not this lane", REPORT + ":section6", "CONDITIONAL_SYMBOLIC"),
        ("K04", "r_holding_T1", "h_T/a", "1/source-period", "NULL", 0, "NULL", "UNKNOWN",
         "-(DeltaN+r_P*DeltaP+r_F*DeltaF+other fees)/DeltaA_T", "same service; DeltaA_T!=0; matched time account",
         "P0 JIT yieldsA_T=0: not identifiable", REPORT + ":section6", "BLOCK_P0_EFFECT; P1_CONDITIONAL"),
        ("K05", "r_holding_OEM", "h_O/a", "1/source-period", "NULL", 0, "NULL", "UNKNOWN",
         "-(DeltaN+r_P*DeltaP+r_F*DeltaF+other fees)/DeltaA_O", "same service; DeltaA_O!=0",
         "P0 JIT yieldsA_O=0; no forced dwell introduced", REPORT + ":section6", "BLOCK_P0_EFFECT; P1_CONDITIONAL"),
        ("K06", "r_holding_C", "h_C/a", "1/source-period", "NULL", 0, "NULL", "UNKNOWN",
         "same affine formula usingDeltaA_C", "kit-period not literalcell-period", "P0 JIT yieldsA_C=0", REPORT + ":section6", "CONDITIONAL_ACCOUNT_REQUIRED"),
        ("K07", "G_pipe", "nonduplicated procurement/WIP/transit financing or included quote", "money", "NULL", 0, "NULL", "UNKNOWN",
         "P0 exposures20N,P,F; separate time intervals", "no duplicated quoted cost or material rebuy", "Cannot silently set missingfees0", EQ + ":E17", "BLOCK_ACCOUNT_REQUIRED"),
        ("K08", "beta", "B_pre/(a*D)", "dimensionless kit-demand purchasing power", "NULL", 0, "NULL", "SCENARIO_ASSUMPTION; CASH_MAPPING_UNKNOWN",
         "beta_req(v)=B_req(v)/(aD)", "a>0 and same actual or declared scenario money budget", "Old B=rK is not automaticnewB; coststaticsmustfix account", REPORT + ":section6", "CONDITIONAL_NORMALIZATION; NUMERIC_BLOCK"),
        ("K09", "general_pair_boundary", "DeltaN+rP*DeltaP+rF*DeltaF+sum(rh*DeltaA)+DeltaGpipe/a=0", "normalized money",
         "NULL", "NULL", "NULL", "STRICT_DERIVATION", "r_j*=-(other fee differences)/Delta exposure_j",
         "sameV; both reachable and affordable; on global lower envelope", "Zero denominator means no crossing or persistent tie; negative roots outside nonnegative domain",
         REPORT + ":section6", "PASS_IDENTITY_NOT_GLOBAL_SOLUTION"),
        ("K10", "T_to_O_one_Pack", "DeltaN=DeltaP=0;DeltaF=1", "normalized money", "NULL", "NULL", "NULL", "STRICT_DERIVATION",
         "rF+rhT*DeltaAT+rhO*DeltaAO+other exposure differences=0", "replacement reachable; equal maximumservice",
         "P0: siteDeltaA=0, pipeDeltaV=1; equal only zero relevant incremental fees", REPORT + ":section6", "CONDITIONAL_SUBSTITUTION_TEST"),
        ("K11", "budget_service_step", "B_req(v)=min G(w) with allscenario service>=v", "money", "NULL", 0, "NULL", "STRICT_DERIVATION",
         "V(B)=max integer v:B_req(v)<=B", "sameOmega and parameter identity; never compute in this task",
         "v physicallyunattainable => B_req=+infinity, not missingzero", REPORT + ":section6", "DESIGN_ONLY"),
        ("K12", "legacy_r_PC", "totalPack/content engineering proxy", "ratio", "27/19", "1.30", "1.57", "LITERATURE_PROXY",
         "Only account bridge kP=r-1,kF=r*delta when all other fees excluded by specification",
         "Algebra bridge is not calibrated process/freight decomposition", "Do not assign to B0 increments",
         "docs/phase22_b0_industry_evidence/b0_parameter_ranges.csv:P14-P15", "REFERENCE_ONLY_NOT_ASSIGNED")]
    table("relative_cost_threshold_design.csv", fields, values)

    fields = ["design_id", "row_type", "research_question_or_factor", "levels_or_domain", "parameter_class", "crossed_factors",
              "controlled_conditions", "response_and_evidence", "predefined_design_rule", "claim_limit", "status"]
    values = [
        ("F01", "FACTOR", "Buffer form-position availability", "NONE|C|T|O|CT|CO|TO|CTO", "SCENARIO_ASSUMPTION",
         "W,risk,quotas,cost", "samemoney and physical resource account", "V andR0/R1 coordinate ranges",
         "mask excludes states only; never forcepositive share", "CellonlyPROD; PackT1/OEM: not fully crossedcausal design", "DESIGN_ONLY"),
        ("F02", "FACTOR", "W", "0|19|20|21|22|23 sourceperiods", "SCENARIO_ASSUMPTION_WITH_DERIVED_LEVEL",
         "mask,quota resolution", "sameOmega,cost; declare fixedtotal vs fixedcalendar",
         "reachable support; V; plateau", "all criticalpoints and adjacentregions retained", "No real warningwindow claim", "DESIGN_ONLY"),
        ("F03", "FACTOR", "Disruption location and stress", "frozenNR,27core,27recovery; exact subset identities", "FROZEN_SCENARIO_ASSUMPTION",
         "mask,W,resource", "same amplitude/duration/recovery acrosslocation comparisons", "Vloss,ablation,optimalset",
         "independent risk contrasts vs preexisting robustsets separately", "Do not automaticallypool55 or invent joint risk", "DESIGN_ONLY"),
        ("F04", "FACTOR", "C_pre_sum,F_pre_sum", "integer0..3003 each; normalizedstep1/3003", "SCENARIO_ASSUMPTION_WITH_DERIVED_DOMAIN",
         "W,material,mask,cost", "keep supply and otherquota fixed; identical riskcatalog",
         "activeconstraint surfaces and V/R1 transitions", "derive complete integerdomain partitions before finite executionplan",
         "not utilizationlevels or prescribed massivegrid", "DESIGN_ONLY"),
        ("F05", "FACTOR", "Supply and upstreamquota", "S_pre0..15015;U_pre0..300300 outeruseful domains", "SCENARIO_ASSUMPTION_WITH_DERIVED_DOMAIN",
         "production,transport,W", "BOM20 sharedoutput; date profile ifP1",
         "material bottleneck andzeroformation", "declare nonbinding envelope vs finitebottleneck; no silent unlimitedsupply",
         "current valuesNULL; boundsnotactualcapacity", "NUMERIC_BLOCK"),
        ("F06", "FACTOR", "Relativefees andbudget", "nonnegative feecone; finiteboundsNULL; beta>=0", "SCENARIO_ASSUMPTION; NUMERIC_UNKNOWN",
         "same-serviceplans and masks", "samea,ledger,Omega,resources", "lower-envelope boundaries andB_req(v)",
         "all validtie surfaces and neighboringfeasible regions; no arbitrary10/50/90percent grid",
         "conditional mechanisms only", "NUMERIC_BLOCK"),
        ("F07", "FACTOR", "Temporalresolution", "P0 concentratedtotalquota vs P1 datedquota", "SCENARIO_ASSUMPTION",
         "W,holding,coupledcapacity", "sameunit totals,supply,account; explicitstorage scope",
         "projectiongap,holding exposure and plateau", "P0 exactrelaxation and P1 prefixes; keep negativeeffects",
         "P1 calendarbaselineNULL", "P1_NUMERIC_BLOCK")]
    experiments = [
        ("E00", "Zero/nonzero formation", "NONE and alltimereachable masks", "W x quota x supply", "physical sourcechain andzeroopening",
         "reachability witnesses; no optimumcomputed", "retain W<20 andzeroquota cases", "No free protectedopening"),
        ("E01", "Form andposition protection", "7nonempty masks plusNONE", "F01 x frozenrisk x declaredparameters", "sameaccountB,a andresourcequanta",
         "V,V/D,serviceablation,R0/R1", "test everyallowedmask; unavailable statesreportstructuralzero", "No forcedminimum inventory"),
        ("E02", "Disruptioninteraction", "matchedL1/L2/L3 core; recovery separately", "F03 x F01", "same stressduration/severityandbudget",
         "position-set changes andfixedpolicyservice", "all frozenmatched labels; no Q-based selection", "not real-eventcausality"),
        ("E03", "Windowcriticalregions", "0,19,20,21,22,23", "F02 x F07 x reachablemasks", "fixedtotalquota vs fixedcalendar separate",
         "support entry andplateau; V/R1", "P0 W>=22 plateau mustbereported", "cannot guaranteelongW value"),
        ("E04", "Productiontransportcoupling", "complete discretequota regions", "F04 x F05 x W", "samecostandbudget; no source294 extrapolation",
         "activeconstraints andsaturation", "prune onlyproven dominated/redundant regions", "no proposednumberofoptimizecalls"),
        ("E05", "Costthresholds", "valid lower-envelope fee regions andtie surfaces", "F06 x availability x risk", "fixserviceexactly beforeeconomiccomparison",
         "costminimizers andprojectionrange", "negative rootsdiscard bydomain; persistenttiesretain", "pairwise crossingnotglobal proof"),
        ("E06", "Holdingidentifiability", "P0 zeroexposure; P1 nonzero onlyif calendarjustified", "F07 x rhT,rhO x W", "samefees andnojit-blocking invention",
         "DeltaA andeconomicset; inabilitytoidentify", "P0 negativecontrol mandatory", "no claimholding valueifallDeltaA0"),
        ("E07", "Budgeteffect", "integer serviceB_req(v) steps0..D", "beta x fixedcost/physicalparams", "a>0 sameaccount andOmega",
         "marginalnextvehiclecash;slack cause", "infeasiblev retain +infinity; no forcefullspending", "budgetbindingnotassumed"),
        ("E08", "Multipleoptimaandstability", "R0,R1,R2; exactthresholdandneighborregions", "allaccepted finitecells", "keepcertifiedV,Cstar fixed",
         "coordinatebounds,disjoint projections,substitutionwitnesses", "fullprojectionorPARTIAL; no epsilonweights", "no single-returnsolutionpositionclaim"),
        ("E09", "Static benchmark/aggregation", "staticA,P0,P1", "sameparameteraccount anddomain", "prove state-domaininclusionfirst",
         "serviceupperboundgap andsetdifferences", "onlysameledger inclusionjustifiesupperbound", "oldpriceA vsnewledger notautomaticallyfair")]
    for key, question, levels, crossed, controlled, response, rule, limit in experiments:
        values.append((key, "EXPERIMENT_FAMILY", question, levels, "DESIGN_NOT_RESULT", crossed, controlled,
                       response, rule, limit, "NOT_EXECUTABLE_PENDING_PROTOCOL"))
    table("experiment_factor_matrix.csv", fields, values)

    fields = ["gap_id", "item", "parameter_class", "known_or_derived", "remaining_unknown", "P0_impact", "P1_impact",
              "closure_condition", "priority", "formal_change_made", "status"]
    values = [
        ("G01", "EnterpriseW", "UNKNOWN", "20/21/22 structuralcuts", "real preparationpermission/calendar", "not neededforconditionalWscenarios", "neededforoperationalclaim", "approve scenariointerpretation; actualW remainsNULL", "MAJOR", False, "OPEN"),
        ("G02", "Allocatedquota values", "SCENARIO_ASSUMPTION", "production/transport usefuldomain0..D", "finiteapproved numericinstances", "matrixnotfrozen", "matrixnotfrozen", "approve domainpartition/executioncells without favorableoutcomeselection", "CRITICAL", False, "OPEN"),
        ("G03", "Supply andupstream", "UNKNOWN", "kit and20output relation; usefulouterceiling", "commitments or explicitresearchquota", "no free/unlimitedsupply default", "needsdateprofile", "declareS_pre,U_pre andallsourcebounds", "CRITICAL", False, "OPEN"),
        ("G04", "P1 calendars", "UNKNOWN", "leadaware cumulativeequations", "datedcapacity/availabilityshape", "P0 concentrates byspecification", "BLOCK", "approve justified quota calendar; do notrepeat294 orassumeuniform", "CRITICAL", False, "OPEN"),
        ("G05", "Inventoryspace", "UNKNOWN", "sourcepostbounds kept", "prepavailable sitecapacity", "explicitnonbindingrelaxation", "BLOCK", "state physicalorapproved scenariospace; retainnormalreservation", "MAJOR", False, "OPEN"),
        ("G06", "Budgetledger", "UNKNOWN", "beta=B/(aD) iffmatched money andpositivea", "currenta,B andexpenseinclusions", "numericalaccountBLOCK", "numericalaccountBLOCK", "approve singlematerialacquisition and incrementalfeeaccount", "CRITICAL", False, "OPEN"),
        ("G07", "Relativefee ranges", "UNKNOWN", "nonnegative cone andaffineboundaries", "finitebaseline/boundsNULL", "symbolictheorypossible", "numericprotocolBLOCK", "complete symbolicthresholdregions orapprove evidence-backed instancefamilies", "CRITICAL", False, "OPEN"),
        ("G08", "Nodeholding exposure", "STRICT_DERIVATION", "P0 JIT yieldszeroAC,AT,AO", "P1 positiveexposure source", "holdingcontrastunidentifiable", "calendarorlegitdwell requirement", "reportnegativefinding; no forcedearlyarrival fordesiredswitch", "CRITICAL", False, "OPEN"),
        ("G09", "Oldrepresentativebug", "SOURCE_CODE_EVIDENCE", "exact_cover minO vs lexT mismatch", "approvedremediation", "doesnotfixit", "doesnotfixit", "separate fixapproval andR0/R1 certification; preserveoldarchive", "CRITICAL", False, "OPEN"),
        ("G10", "Extendedrecoursedomain", "STRICT_DERIVATION", "Ccap12012 exceedsoldbudgetcertification", "allnewbounds andcertifiedvalidity", "needsfullsourceconstraintcheck", "same", "reprove/restrictanalyticcertificate andwarehouseconditions", "CRITICAL", False, "OPEN"),
        ("G11", "C&CG implementation", "SOURCE_CODE_EVIDENCE", "Phase22Direct/analytic; noformalCCGrunner", "newmaster/oracle/block interfaces andcertification", "notrequiredfornoveltyclaim", "notautomaticallyneeded", "separatereview; noV3dropin orLPdualclaim", "MAJOR", False, "OPEN"),
        ("G12", "Optimalsetidentity", "STRICT_DERIVATION", "R0/R1/R2 anddominance-domaindistinction", "exactfullranges andcompletenesscertificates", "designonly", "designonly", "prespecify rawvsshrunkset andPARTIAL rules", "CRITICAL", False, "OPEN"),
        ("G13", "Finiteexperimentprotocol", "SCENARIO_ASSUMPTION", "completefactorrelations andcriticalsurfaces", "approvedfinitequeryplanandresources", "notexecutionready", "notexecutionready", "derive/preregistercells after gates; no pilotnow", "CRITICAL", False, "OPEN"),
        ("G14", "Formpositionconfounding", "SOURCE_DATA", "onlyC@PROD,T@T1,O@OEM", "nofullycrossedstatecounterfactual", "jointmechanismonly", "jointmechanismonly", "limitcausal language; no inventedstate/node", "MAJOR", False, "OPEN")]
    table("parametric_model_data_gap.csv", fields, values)
    print("Design tables written: window10, capacity13, cost12, factor/experiment17, gaps14")


if __name__ == "__main__":
    main()
