"""Read-only original XLSB structural compilation, distinct from a solvable Instance."""
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
from prefab_v25.source import load_tables, compile_network, SOURCE_SHA256


def compile_original(path):
    tables = load_tables(path)
    network, _ = compile_network(tables)  # Raw compiler, NOT RSP-C load_phase22.
    kinds = {p: g for p, g, size in tables['products']}
    bom = defaultdict(list); identities = []
    for parent, child, quantity in tables['BOM']:
        if parent == child:
            identities.append(dict(parent=parent, child=child, quantity=int(quantity), treatment='SOURCE_CONVENTION_EXCLUDED_FROM_DAG'))
        else:
            bom[parent].append((child, int(quantity)))
    nodes = [row[0] for row in tables['nodes']]
    # Verify source DAG independently, without the source adapter's convenience API.
    visiting = set(); depth = {}
    def visit(p):
        if p in visiting:
            raise ValueError('raw BOM cycle')
        if p not in depth:
            visiting.add(p); depth[p] = max([0, *(1 + visit(c) for c, q in bom[p])]); visiting.remove(p)
        return depth[p]
    for p in kinds:
        visit(p)
    groups = []
    for g in network.groups:
        # Source release absent: keep NULL; do not claim a complete BTO signature.
        o = g.representative
        groups.append(dict(id=g.id, node=o.node, due=o.due, release=None, weight=o.weight,
                           bom=dict(o.bom), demand=len(g.orders), order_ids=[r.vin for r in g.orders],
                           aggregation='CONDITIONAL_ON_COMMON_RELEASE_AND_NO_NEW_VIN_SPECIFIC_TERMS'))
    activities = []; qualifications = set()
    for arc in network.arcs:
        for output, inputs in arc.recipes.items():
            aid = f'{arc.origin}::{arc.destination}::{output}'
            activities.append(dict(id=aid, origin=arc.origin, destination=arc.destination, lead_days=arc.lead,
                                   inputs=[dict(node=arc.origin, material=p, quantity=q) for p, q in inputs],
                                   outputs=[dict(node=arc.destination, material=output, quantity=1)],
                                   resource=arc.key, source='arcs+operations+BOM'))
            qualifications.add((arc.destination, output))
            qualifications.update((arc.origin, p) for p, q in inputs)
    qualifications.update((n, p) for n, p, *_ in tables['initial_inventories'])
    qualifications.update((n, p) for n, p in tables['nodes_inflow'])
    qualifications.update((j, p) for i, j, p, t, q in tables['initial_flows'])
    lead = {a.key: a.lead for a in network.arcs}; history = []
    for row_index, (i, j, p, dispatch, qty) in enumerate(tables['initial_flows'], 2):
        arrival = int(dispatch) + lead[i, j]
        history.append(dict(id=f'initial_flows!{row_index}', origin=i, destination=j, material=p,
                            dispatch=int(dispatch), quantity=int(qty), arrival=arrival, arrival_relative=arrival-60,
                            disposition='ALREADY_MATURED_USE_BOUNDARY_STOCK_ONLY' if arrival <= 60 else
                            'POST_HORIZON_PIPELINE' if arrival > 74 else 'ONE_POST_REVEAL_ARRIVAL'))
    lower_parents = defaultdict(set)
    for parent, children in bom.items():
        if kinds[parent] != 'car':
            for child, q in children:
                lower_parents[child].add(parent)
    result = dict(compilation_type='SOURCE_STRUCTURE_ONLY_NOT_SOLVABLE_INSTANCE', source_sha256=SOURCE_SHA256,
        adapter_sha256=hashlib.sha256(Path(__import__('prefab_v25.source', fromlist=['__file__']).__file__).read_bytes()).hexdigest(),
        sheet_rows={k:len(v) for k,v in tables.items()}, nodes=nodes, arcs=[dict(origin=a.origin,destination=a.destination,
        lead_days=a.lead,capacity={str(t):v for t,v in a.capacity.items()}) for a in network.arcs],
        materials=[dict(id=p,group=g,transportation_size_raw=size) for p,g,size in tables['products'] if g!='car'],
        source_bom=[dict(parent=p,child=c,quantity=q) for p, rows in bom.items() for c,q in rows],
        identity_conventions=identities, physical_states=[dict(node=n,material=p) for n,p in sorted(qualifications)],
        activities=activities, conditional_order_groups=groups,
        normal_inventory=[dict(node=n,material=p,quantity=int(q),minimum=int(lo),maximum=int(hi),period=int(t))
                          for n,p,q,lo,hi,t in tables['initial_inventories']], history=history,
        external_qualification=[dict(node=n,material=p,quantity_limit=None) for n,p in tables['nodes_inflow']],
        product_plan_rows=[list(row) for row in tables['max_flow_product_per_arc']],
        group_plan_rows=[list(row) for row in tables['max_flow_group_per_arc']],
        compilation_gaps=['BTO_RELEASE','FIXED_OR_UPPER_SOURCE_INTERPRETATION','PREPARATION_RESOURCES',
                          'PREPARATION_BUDGET_AND_COSTS','STORAGE_VOLUME_UNITS','B1_RISK_CATALOG_AND_INCIDENCE',
                          'FINITE_FUTURE_SOURCE_QUANTITIES','INTRADAY_EVENT_CONVENTION'],
        statistics=dict(nodes=len(nodes), arcs=len(network.arcs), materials_nonVIN=sum(g!='car' for g in kinds.values()),
                        vehicles=sum(g['demand'] for g in groups), order_groups_conditional=len(groups),
                        raw_BOM_rows=len(tables['BOM']), identity_conventions=len(identities),
                        structural_BOM_edges=sum(len(rows) for rows in bom.values()), max_BOM_depth=max(depth.values()),
                        compiled_recipes=len(activities), recipe_input_terms=sum(len(a['inputs']) for a in activities),
                        qualified_states=len(qualifications),
                        shared_bottom_components_across_distinct_nonVIN_assemblies=sum(len(ps)>1 for ps in lower_parents.values()),
                        history_disposition=dict(Counter(l['disposition'] for l in history)),
                        all_raw_transportation_size_zero=all(size==0 for p,g,size in tables['products'])) )
    if (result['statistics']['nodes'],result['statistics']['arcs'],result['statistics']['materials_nonVIN'],result['statistics']['vehicles']) != (12,11,49,28000):
        raise ValueError('original identity/count mismatch')
    return result
