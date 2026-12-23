#!/usr/bin/env python
# coding: utf-8

import pickle
import pandas as pd
import numpy as np
import os
from typing import NamedTuple

from domain.Process import queries
from domain.Process.load_data import gid2name_all, pfam_names

cwd = os.getcwd()


# invert gid2name_all for every organism
gid2name_all_inverted = {k: {v: k for k, v in v.items()} for k, v in gid2name_all.items()}


class GeneInfo(NamedTuple):
    tran_name: str
    gene_name: str
    Ensemble_geneID: str
    entrezID: str
    gene_description: str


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

    tdata = queries.exons_of_transcript(transcript_ID, organism)

    exons = tdata.drop(columns=["Pfam ID", "Pfam start", "Pfam end"]).drop_duplicates()
    D = tdata[tdata["Pfam ID"].notna()].drop_duplicates()
    p = D["Pfam ID"].unique()
    return exons, D, p


def gene_to_all_transcripts(gene_ID, organism):
    return queries.transcripts_of_gene(gene_ID, organism)["Transcript stable ID"].unique()


def Domain_name(Pfam_id):
    return pfam_names.get(Pfam_id, ('-', '-'))


def tranIDs_convert(transcript_ids, organism):
    """Gene information of every known transcript, read with one query."""
    tdata = queries.gene_info_of_transcripts(transcript_ids, organism)
    return {transcript: _gene_info(rows) for transcript, rows in tdata.groupby('Transcript stable ID', sort=False)}


def tranID_convert(Ensemble_transID, organism):
    return tranIDs_convert([Ensemble_transID], organism).get(Ensemble_transID, 0)


def transcript_pfams(transcript_ids, organism):
    """Sorted Pfam IDs of every transcript that has exons, read with one query."""
    tdata = queries.pfams_of_transcripts(transcript_ids, organism)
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

    return GeneInfo(tran_name, gene_name, Ensemble_geneID, entrezID, gene_description)


def coordinate_to_exonID(gene_id, s1, e1, organism):
    exon_id = []

    df = queries.exons_of_gene(gene_id, organism)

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