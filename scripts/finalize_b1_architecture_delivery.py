"""Freeze B1 design tables and verify delivery, without importing any solver."""
import ast
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/b1_automotive_network_architecture'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def write_csv(name, rows):
    p = OUT / name
    if p.exists():
        raise FileExistsError(p)
    with p.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def literature():
    # UNKNOWN marks unavailable formula-level evidence; it does not assert absence.
    fields = ('source_id,title,authors,issue_year,DOI,URL,access_scope,sets,variables,'
              'constraints,objective,uncertainty_set,theoretical_properties,solution_method,'
              'managerial_question,covered_mechanisms,B1_candidate_difference,'
              'formula_level_gap,novelty_exclusion_status').split(',')
    rows = [
      ['Q21','Optimisation model for multi-item multi-echelon supply chains with nested multi-level products',
       'Quetschlich;Moetz;Otto',2021,'10.1016/j.ejor.2020.08.005','https://doi.org/10.1016/j.ejor.2020.08.005',
       'PUBLIC_FULLTEXT_TEXT_READ_EQ1_17;FIGURE_VISUAL_CHECK_PARTIAL',
       'nodes;items;groups;arcs;periods;BOM;operations','integer flows;inventories;delivery/shortfall;unused capacity',
       'delayed material balance;variant BOM;capacity;joint output;transport equipment;plans',
       'weighted operating surrogate;not robust lexicographic service','deterministic given case inputs',
       'generic model building blocks;no new robustness theorem established here','MILP;CPLEX in paper',
       'multi-item multi-echelon production logistics planning',
       'nested variant BOM;multi-item network;stock and pipeline',
       'formed protective inventory before reveal;robust post-reveal complete fulfillment',
       'alpha activation;shortfall index;Fig12 cardinalities;plan equality versus maxima',
       'BASIC_NETWORK_BOM_NOT_NOVEL'],
      ['POM21','Mitigating Product Shortage Due to Disruptions in Multi-Stage Supply Chains',
       'Luecker;Chopra;Seifert',2021,'10.1111/poms.13286','https://doi.org/10.1111/poms.13286',
       'PRIMARY_ABSTRACT_AND_METADATA;FULLTEXT_UNAVAILABLE',
       'serial stages;product transformations','RMI;reserve capacity;exact domains UNKNOWN',
       'stage protection and capacity;exact equations UNKNOWN','UNKNOWN_AT_FORMULA_LEVEL',
       'supply disruptions;exact law/set UNKNOWN','abstract: echelon RMI-own reserve substitutes;RMI-adjacent downstream reserve complements',
       'UNKNOWN_AT_FORMULA_LEVEL','where to position RMI and reserve capacity',
       'multi-stage transformation;inventory-capacity interaction',
       'shared input use locking;multi-product kit competition;physical formation domain',
       'ALL_VARIABLE_DOMAINS_EQUATIONS_PROOFS_NOT_VERIFIED','NOVELTY_CANNOT_BE_CERTIFIED_WITHOUT_FULLTEXT'],
      ['FORD22','Mitigation strategies against supply disruption risk: a case study at the Ford Motor Company',
       'Sanci;Daskin;Hong;Roesch;Zhang',2022,'10.1080/00207543.2021.1975058',
       'https://doi.org/10.1080/00207543.2021.1975058',
       'MAIN_PUBLIC_EXCERPTS;COMPLETE_OFFICIAL_ONLINE_APPENDIX_TEXT',
       'time;suppliers;capacity options;scenarios','capacity and mitigation choices;inventory;production;exact full domains UNKNOWN',
       'response delays;capacity;inventory;nonanticipativity;full numbering UNKNOWN',
       'expected total cost','scenario-based disruptions and recovery;appendix TTR uncertainty',
       'strategy regions;inventory-reserve-sourcing interactions;full proof scope UNKNOWN',
       'multistage stochastic programming','inventory versus backup capacity and sourcing mitigation',
       'preparation response;combined mitigation;duration uncertainty',
       'fixed network;multi-product BOM form-position preparation;worst on-time complete service',
       'MAIN_MODEL_ALL_EQUATIONS_NOT_FULLY_REVIEWED','COMBINED_MITIGATION_ITSELF_NOT_NOVEL'],
      ['CIE24','A mathematical model for the integrated problem of production network design and inventory positioning',
       'Nguyen Trong Tri Duc;Jirachai Buddhakulsomsiri;Pham Duc Tai',2024,
       '10.1016/j.cie.2024.110170','https://doi.org/10.1016/j.cie.2024.110170',
       'PUBLISHER_ABSTRACT_PROBLEM_AND_CONCLUSION_PREVIEW',
       'single-sourcing multi-period multi-echelon production network;common components',
       'network and inventory positioning;exact domains UNKNOWN',
       'BOM;network sourcing;service;exact equations UNKNOWN',
       'cost/service integration;full formula UNKNOWN','demand uncertainty;exact set/law UNKNOWN',
       'UNKNOWN_AT_FORMULA_LEVEL','MILP;GSM-related positioning from preview;details UNKNOWN',
       'production network and inventory positioning','shared components;network and inventory decisions',
       'post-disruption complete BOM fulfillment;pre-reveal formation and common risk sources',
       'FULL_FORMULA_AND_ALGORITHM_PROOFS_UNAVAILABLE','SHARED_BOM_POSITIONING_NOT_NOVEL'],
      ['EJOR26','Multi-cycle production network design under supply uncertainty',
       'Jaoui;Klibi;El Hachemi;Aouam;Fender',2026,
       '10.1016/j.ejor.2025.09.008','https://doi.org/10.1016/j.ejor.2025.09.008',
       'PUBLISHER_ABSTRACT_INTRO_AND_SECTION_PREVIEW;FULLTEXT_UNAVAILABLE',
       'sites;suppliers;transport modes;planning periods;design cycles;BOM;scenarios',
       'location;capacity;selection;fleet;production;flows;inventory;recourse integrality UNKNOWN',
       'production BOM and supply/transport/production capacities;exact formulation UNKNOWN',
       'cost-oriented strategic network decisions;full expression UNKNOWN',
       'finite Latin-hypercube scenarios;SAA calibration;multistage to multi-cycle two-stage',
       'exact propositions UNKNOWN','partial Benders with scenario creation;cut details UNKNOWN',
       'integrated strategic network and tactical operations under supply uncertainty',
       'BOM plus multiple supply risks plus inventory plus decomposition already covered',
       'fixed topology;formed inventory use locking;worst service;BOM-specific exact certificates',
       'FULL_VARIABLE_DOMAINS_CUTS_AND_THEOREMS_UNAVAILABLE',
       'CLOSEST_METHOD_COMPARATOR;NO_FIRST_INTEGRATION_CLAIM'],
      ['COMMON04','Note-Commonality Strategies: Value Drivers and Equivalence with Flexible Capacity and Inventory Substitution',
       'Van Mieghem',2004,'10.1287/mnsc.1030.0197','https://doi.org/10.1287/mnsc.1030.0197',
       'AUTHOR_FULLTEXT_READ;P421_MATRICES_AND_EQUIVALENCE_VISUALLY_CHECKED',
       'two final products;common and dedicated input stocks;assembly activities',
       'pre-demand stocks;post-demand allocation activities','input-output matrices;stock and demand bounds',
       'expected profit minus inventory cost','joint random demand',
       'commonality reduction;flexible capacity equivalence;adoption conditions',
       'analytical newsvendor-network recourse','commonality value drivers and implementation',
       'flexibility;dedicated complements;substitution;cost thresholds',
       'supply-disrupted conversion paths;finite formation time and shared resources',
       'B1 theorem-level generalization NOT_PROVED','COMMONALITY_AND_FLEXIBILITY_NOT_NOVEL'],
      ['POST97','Modelling the Costs and Benefits of Delayed Product Differentiation',
       'Lee;Tang',1997,'10.1287/mnsc.43.1.40','https://doi.org/10.1287/mnsc.43.1.40',
       'FULL_SCANNED_PDF_ACQUIRED;P41_VISUAL_READ;NOT_FULL_EQUATION_REVIEW',
       'stages;generic and differentiated products;exact full indices not transcribed',
       'inventory and differentiation design;full formula UNKNOWN',
       'stage costs and lead times;full formula UNKNOWN','cost-benefit of delayed differentiation',
       'full distributional specification NOT_REVIEWED','stage inventory and processing/design tradeoffs;exact propositions NOT_REVIEWED',
       'analytical design comparisons;full method NOT_REVIEWED',
       'standardization;modular design;process restructuring',
       'generic WIP flexibility;stage inventory;processing and holding tradeoffs',
       'risk protection versus use locking with finite preparation resources',
       'SCANNED_BODY_NOT_FULLY_OCR_OR_VISUALLY_READ','POSTPONEMENT_NOT_NOVEL'],
      ['MSOM26','Managing Multitier Inventory Networks with Expediting Under Normal and Disrupted Modes',
       'Zhao;Birge;DeValve;Inman',2026,'10.1287/msom.2023.0249','https://doi.org/10.1287/msom.2023.0249',
       'PRIMARY_PUBLISHER_EXTENDED_TEXT_AND_THEOREM_EXCERPTS;NOT_FULL_EQUATION_REVIEW',
       'warehouse;retailers;normal/disrupted modes','base stocks;allocation;expediting',
       'replenishment and pipeline;retailer demand/backlog','long-run expected holding backlog expediting cost',
       'Poisson demand;Markov disruption;pipeline delivered as scheduled',
       'stochastic-program lower bound;centralization criterion;full proof NOT_REVIEWED',
       'stochastic program;base-stock policies','automotive service-parts centralization versus decentralization',
       'inventory location;risk modes;pipeline accounting','manufacturing BOM conversion and formation budget;not service-parts distribution',
       'FULL_MODEL_AND_PROOFS_NOT_EXHAUSTIVELY_REVIEWED','LOCATION_RISK_INTERACTION_ALREADY_STUDIED'],
      ['GSM26','A data-driven approach for strategic inventory placement in multi-echelon supply networks',
       'Svoboda;Minner',2026,'10.1016/j.ejor.2025.06.022','https://doi.org/10.1016/j.ejor.2025.06.022',
       'PRIMARY_PUBLISHER_ABSTRACT',
       'multi-echelon supply network','strategic buffer placement;sizing;full domains UNKNOWN',
       'GSM/service-time structure;exact equations UNKNOWN','inventory optimization;full objective UNKNOWN',
       'unknown demand distribution;explanatory variables','UNKNOWN_AT_FORMULA_LEVEL',
       'data-driven formulation;details NOT_VERIFIED','data-driven strategic buffer placement',
       'multi-echelon buffer design','physical pre-disruption transformations and supply risk',
       'FULL_EQUATIONS_ALGORITHM_UNAVAILABLE','NO_NOVELTY_EXCLUSION_FROM_ABSTRACT'],
      ['BOMDRO26','Material-feasible and dependence-informed distributionally robust lot-sizing for multi-level BOM planning',
       'Shen;Zhu',2026,'10.3934/jimo.2026222','https://doi.org/10.3934/jimo.2026222',
       'PRIMARY_PUBLISHER_ABSTRACT_AND_METADATA',
       'multi-level BOM;tree;assembly;shared components','lot sizes;full domains UNKNOWN',
       'hard component/subassembly material feasibility;finished goods backlog',
       'cost-risk tradeoff;full formula UNKNOWN','joint demand-yield Wasserstein ambiguity;box support',
       'abstract finite material counterpart;exact proofs NOT_REVIEWED',
       'master-separation;exact certificate details NOT_REVIEWED',
       'dependence-aware material-feasible planning','BOM feasibility;shared components;robust separation',
       'pre-reveal formed inventory and policy-dependent interruption resource criticality',
       'FULL_MODEL_PROOFS_NOT_REVIEWED','HARD_BOM_FEASIBILITY_AND_BOM_SEPARATION_NOT_NEW_BY_THEMSELVES'],
      ['GBOM25','Data-driven diagnosis framework for platform product supply chains under disruptions',
       'Li;Cai;Guo;Qu;Huang',2025,'10.1080/00207543.2024.2407915','https://doi.org/10.1080/00207543.2024.2407915',
       'PRIMARY_PUBLISHER_ABSTRACT_APPENDIX_EXCERPTS_AND_UNIVERSITY_METADATA',
       'GBOM;platform products;hierarchical supply network','diagnostic quantities;not verified optimization policy variables',
       'FMEA diagnosis and configuration relations;full formulas NOT_REVIEWED',
       'diagnosis focus;remedy optimization not implemented in cited scope',
       'disruption diagnosis;not verified robust uncertainty set','UNKNOWN_AT_FORMULA_LEVEL',
       'data-driven diagnosis;FMEA','root causes across supply chain and product configurations',
       'GBOM product configuration risk diagnosis','optimization with formed protective inventory and exact robust service',
       'FULL_EQUATION_REVIEW_NOT_COMPLETED','GBOM_RISK_DIAGNOSIS_NOT_NOVEL'],
      ['ARO24','Adaptive robust optimization for lot-sizing under yield uncertainty',
       'Metzker Soares;Thevenin;Adulyasak;Dolgui',2024,'10.1016/j.ejor.2023.08.036',
       'https://doi.org/10.1016/j.ejor.2023.08.036','PRIMARY_PUBLISHER_ABSTRACT_INTRO_AND_HIGHLIGHTS',
       'periods;single item','adaptive lot sizes;setups;exact domains NOT_REVIEWED',
       'yield-dependent inventory;backlog;quadratic uncertainty terms',
       'cost-based adaptive robust planning','budgeted yield uncertainty;progressive yield revelation',
       'myopic-policy optimality under assumptions;full proof NOT_REVIEWED',
       'MILP approximation;exact CCG claimed for adaptive model in abstract',
       'reactive lot sizing under uncertain yield',
       'robust adaptive inventory-production;CCG','multi-product BOM formed buffers;all risk trajectory revealed at tau',
       'FULL_EQUATIONS_AND_PROOFS_NOT_REVIEWED','ROBUST_PRODUCTION_INVENTORY_CCG_NOT_NOVEL'],
      ['FLEX24','Managing flexibility in stochastic multi-level lot sizing problem with service level constraints',
       'Sereshti;Adulyasak;Jans',2024,'10.1016/j.omega.2023.102957',
       'https://doi.org/10.1016/j.omega.2023.102957','PRIMARY_PUBLISHER_ABSTRACT_AND_PREVIEW',
       'multi-level BOM;component external demand;scenarios',
       'first-stage setups and production;selected recourse quantities',
       'material and service constraints;full equations UNKNOWN',
       'stochastic service-constrained lot-sizing;exact objective UNKNOWN',
       'demand scenarios;two-stage stochastic','static versus adaptive flexibility value;full proofs UNKNOWN',
       'two-stage stochastic program;algorithm details UNKNOWN',
       'value of production flexibility across BOM levels',
       'BOM flexibility and stage-adaptive production',
       'pre-reveal protective formation versus post-disruption use locking',
       'FULL_FORMULA_REVIEW_UNAVAILABLE','BOM_FLEXIBILITY_AND_TWO_STAGE_DECISIONS_NOT_NOVEL'],
      ['MPC26','Column generation in column-and-constraint generation for adjustable robust optimization with Interdiction-type linking Constraints',
       'Lefebvre;Schmidt;Thuerauf',2026,'10.1007/s12532-025-00300-3',
       'https://doi.org/10.1007/s12532-025-00300-3','OPEN_FULLTEXT_KEY_ASSUMPTIONS_1_6_AND_SECTIONS_2_4_READ;NOT_EXHAUSTIVE_FULL_PAPER',
       'first-stage feasible set;compact uncertainty;scenario recourse sets',
       'mixed integer recourse;binary interdiction linking subset',
       'only linking of form 0<=y_i<=u_i(1-x_i);closed recourse convex hull',
       'min first-stage plus worst recourse cost',
       'discrete or specified polyhedral/quasiconvex cases;exact adversarial oracle',
       'stronger convex-hull extended master under linking assumptions',
       'CCG plus column generation;branch and price;CG heuristic',
       'scale exact adjustable robust integer recourse',
       'integer recourse;strengthened CCG;master-oracle coordination',
       'multi-unit material RHS and floor release not directly binary interdiction;BOM certificates need proof',
       'ALL_ALGORITHM_AND_PROOF_DETAILS_NOT_EXHAUSTIVELY_REVIEWED',
       'STRENGTHENED_INTEGER_CCG_NOT_NOVEL_BY_NAME']]
    write_csv('13_literature_model_comparison.csv',[dict(zip(fields,row,strict=True)) for row in rows])


def finalize():
    literature()
    data=json.loads((OUT/'data_audit.json').read_text(encoding='utf-8'))
    static=json.loads((OUT/'static_verification.json').read_text(encoding='utf-8'))
    decision=dict(task='B1 Automotive BOM Network Robust Inventory Optimization - Scientific Model Architecture',
        date='2026-12-03', architecture='CONDITIONAL_FOR_HUMAN_REVIEW',
        source_workbook_sha256=data['source_sha256'], baseline_HEAD=static['HEAD'],
        baseline_B0='PRESERVED_SPECIAL_CASE_ONLY', B0_U0_modifications=0,
        original_nodes=12,original_arcs=11,nonVIN_materials=49,VIN_orders=28000,
        direct_BOM_configurations=104,BOM_max_depth_edges=2,
        genuine_shared_inputs_across_multiple_nonVIN_assemblies=0,
        formulation='UNIFIED_ACTIVITY_HYPERGRAPH_EVENT_TIME_TWO_STAGE_INTEGER_RECOURSE',
        primary_objective='MAX_WORST_ON_TIME_COMPLETE_VEHICLES_UNDER_DECLARED_PREPARATION_BUDGET',
        secondary_objective='MIN_SAME_PREPARATION_COST_AT_EXACT_PRIMARY_OPTIMUM',
        nonanticipativity='SINGLE_PRE_REVEAL_TRAJECTORY;FULL_RISK_TRAJECTORY_REVEALED_AT_TAU',
        uncertainty='INDEPENDENT_B1_CANDIDATE;NUMERIC_SET_NOT_FROZEN;B0_UNCHANGED',
        model_design='CONDITIONAL_SPECIFICATION;NOT_IMPLEMENTATION_ACCEPTANCE',
        real_case_economic_calibration='BLOCK', real_case_operational_calibration='PARTIAL_RAW_STRUCTURE_NOT_PREPARATION_CALIBRATION',
        raw_case_complete_replication='BLOCK_PENDING_PLAN_SEMANTICS_AND_UNRESOLVED_SOURCE_DETAILS',
        theory='COUNTEREXAMPLES_VERIFIED;CANDIDATE_PROPOSITIONS_NOT_NOVELTY_CERTIFIED',
        candidate_algorithm='BOM_AWARE_CUT_STRENGTHENED_SCENARIO_GENERATION;NOT_SELECTED_OR_IMPLEMENTED',
        algorithm_necessity='UNDETERMINED_WITHOUT_DIRECT_BENCHMARK',
        final_novelty_acceptance='BLOCK_PENDING_CLOSEST_FULLTEXT_AND_NEW_PROOFS',
        formal_experiment_readiness='BLOCK', solver_execution_authorized=False,
        gurobi_imports=0,gurobi_environment_initializations=0,new_optimize_calls=0,
        ML_fits=0,B1_solver_implemented=False,formal_experiments=0,automatic_PR_merges=0,
        protected_files_verified=static['protected_files_verified'],
        explicit_limits=['POM21 CIE24 EJOR26 main fulltext not acquired',
            'Ford main excerpts plus full official supplement;not complete main formula audit',
            'Q21 full text accessible;selected figure/formula visual details unverified',
            'POST97 scanned PDF acquired;only selected pages visually read',
            'planned_flow fixed equality versus maximum unresolved',
            'order releases and empirical receiving delay unavailable',
            'dedicated preparation capacities and complete monetary costs uncalibrated',
            'B1 numeric uncertainty and medium/large instance manifests not frozen'],
        stop_state='AWAITING_HUMAN_ARCHITECTURE_REVIEW_NO_EXECUTION')
    (OUT/'18_B1_architecture_decision.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2),encoding='utf-8')
    expected={f'{i:02d}' for i in range(1,25)}
    found={p.name[:2] for p in OUT.iterdir() if re.match(r'^\d\d_',p.name)}
    assert expected==found,(expected-found,found-expected)
    model=(OUT/'07_B1_complete_mathematical_model.md').read_text(encoding='utf-8')
    tags=re.findall(r'\\tag\{B1\.(\d+)\}',model)
    assert tags==[f'{i:02d}' for i in range(1,40)]
    # Static AST gate: these new helpers may not import or call a solver.
    new_scripts=[ROOT/'scripts'/n for n in ('audit_b1_original_data.py','verify_b1_architecture.py','finalize_b1_architecture_delivery.py')]
    for path in new_scripts:
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node,(ast.Import,ast.ImportFrom)):
                names=[a.name for a in node.names]+[getattr(node,'module','') or '']
                assert not any('gurobi' in n.lower() for n in names),path
            if isinstance(node,ast.Call):
                assert getattr(node.func,'attr','')!='optimize',path
    with (OUT/'protected_input_sha256.csv').open(encoding='utf-8-sig',newline='') as f:
        protected=list(csv.DictReader(f))
    assert all(sha(Path(r['path']))==r['sha256'] for r in protected)
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    assert head==static['HEAD']
    tracked=subprocess.check_output(['git','diff','--name-only'],cwd=ROOT,text=True).splitlines()
    expected_dirty=['docs/v25_phase1_certification.md','docs/v25_phase1_formal_certification.md',
        'examples/run_v25_formal.py','src/prefab_v25/data.py','src/prefab_v25/model.py',
        'src/prefab_v25/source.py','tests/test_v25.py']
    assert sorted(tracked)==sorted(expected_dirty)
    # Formula delimiters must pair in every authored Markdown document.
    for p in OUT.glob('[0-9][0-9]_*.md'):
        content=p.read_text(encoding='utf-8')
        assert content.count('$$')%2==0,p
        assert content.replace('$$','').count('$')%2==0,p
    result=dict(delivery='PASS_WITH_EXPLICIT_SCIENTIFIC_CONDITIONS',required_files=24,
        equations_unique_contiguous=39,source_workbook_hash='PASS',protected_files=len(protected),
        protected_integrity='PASS',HEAD=head,tracked_preexisting_dirty_paths=tracked,
        source_BOM_DAG=True,proof_policies_enumerated=static['enumerated_policies'],
        theory_counterexamples='PASS',new_script_AST_solver_gate='PASS',
        markdown_math_delimiters='PASS',literature_rows=14,
        literature_full_formula_closure='NOT_COMPLETE_HONESTLY_RECORDED',
        Gurobi_environment_initializations=0,new_optimize_calls=0,B1_solver_implemented=False,
        ML_fits=0,formal_experiments=0,B0_existing_files_changed=0,
        solver_execution_authorized=False)
    (OUT/'delivery_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    files=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='sha256_manifest.csv')+new_scripts
    write_csv('sha256_manifest.csv',[dict(path=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size) for p in files])
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    assert not (OUT/'18_B1_architecture_decision.json').exists(),'Never overwrite an audit decision'
    finalize()
