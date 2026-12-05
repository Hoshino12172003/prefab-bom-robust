"""Read the original workbook and compute B1 architecture statistics; no solver."""
import csv,json,sys,hashlib
from collections import Counter,defaultdict
from itertools import combinations
from pathlib import Path
import networkx as nx
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from prefab_v25.source import load_tables,compile_network,SOURCE_SHA256
OUT=ROOT/'docs/b1_automotive_network_architecture'


def table(name,rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));writer.writeheader();writer.writerows(rows)


def main():
    assert not (OUT/'data_audit.json').exists(),'Do not overwrite an existing B1 audit'
    workbook=ROOT.parent/'2020_dataset_OfAutomotiveProductionNetwork.xlsb';tables=load_tables(workbook);network,audit=compile_network(tables)
    types={p:g for p,g,_ in tables['products']};vins={p for p,g in types.items() if g=='car'};nonvin=set(types)-vins
    graph=nx.DiGraph();graph.add_nodes_from(types);identity=[];relations={}
    for idx,(p,c,q) in enumerate(tables['BOM'],2):
        if p==c:identity.append(dict(source_row=idx,mother=p,child=c,quantity=q,treatment='PRESERVE_ORIGIN;EXCLUDE_STRUCTURAL_DAG_SELF_REFERENCE'))
        else:
            assert (p,c) not in relations,'Duplicate BOM relationship'
            relations[p,c]=int(q);graph.add_edge(p,c,quantity=int(q))
    assert nx.is_directed_acyclic_graph(graph)
    depth={};leaves={};expanded={}
    for p in reversed(list(nx.topological_sort(graph))):
        children=list(graph.successors(p))
        depth[p]=0 if not children else 1+max(depth[c] for c in children)
        counter=Counter()
        if not children:counter[p]=1
        for c in children:
            for leaf,q in expanded[c].items():counter[leaf]+=relations[p,c]*q
        expanded[p]=dict(counter);leaves[p]=set(counter)
    direct_orders=defaultdict(set);transitive_orders=defaultdict(set)
    for vin in vins:
        for child in graph.successors(vin):direct_orders[child].add(vin)
        for material in nx.descendants(graph,vin):transitive_orders[material].add(vin)
    nonvin_parents={p:{a for a in graph.predecessors(p) if a in nonvin} for p in nonvin}
    bom_signatures={};orders_by_bom=Counter()
    for vin in sorted(vins):
        signature=tuple(sorted((child,relations[vin,child]) for child in graph.successors(vin)))
        bom_signatures[vin]=signature;orders_by_bom[signature]+=1
    stats=[];shared=[]
    for p in sorted(types):
        parents=list(graph.predecessors(p));children=list(graph.successors(p));np=nonvin_parents.get(p,set());desc={d for d in nx.descendants(graph,p) if d in nonvin} if p in nonvin else set()
        row=dict(material_id=p,item_group=types[p],is_VIN=p in vins,BOM_depth_edges=depth[p],BOM_levels=depth[p]+1,in_degree_parent_to_child=len(parents),out_degree_parent_to_child=len(children),direct_parent_VINs=sum(a in vins for a in parents),direct_parent_nonVINs=len(np),leaf_material_count=len(leaves[p]),order_coverage=1 if p in vins else len(transitive_orders[p]),expanded_leaf_requirements=json.dumps(expanded[p],sort_keys=True),source='XLSB products/BOM;structural graph excludes identity rows')
        stats.append(row)
        if p in nonvin:
            family={types[a] for a in np}
            shared.append(dict(material_id=p,item_group=types[p],is_leaf=not children,direct_downstream_nonVIN_products=sorted(np),number_downstream_nonVIN_products=len(np),downstream_nonVIN_groups=sorted(family),direct_order_coverage=len(direct_orders[p]),transitive_order_coverage=len(transitive_orders[p]),shared_across_VIN_orders=len(transitive_orders[p])>1,genuine_shared_input_for_multiple_nonVIN_conversions=len(np)>1,commonality_scope='UPSTREAM_MULTIPLE_ASSEMBLIES' if len(np)>1 else 'VEHICLE_ASSEMBLY_ONLY_OR_DEDICATED_CHAIN',dedicated_to_one_nonVIN_conversion=len(np)==1,not_substitutable_by_shared_group=True))
    table('04_bom_network_analysis.csv',stats);table('06_shared_component_analysis.csv',shared);table('bom_identity_conventions.csv',identity)
    physical=[]
    for idx,a in enumerate(network.arcs,2):
        group=next(row[3] for row in tables['arcs'] if (row[0],row[1])==a.key)
        identity_only=all(recipe==((p,1),) for p,recipe in a.recipes.items())
        physical.append(dict(origin=a.origin,destination=a.destination,output_group=group,lead_periods=a.lead,activity_type='IDENTITY_TRANSFER_OR_PROCESSING' if identity_only else 'BOM_CONVERSION',recipes_compiled_legacy=len(a.recipes),recipes_with_VIN_configuration_pooling=len(orders_by_bom) if group=='car' else len(a.recipes),recipe_input_count=sum(len(r) for r in a.recipes.values()),capacity_by_period=json.dumps(a.capacity),total_capacity=sum(a.capacity.values()),capacity_unit='output-flow-unit/period;not tonnes',source_row=idx,source='XLSB arcs+operations+capacity_at_arc+BOM',alternative_physical_route_observed=False))
    table('05_physical_network_analysis.csv',physical)
    overlap=[]
    for a,b in combinations(sorted(nonvin),2):
        common=leaves[a]&leaves[b]
        if common:overlap.append(dict(product_a=a,product_b=b,leaf_intersection=sorted(common),intersection_count=len(common),union_count=len(leaves[a]|leaves[b]),Jaccard=len(common)/len(leaves[a]|leaves[b]),source='expanded raw BOM,not compatible substitution'))
    table('assembly_product_overlap.csv',overlap or [dict(status='NO_SHARED_LEAF_BETWEEN_DISTINCT_NONVIN_PRODUCTS',pairs_tested=len(nonvin)*(len(nonvin)-1)//2)])
    signatures=list(orders_by_bom);hist=Counter()
    for i,a in enumerate(signatures):
        sa={p for p,q in a}
        for b in signatures[i+1:]:hist[len(sa&{p for p,q in b})]+=1
    table('VIN_configuration_overlap_distribution.csv',[dict(common_direct_materials=k,configuration_pair_count=v,source='Unique direct BOM configurations;not independent networks') for k,v in sorted(hist.items())])
    coverage=[]
    for p in sorted(nonvin):
        count=sum(any(child==p for child,q in config) for config in orders_by_bom)
        coverage.append(dict(material_id=p,item_group=types[p],distinct_direct_VIN_configurations=count,configuration_coverage_fraction=count/len(orders_by_bom),shared_across_distinct_vehicle_configurations=count>1,scope='DIRECT_ASSEMBLY_CONFIGURATION;NOT_UPSTREAM_CONVERSION_SHARING'))
    table('configuration_material_coverage.csv',coverage)
    edge_count=sum(len(config) for config in orders_by_bom)
    assembly_materials=sum(row['distinct_direct_VIN_configurations']>0 for row in coverage)
    sharing=dict(configurations=len(orders_by_bom),direct_configuration_BOM_edges=edge_count,pooled_BOM_edges_including_nonVIN=edge_count+sum(p in nonvin and c in nonvin for p,c in relations),direct_assembly_materials=assembly_materials,materials_shared_by_multiple_distinct_configurations=sum(row['shared_across_distinct_vehicle_configurations'] for row in coverage),mean_direct_materials_per_configuration=edge_count/len(orders_by_bom),mean_configurations_per_direct_material=edge_count/assembly_materials)
    (OUT/'configuration_sharing_summary.json').write_text(json.dumps(sharing,ensure_ascii=False,indent=2),encoding='utf-8')
    period_data=[]
    for sheet in ('initial_inventories','initial_flows','max_flow_product_per_arc','max_flow_group_per_arc','nodes_inflow'):
        period_data.append(dict(sheet=sheet,rows=len(tables[sheet]),headers=list(__import__('prefab_v25.source',fromlist=['HEADERS']).HEADERS[sheet].split()),interpretation='OBSERVED_DATA;planned_flow semantic reconciliation with paperEq17 required' if sheet.startswith('max_flow') else 'RAW_RECORDS;eligibility is not an available supply volume'))
    table('source_sheet_semantics.csv',period_data)
    facts=dict(source_workbook=str(workbook),source_sha256=SOURCE_SHA256,sheet_rows=audit['sheet_rows'],nodes=len(tables['nodes']),arcs=len(network.arcs),raw_products=len(types),nonVIN_materials=len(nonvin),item_groups=dict(Counter(types.values())),orders=len(vins),order_groups=len(network.groups),unique_VIN_BOM_configurations=len(orders_by_bom),raw_BOM_rows=len(tables['BOM']),identity_BOM_rows=len(identity),structural_BOM_edges=graph.number_of_edges(),BOM_DAG=True,max_BOM_depth_edges=max(depth.values()),max_BOM_levels=max(depth.values())+1,depth_distribution=dict(Counter(depth.values())),nonVIN_to_nonVIN_edges=sum(p in nonvin and c in nonvin for p,c in relations),shared_leaf_inputs_across_multiple_nonVIN_assemblies=sum(not graph.out_degree(p) and len(nonvin_parents[p])>1 for p in nonvin),shared_inputs_across_multiple_nonVIN_assemblies=sum(len(nonvin_parents[p])>1 for p in nonvin),nonVINs_serving_multiple_orders=sum(len(transitive_orders[p])>1 for p in nonvin),dedicated_inputs_for_one_nonVIN_conversion=sum(len(nonvin_parents[p])==1 for p in nonvin),compiled_recipes_legacy=sum(len(a.recipes) for a in network.arcs),compiled_recipe_inputs_legacy=sum(len(r) for a in network.arcs for r in a.recipes.values()),recipes_with_configuration_pooling=sum(len(orders_by_bom) if a.origin=='zp7' and a.destination=='zp8' else len(a.recipes) for a in network.arcs),state_keys_legacy=len(network.state_keys()),nonVIN_state_keys=sum(item not in {g.id for g in network.groups} for node,item in network.state_keys()),external_eligibility_pairs=len(network.external),history_rows=len(network.historical),initial_rows=len(tables['initial_inventories']),all_transportation_sizes_zero=all(s==0 for p,g,s in tables['products']),zero_lead_arcs=[a.key for a in network.arcs if a.lead==0],nonVIN_BOM_relations=[dict(mother=p,child=c,quantity=q) for (p,c),q in relations.items() if p in nonvin],periods=network.periods,source_release_dates=None,normal_plan_fields_semantics='REQUIRES_PAPER_VS_WORKBOOK_RECONCILIATION',Gurobi_optimize_calls=0)
    (OUT/'data_audit.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in facts.items() if k not in ('sheet_rows','source_workbook','nonVIN_BOM_relations')},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
