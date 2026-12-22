import os
import re

from django.conf import settings

from domain.Process import process_data as pr
from domain.Process.load_data import (PPI_all, g2d_all, DDI_all, protein_to_transcript_all, transcript_to_gene_all,
                                      transcript_to_entrez_all, transcript_to_pfams_all, gene_to_entrez_all,
                                      entrez_to_gene_all)
import pandas as pd
import numpy as np
import networkx as nx
from django.urls import reverse


# --- Create folder
# Global jobs table path
jobs_table_path = os.path.join(settings.MEDIA_ROOT, 'jobs', 'tables')
if not os.path.exists(jobs_table_path):
    os.makedirs(jobs_table_path)

# Global jobs networks path
jobs_networks_path = os.path.join(settings.MEDIA_ROOT, 'jobs', 'networks')
if not os.path.exists(jobs_networks_path):
    os.makedirs(jobs_networks_path)

JOB_FOLDERS = {'csv': jobs_table_path, 'sif': jobs_networks_path, 'graphml': jobs_networks_path}


def Construct_network(proteins_id, missing, job_ID, organism):
    PPI = PPI_all[organism]
    g2d = g2d_all[organism]
    DDI = DDI_all[organism]

    E = []
    N = []
    affected_nodes = []
    DDI_nodes = []
    p1 = []
    p2 = []
    p1_name = []
    p2_name = []
    DDIs = []
    missing_DDIs = []

    # DDIS with links for web display only:
    DDIs2 = []
    missing_DDIs2 = []

    # Score = (retained DDI/All interactions)
    score = []
    source = []
    home = reverse('home')
    # Get the subgraph:
    H = PPI.subgraph(proteins_id)
    # print('interactions:',H)
    if len(H.edges()) == 0: return 0
    for e in H.edges():
        if e[0] not in N: N.append(e[0])
        if e[1] not in N: N.append(e[1])

        gene1 = entrez_to_ensembl(e[0], organism)
        gene2 = entrez_to_ensembl(e[1], organism)

        # check if gene is in missing dictionary
        # missing{} have all proteins with domain

        # Draw The PPI edge for every case

        # one of the gene have a domain
        if (gene1 in missing) and (gene2 in missing):
            inter = False
            pred = True

            if e[0] in g2d:
                domains1 = g2d[e[0]]
            else:
                domains1 = []
            if e[1] in g2d:
                domains2 = g2d[e[1]]
            else:
                domains2 = []

            DDIs_tmp = []
            missing_DDIs_tmp = []

            # DDIS with links for web display only:

            DDIs_tmp2 = []
            missing_DDIs_tmp2 = []

            for d1 in domains1:
                for d2 in domains2:
                    if DDI.has_edge(d1, d2):
                        inter = True
                        color = 'green'
                        confidence = f"({DDI[d1][d2]['confidence']} confidence)"
                        if DDI[d1][d2]['confidence'] == 'original':
                            pred = False
                            color = 'red'
                            confidence = ''


                        # Interacted domain is missing
                        if (d1 in missing[gene1]) or (d2 in missing[gene2]):
                            E.append(f'{{from: "{e[0]}", to: "{e[1]}", dashes: true, title:"Lost {d1} - {d2} {confidence}", color: "{color}"}},')
                            affected_nodes.append(e[0])
                            affected_nodes.append(e[1])

                            missing_DDIs_tmp.append(d1 + '-' + d2)
                            missing_DDIs_tmp2.append(link(d1) + '-' + link(d2))


                        else:
                            # Interaction retained
                            E.append(f'{{from: "{e[0]}", to: "{e[1]}", title:"{d1} - {d2} {confidence}", color: "{color}"}},')
                            DDI_nodes.append(e[0])
                            DDI_nodes.append(e[1])

                            DDIs_tmp.append(d1 + '-' + d2)
                            DDIs_tmp2.append(link(d1) + '-' + link(d2))

            # inter=True: a Domain-Domain Interaction was found:
            if inter:
                # inter=True: a Domain-Domain Interaction was found:
                # for the table
                p1.append(e[0])
                p1_name.append(pr.entrez_to_name(e[0], organism))
                p2.append(e[1])
                p2_name.append(pr.entrez_to_name(e[1], organism))

                if DDIs_tmp != []:
                    DDIs.append(', '.join(DDIs_tmp))
                    DDIs2.append(', '.join(DDIs_tmp2))


                else:
                    DDIs.append('-')
                    DDIs2.append('-')

                if missing_DDIs_tmp != []:
                    missing_DDIs.append(', '.join(missing_DDIs_tmp))
                    missing_DDIs2.append(', '.join(missing_DDIs_tmp2))

                else:
                    missing_DDIs.append('-')
                    missing_DDIs2.append('-')

                score.append(str(float("{0:.2f}".format(len(DDIs_tmp) / (len(DDIs_tmp) + len(missing_DDIs_tmp))))))
                source.append('PPI-DDI (Predicted)' if pred else 'PPI-DDI')

            if not inter:
                E.append("{from: '" + e[0] + "', to: '" + e[
                    1] + "', title:'PPI',  color: CHOOSEN, smooth: {type: 'continuous'}},")
                p1.append(e[0])
                p1_name.append(pr.entrez_to_name(e[0], organism))
                p2.append(e[1])
                p2_name.append(pr.entrez_to_name(e[1], organism))

                DDIs.append('-')
                DDIs2.append('-')

                missing_DDIs.append('-')
                missing_DDIs2.append('-')

                score.append('1.0')
                source.append('PPI')
        else:  # Both genes have no domains
            E.append("{from: '" + e[0] + "', to: '" + e[1] + "', title:'PPI evidence',  color: CHOOSEN, smooth: {type: 'continuous'}},")
            E.append("{from: '" + e[0] + "', to: '" + e[1] + "', title:'PPI',  color: CHOOSEN, smooth: {type: 'continuous'}},")
            p1.append(e[0])
            p1_name.append(pr.entrez_to_name(e[0], organism))
            p2.append(e[1])
            p2_name.append(pr.entrez_to_name(e[1], organism))

            DDIs.append('-')
            DDIs2.append('-')
            missing_DDIs.append('-')
            missing_DDIs2.append('-')

            score.append('1.0')
            source.append('PPI')

    nodes = []
    for n in N:
        ensembl = entrez_to_ensembl(n, organism)
        if (n in affected_nodes) and (missing[ensembl] != []):
            nodes.append(
                "{id: \"" + n + "\",url:  '" + home + "ID/gene/" + organism + "/" + ensembl + "' , color: CHOOSEN2, label:  '" + pr.entrez_to_name(
                    n, organism) + "'}, ")

        elif n in DDI_nodes:
            nodes.append(
                "{id: \"" + n + "\", url:  '" + home + "ID/gene/" + organism + "/" + ensembl + "' , color: CHOOSEN3, label:  '" + pr.entrez_to_name(
                    n, organism) + "'},")

        else:
            nodes.append(
                "{id: \"" + n + "\", url:  '" + home + "ID/gene/" + organism + "/" + ensembl + "' , label:  '" + pr.entrez_to_name(
                    n, organism) + "'},")

    # Table of interactions
    pd_interaction = pd.DataFrame(
        data=[p1, p1_name, p2, p2_name, DDIs2, missing_DDIs2, DDIs, missing_DDIs, score, source],
        index=['Protein 1', 'Protein 1 name', 'Protein 2', 'Protein 2 name', "Retained domain-domain interactions",
               "Missing domain-domain interactions", 'Retained DDIs', 'Lost DDIs', 'Score',
               'Source of the interaction'])
    pd_interaction = pd_interaction.transpose()
    pd.set_option('display.max_colwidth', 1000)

    pd_interaction.drop(columns=["Retained domain-domain interactions", "Missing domain-domain interactions"]).to_csv(
        f'{jobs_table_path}/{job_ID}.csv', index=False)

    pd_html = pd_interaction.drop(columns=['Protein 1', 'Protein 2', 'Retained DDIs', 'Lost DDIs'])

    pd_html.sort_values(by=['Source of the interaction'], ascending=[True])

    pd_html['Score'] = pd_html['Score'].astype(float) * 100
    pd_html['Score'] = pd_html['Score'].astype(int).astype(str)
    pd_html = pd_html.rename(columns={"Score": "% retained DDIs", })

    # Convert Table to HTML
    pd_html = pd_html.to_html(table_id='results', **settings.TO_HTML_RESPONSIVE_PARAMETERS)

    # Generate the network file (only edges and scores)
    pd_interaction = pd_interaction.rename(columns={
        "Score": "weight",
    })

    pd_interaction['weight'] = pd_interaction['weight'].astype(float)
    edges = pd_interaction.drop(
        columns=['Protein 1 name', 'Protein 2 name', 'Retained DDIs', 'Lost DDIs', 'Source of the interaction',
                 "Retained domain-domain interactions", "Missing domain-domain interactions"])
    edges.to_csv(f'{jobs_networks_path}/{job_ID}.sif', index=False, sep='\t')

    edges = edges.rename(columns={"Protein 1": "source",
                                  "Protein 2": "target",

                                  })

    weighted_G = nx.from_pandas_edgelist(edges, edge_attr=True)

    # print(weighted_G.edges())
    nx.write_graphml(weighted_G, f'{jobs_networks_path}/{job_ID}.graphml')

    return nodes, E, pd_interaction, pd_html


def analysis_input_isoforms(Inputs, organism):
    g2d = g2d_all[organism]

    filtered = filter_proteins_list(Inputs, organism)
    print('filtered inputs')

    n = len(filtered)
    # Inputs are so many
    if n > 2000:
        return False

    else:
        print('inputs are less than 2000')
        gene_domains = {}
        # all genes and missing domains
        missing = {}
        # all entrex ID of the genes
        proteins_id = []

        for tr in filtered:
            # print(tr)
            gene = tr_to_gene(tr, organism)
            domains = tr_to_domain(tr, organism)
            if len(domains) == 0:
                # print(tr,domains)
                gene_domains[gene] = []

            if len(domains) > 0:
                # Check for every domain
                for domain in domains:

                    if gene not in gene_domains:

                        gene_domains[gene] = [domain]

                    else:
                        gene_domains[gene].append(domain)
                        gene_domains[gene] = Remove(gene_domains[gene])

        for tr in filtered:
            ensembl = tr_to_gene(tr, organism)
            entrez = str(int(ensembl_to_entrez(ensembl, organism)))
            proteins_id.append(entrez)
            if entrez in g2d:
                domains = g2d[entrez]

                # all domains are lost for this gene
                if ensembl not in gene_domains:
                    missing[ensembl] = domains

                # check if all domains are there
                else:
                    missing[ensembl] = []
                    for d in domains:
                        if d not in gene_domains[ensembl]:
                            missing[ensembl].append(d)

        proteins_id = Remove(proteins_id)
        return proteins_id, missing, n


def analysis_input_genes(Inputs, organism):
    PPI = PPI_all[organism]

    protein_id = []
    missing = {}
    for i in Inputs:
        f = i.replace(" ", "")
        f = f.split(".")[0]

        # starts with ENS, matches any other word characters (from different organisms), specifies G for gene
        # and finally the ID ends with a string of numbers
        if re.match(r"^ENS\w*G\d+$", f):

            # check if gene is coding:
            if f in gene_to_entrez_all[organism]:

                # print(f)
                # check PPI status:

                entrez_id = str(int(ensembl_to_entrez(f, organism)))
                # print(entrez_id)
                if PPI.has_node(entrez_id):
                    protein_id.append(entrez_id)
                    missing[f] = []
    print(len(protein_id))
    if len(protein_id) > 2000 or len(protein_id) < 1:
        return False
    else:
        return protein_id, missing, 0


def pr_to_tr(pr, organism):
    return protein_to_transcript_all[organism].get(pr, False)


def tr_to_gene(tr, organism):
    return transcript_to_gene_all[organism].get(tr, False)


def ensembl_to_entrez(gene, organism):
    return gene_to_entrez_all[organism].get(gene, False)


def entrez_to_ensembl(gene, organism):
    return entrez_to_gene_all[organism].get(int(gene), False)


def tr_to_domain(tr, organism):
    return transcript_to_pfams_all[organism].get(tr, [])


# add to view
def check_PPI_status(tr, organism):
    return PPI_all[organism].has_node(str(int(transcript_to_entrez_all[organism][tr])))


def tr_is_coding(tr, organism):
    return tr in transcript_to_gene_all[organism]


def filter_proteins_list(List, organism):
    filtred_list = []
    for tr in List:
        # Correct spaces, dotsof version....
        ftr = tr = tr.replace(" ", "")
        ftr = ftr.split(".")[0]
        ftr = ftr.split("'\'")[0]
        ftr = ftr.split("+")[0]
        # print(ftr)
        # make sure Correct ID
        # ftr=ftr[0:18]
        if ftr[0:3] == 'ENS':

            # Check if protein coding

            # input is a protein and coverted successfully
            if re.match(r"^ENS\w*P\d+$", ftr):

                tmp = pr_to_tr(ftr, organism)

                # The protein is converted to a transcript
                if tmp != False:
                    # Check PPI status
                    if check_PPI_status(tmp, organism):
                        filtred_list.append(tmp)

            # check if transcript is a coding protein
            elif re.match(r"^ENS\w*T\d+$", ftr) and tr_is_coding(ftr, organism) and check_PPI_status(ftr, organism):
                filtred_list.append(ftr)

    return filtred_list


def Remove(duplicate):
    final_list = []
    for num in duplicate:
        if num not in final_list:
            final_list.append(num)
    return final_list


def link(id):
    return '<a href="https://www.ebi.ac.uk/interpro/entry/pfam/' + id + '" target="_blank">' + id + '</a>'
