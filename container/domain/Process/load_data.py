import os
from collections import defaultdict

import pandas as pd
import pickle


def load_obj(name):
    with open('domain/data/' + name + '.pkl', 'rb') as f:
        return pickle.load(f)


def first_values(table, key, value):
    """Map each key to the value in the first row that has it."""
    first = table.drop_duplicates(key)
    return dict(zip(first[key], first[value]))


def pfams_by_transcript(table):
    pfams = defaultdict(list)
    pairs = table[['Transcript stable ID', 'Pfam ID']].dropna().drop_duplicates()
    for transcript, pfam in zip(pairs['Transcript stable ID'], pairs['Pfam ID']):
        pfams[transcript].append(pfam)
    return dict(pfams)


PPI_all = {}
g2d_all = {}
protein_to_transcript_all = {}
transcript_to_gene_all = {}
transcript_to_entrez_all = {}
transcript_to_pfams_all = {}
gene_to_entrez_all = {}
entrez_to_gene_all = {}
DDI_all = {}
DomainG_all = {}
gid2name_all = {}
# Trivial name to the name of the data folder, e.g. 'human' to 'Homo sapiens[human]'
organism_folders = {}


for organism in os.listdir('domain/data'):
    if not os.path.isdir('domain/data/' + organism):
        continue
    trivial_name = organism.split("[")[1][:-1]
    organism_folders[trivial_name] = organism
    DomainG_all[trivial_name] = load_obj(organism + '/DomainG')
    gid2name_all[trivial_name] = load_obj(organism + '/gid2name')
    PPI_all[trivial_name] = load_obj(organism + '/PPI')
    g2d_all[trivial_name] = load_obj(organism + '/g2d')
    proteins = pd.read_csv('domain/data/' + organism + '/all_Proteins.csv')
    protein_to_transcript_all[trivial_name] = first_values(proteins, 'Protein stable ID', 'Transcript stable ID')
    transcript_to_gene_all[trivial_name] = first_values(proteins, 'Transcript stable ID', 'Gene stable ID')
    transcript_to_entrez_all[trivial_name] = first_values(proteins, 'Transcript stable ID', 'NCBI gene ID')
    transcript_to_pfams_all[trivial_name] = pfams_by_transcript(proteins)
    gene_to_entrez_all[trivial_name] = first_values(proteins, 'Gene stable ID', 'NCBI gene ID')
    entrez_to_gene_all[trivial_name] = first_values(proteins, 'NCBI gene ID', 'Gene stable ID')
    if os.path.isfile('domain/data/' + organism + '/DDI.pkl'):
        DDI_all[trivial_name] = load_obj(organism + '/DDI')

# Only the human folder has the Pfam table; it is used for every organism.
_pfam = pd.read_csv('domain/data/Homo sapiens[human]/Pfam-A.clans.tsv', sep='\t')
pfam_names = dict(zip(_pfam['PfamId'], zip(_pfam['Symbol3'], _pfam['Description'])))


# Canonical set of valid organism trivial names. Used to reject unknown or injected
# `organism` values before they are concatenated into raw SQL table names. Derived
# from the same startup folder scan that builds the graphs above (gid2name is loaded
# for every organism folder), so it stays in sync automatically.
VALID_ORGANISMS = set(gid2name_all)
