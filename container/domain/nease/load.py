import ast
import pandas as pd
import pickle
import os

from domain.Process import load_data
from domain.Process.load_data import DomainG_all

pd.options.mode.chained_assignment = None  # default='warn'


# Helper function

def load_obj(data_folder):
    data_folder = os.path.join(os.path.dirname(__file__), data_folder)
    with open(data_folder + '.pkl', 'rb') as f:
        return pickle.load(f)


# The archived pickles were written with pandas 1.3; read_pickle remaps index classes that pandas 2 removed.
def load_df(path):
    return pd.read_pickle(path)


# Save data as dictionary        
# Databases
database_mapping = {}
Pathways = {}
# Join graph, shared with the web pages: copy it before changing anything
network = DomainG_all
# The PPI
PPI = {}

elm = {}
elm_interactions = {}

pdb = {}

# hierarchy for the pathways (currently only reactome)
pathway_hierarchy = {}

here = os.path.dirname(__file__)

# The order matters: non_coding keeps the list of the last organism, which is mouse.
for name, species in sorted(load_data.organism_folders.items()):
    if not os.path.isdir(os.path.join(here, f"data/{species}")):
        continue
    PPI[name] = load_obj(os.path.join(here, f"data/{species}/PPI"))
    non_coding = load_obj(os.path.join(here, f'data/{species}/non_coding'))
    database_mapping[name] = load_df(os.path.join(here, f"data/{species}/{name.capitalize()}"))
    Pathways[name] = load_df(os.path.join(here, f"data/{species}/pathways"))
    Pathways[name]['entrez_gene_ids'] = Pathways[name]['entrez_gene_ids'].apply(ast.literal_eval)
    elm[name] = load_df(os.path.join(here, f"data/{species}/elm"))
    elm_interactions[name] = load_df(os.path.join(here, f"data/{species}/ELM_interactions"))
    pdb[name] = load_df(os.path.join(here, f"data/{species}/pdb"))
    pathway_hierarchy[name] = {}
    pathway_hierarchy[name]['Reactome'] = load_obj(os.path.join(here, f"data/{species}/pathway_hierarchy_reactome"))
    pathway_hierarchy[name]['KEGG'] = load_obj(os.path.join(here, f"data/{species}/pathway_hierarchy_kegg"))

