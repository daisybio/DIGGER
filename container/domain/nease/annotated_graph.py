# This file is responsible for filtering the PPI graph based on DDI, ELM and PDB
import logging
import pickle
import timeit

import networkx as nx
import pandas as pd

logger = logging.getLogger(__name__)
# load files


def load_file(file):
    with open(file, 'rb') as f:
        return pickle.load(f)


# files I need: graph, ELM_interactions, pdb, Human
def load_needed_files(organism):
    # domaing = load_file(f'../../../container/domain/data/{organism}/DomainG.pkl')
    domaing = load_file(f'data/{organism}/graph.pkl')
    ppi_graph = load_file(f'../../../container/domain/data/{organism}/PPI.pkl')
    ELM_interactions = load_file(f'data/{organism}/ELM_interactions')
    pdb = load_file(f'../../../container/domain/data/{organism}/pdb')
    trivial_name = organism.split('[')[1][:-1].capitalize()
    Organism = load_file(f'../../../container/domain/data/{organism}/{trivial_name}')
    return domaing, ppi_graph, ELM_interactions, pdb, Organism


def ppi_interactions(ppi_graph):
    interactions = set()
    for edge in ppi_graph.edges:
        sorted_edge = tuple(sorted(edge))
        interactions.add(sorted_edge)
    return interactions


def filter_by_ddi(ddi_graph, ppis):
    ddi_supported_ppis = set()
    for edge in ddi_graph.edges:
        entrez_only = [edge[0].split("/")[0], edge[1].split("/")[0]]
        entrez_only_ordered = tuple(sorted(entrez_only))
        ddi_supported_ppis.add(entrez_only_ordered)
    return ppis & ddi_supported_ppis


def filter_by_elm(elm, ppis):
    # get sorted tuples
    elm_sorted = [tuple(sorted([str(row[0]), str(row[1])]))
                  for row in zip(elm['Interator gene 1'], elm['Interator gene 2'])]
    elm = set(elm_sorted)
    return elm & ppis


def filter_by_pdb(pdb, organism, ppis):
    # convert organism['gene name'] and organims['entrez'] to dictionary
    gene_to_entrez = dict(zip(organism['Gene name'], organism['NCBI gene ID'].astype(str)))
    # gene_to_entrez = pdb.set_index('symbol')['entrezgene'].to_dict()

    # convert pdb['symbol'] to entrez and put it in an ordered tuple with pdb['entrezgene']
    pdb_entrez = [tuple(sorted([str(gene_to_entrez.get(symbol, None)), str(entrez)]))
                  for symbol, entrez in zip(pdb['symbol'], pdb['entrezgene'])]
    # pdb_entrez = [tuple(sorted([str(gene_to_entrez.get(row['Gene name'], None)), str(row['NCBI gene ID'])]))
    #               for index, row in organism.iterrows()]

    return ppis & set(pdb_entrez)


def filter_ppi_graph(ppis, ddi_graph, elm, pdb, Organism):
    # filter ppi_graph
    logger.debug("Filtering PPI graph, current number of edges: %s", len(ppis))
    ddi_filtered = filter_by_ddi(ddi_graph, ppis)
    # print("Filtered by ddi: ", len(ddi_filtered))
    # filter ELM_interactions
    elm_filtered = filter_by_elm(elm, ppis)
    # print("Filtered by elm: ", len(elm_filtered))
    # filter pdb
    pdb_filtered = filter_by_pdb(pdb, Organism, ppis)
    # print("Filtered by pdb: ", len(pdb_filtered))
    ppis = ddi_filtered | elm_filtered | pdb_filtered
    logger.debug("Number of edges after filtering: %s, (ddi: %s, elm: %s, pdb: %s)",
                 len(ppis), len(ddi_filtered), len(elm_filtered), len(pdb_filtered))
    return ppis


def pathway_node_degree(degrees, pathway_entrez):
    return sum(degrees.get(gene, 0) for gene in pathway_entrez)


if __name__ == '__main__':
    organism = "Mus musculus[mouse]"
    organism = "Homo sapiens[human]"
    domaing, ppi_graph, ELM_interactions, pdb, Organism = load_needed_files(organism)
    ppis = ppi_interactions(ppi_graph)
    # filter domaing
    domaing.remove_edges_from([x for x in domaing.edges(data=True)
                                         if x[2]['confidence'] not in ['original', 'high', 'mid', 'low']])

    ppis = filter_ppi_graph(ppis, domaing, ELM_interactions, pdb, Organism)

    logger.debug("Number of edges after filtering: %s", len(ppis))
