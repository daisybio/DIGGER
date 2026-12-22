#!/usr/bin/env python
# coding: utf-8

import pickle
import pandas as pd
import numpy as np
import os

from sqlalchemy import bindparam, text

from django.conf import settings

from domain.Process.load_data import gid2name_all, pfam_names

cwd = os.getcwd()

# --- Get database connection aka 'SQLAlchemie engine'
engine = settings.DATABASE_ENGINE


# invert gid2name_all for every organism
gid2name_all_inverted = {k: {v: k for k, v in v.items()} for k, v in gid2name_all.items()}


def entrez_to_name(entrezID, organism):
    return gid2name_all[organism][entrezID]


def name_to_entrez(name, organism):
    return gid2name_all_inverted[organism][name]


def transcript(transcript_ID, organism):
    # The input transcript ID
    # Outputs
    # Exons: all exons in the transcript
    # D: mapping coding exons to their respective protein domains
    # uniaue domains in the protein

    query = """
            SELECT * 
            FROM exons_to_domains_data_""" + organism + """
            WHERE "Transcript stable ID"=:transcript_id 
            ORDER BY "Exon rank in transcript"
            """

    tdata = pd.read_sql_query(sql=text(query), con=engine, params={'transcript_id': transcript_ID})

    exons = tdata.drop(columns=["Pfam ID", "Pfam start", "Pfam end"]).drop_duplicates()
    D = tdata[tdata["Pfam ID"].notna()].drop_duplicates()
    p = D["Pfam ID"].unique()
    return exons, D, p


def gene_to_all_transcripts(gene_ID, organism):
    query = """
            SELECT DISTINCT "Transcript stable ID" 
            FROM gene_info_""" + organism + """
            WHERE "Gene stable ID"=:Gene
            """
    tdata = pd.read_sql_query(sql=text(query), con=engine, params={'Gene': gene_ID})["Transcript stable ID"]

    tdata = tdata.unique()

    return tdata


def Domain_name(Pfam_id):
    return pfam_names.get(Pfam_id, ('-', '-'))


def _rows_of_transcripts(columns, table, transcript_ids, organism):
    query = text(f"""
            SELECT {columns}
            FROM {table}_{organism}
            WHERE "Transcript stable ID" IN :transcript_ids
            """).bindparams(bindparam('transcript_ids', expanding=True))
    return pd.read_sql_query(sql=query, con=engine, params={'transcript_ids': list(transcript_ids)})


def tranIDs_convert(transcript_ids, organism):
    """Gene information of every known transcript, read with one query."""
    tdata = _rows_of_transcripts('*', 'gene_info', transcript_ids, organism)
    return {transcript: _gene_info(rows) for transcript, rows in tdata.groupby('Transcript stable ID', sort=False)}


def tranID_convert(Ensemble_transID, organism):
    return tranIDs_convert([Ensemble_transID], organism).get(Ensemble_transID, 0)


def transcript_pfams(transcript_ids, organism):
    """Sorted Pfam IDs of every transcript that has exons, read with one query."""
    tdata = _rows_of_transcripts('DISTINCT "Transcript stable ID", "Pfam ID"', 'exons_to_domains_data',
                                 transcript_ids, organism)
    return {transcript: sorted(pfams.dropna())
            for transcript, pfams in tdata.groupby('Transcript stable ID')['Pfam ID']}


def _gene_info(tdata):
    try:
        Ensemble_geneID = tdata["Gene stable ID"].unique()[0]

    except TypeError:
        Ensemble_geneID = False
    try:
        tran_name = tdata["Transcript name"].unique()[0]
        gene_name = tran_name.split('-')[0]
    except TypeError:
        tran_name = False
        gene_name = False

    try:
        entrezID = tdata["NCBI gene ID"].unique()[0]
        entrezID = str(int(tdata["NCBI gene ID"].unique()[0]))

    # A gene without an NCBI ID is NaN here, which int() rejects with a ValueError.
    except (TypeError, ValueError):
        entrezID = False

    try:
        gene_description = tdata["Gene description"].unique()[0]


    except TypeError:
        gene_description = False

    return tran_name, gene_name, Ensemble_geneID, entrezID, gene_description


def coordinate_to_exonID(gene_id, s1, e1, organism):
    exon_id = []

    query = """
                        SELECT * 
                        FROM exons_to_domains_data_""" + organism + """ 
                        WHERE "Transcript stable ID" IN
                            (SELECT DISTINCT "Transcript stable ID" 
                            FROM gene_info_""" + organism + """ 
                            WHERE "Gene stable ID"=:gene_id )
                        """
    df = pd.read_sql_query(sql=text(query), con=engine, params={'gene_id': gene_id})

    for index, row in df.iterrows():
        s2, e2 = row["Genomic coding start"], row["Genomic coding end"]
        if pd.notna(s2) and pd.notna(e2) and is_overlapping(s1, e1, s2, e2):
            exon_id = row["Exon stable ID"]
            return exon_id

    return exon_id


def is_overlapping(x1, x2, y1, y2):
    return max(x1, y1) <= min(x2, y2)


def interactive_select(pd_interaction):
    Interactiveview_select = {'Original': [], 'High confidence': [], 'Mid confidence': [], 'Low confidence': []}
    pd_interaction['Confidence'] = pd_interaction['Confidence'].str.capitalize()
    # go through pd_interaction and create a dictionary with the select box options
    for index, row in pd_interaction.iterrows():
        if row['Confidence'] == 'Original':
            Interactiveview_select[row['Confidence']].append([row['_'], row['NCBI gene ID'], row['Percentage of lost domain-domain interactions']])
        else:
            Interactiveview_select[row['Confidence'] + " confidence"].append(
                [row['_'], row['NCBI gene ID'], row['Percentage of lost domain-domain interactions']])

    order = {'Original': 3, 'High confidence': 2, 'Mid confidence': 1, 'Low confidence': 0}
    return dict(sorted(Interactiveview_select.items(), key=lambda x: order.get(x[0], 0), reverse=True))