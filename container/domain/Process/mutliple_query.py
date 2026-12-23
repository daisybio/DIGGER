from domain.Process.load_data import DomainG_all, PPI_all, g2d_all
import domain.Process.process_data as pr
import domain.Process.exonstodomain as exd


def create_subgraph(id_names: list, organism: str):
    """
    Create a subgraph containing the protein nodes as well as the domain nodes and each
    edge between them.
    """
    PPI = PPI_all[organism]
    g2d = g2d_all[organism]
    DomainG = DomainG_all[organism]

    g = exd.nx.Graph()
    # list contains protein confirmed by both PPI and DDI (for visualization)
    confirmed_proteins = []
    id_set = set([name[1] for name in id_names])
    missing_domains = set()
    for name in id_set:
        entrez_id = name
        if PPI.has_node(entrez_id):
            # filter PPI edges to only include ones where the destination node is in the list
            filtered_edges = [(source, target, data) for source, target, data in PPI.edges(entrez_id, data=True) if target in id_set]
            g.add_edges_from(filtered_edges)

        # search for the protein domains interactions:
        # before coming here need to check if the protein have known domains
        protein_domains = g2d[entrez_id]

        for domain in protein_domains:
            node = entrez_id + '/' + domain
            g.add_node(node)

            if domain not in [x[2] for x in id_names if x[1] == name][0]:
                missing_domains.add(node)
                continue

            # add domain interactions to the graph:
            if DomainG.has_node(node):
                filtered_edges = [(source, target, data) for source, target, data in DomainG.edges(node, data=True) if
                                  target.split("/")[0] in id_set]
                g.add_edges_from(filtered_edges)

        edges = []

        # link domains with their proteins
        for node in g.nodes():
            # a node is domain node:
            if len(node.split('/')) == 2:
                edges.append((node.split('/')[0], node))
                confirmed_proteins.append((node.split('/')[0]))

        g.add_edges_from(edges)
        confirmed_proteins = list(set(confirmed_proteins))
    return g, confirmed_proteins, missing_domains


def vis_nodes_many(graph, id_names, confirmed_proteins, missing_domains):
    nodes = []
    edges = []
    transcript_names = [id_name[0] for id_name in id_names]
    entrez_ids = [id_name[1] for id_name in id_names]
    co_partners = [id_name[3] for id_name in id_names]

    for node in graph.nodes:
        if len(node.split('/')) == 2:
            nodes.append(domain_node(node, missing_domains, confirmed_proteins))
        elif node in entrez_ids:
            nodes.append(protein_node(node, entrez_ids, transcript_names))

    for edge in graph.edges(data=True):
        source = edge[0]
        target = edge[1]
        if source.split('/')[0] not in entrez_ids or target.split('/')[0] not in entrez_ids:
            continue
        edges.append({'from': source, 'to': target, 'value': '1', 'dashes': False, 'physics': True,
                      **edge_options(edge, entrez_ids, co_partners),
                      'confidence': edge[2].get('confidence', 'original')})

    return nodes, edges


def protein_node(node, entrez_ids, transcript_names):
    return {'id': node, 'label': transcript_names[entrez_ids.index(node)], 'group': 'protein', 'physics': True,
            'source': 'PPI', 'value': '4', 'confidence': 'original'}


def domain_node(node, missing_domains, confirmed_proteins):
    color = {'color': 'missing'} if node in missing_domains else {}
    return {'id': node, 'label': node.split('/')[1], **color, 'group': 'domain', 'physics': True,
            'source': 'PPI' if node in confirmed_proteins else 'DDI', 'value': '4', 'confidence': 'original'}


def edge_options(edge, entrez_ids, co_partners):
    e1 = edge[0].split('/')
    e2 = edge[1].split('/')
    # protein to protein
    if len(e1) == 1 and len(e2) == 1:
        # get the index of the entrez_id in the list
        partners = co_partners[entrez_ids.index(e1[0])]
        color = {'color': 'residue'} if e1[0] in partners or e2[0] in partners else {}
        return {'length': 'PR_LENGTH', **color, 'width': 4}

    # domain to domain
    if len(e1) == 2 and len(e2) == 2:
        color = 'GREEN' if edge[2].get('confidence', 'original') == 'original' else 'LIGHTGREEN'
        return {'length': 'PR_DM', 'color': color, 'width': 1}

    # domain to protein
    return {'length': 'LENGTH_domain', 'color': 'YELLOW', 'width': 2}
