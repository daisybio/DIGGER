"""Generate a small synthetic world for the preprocess pipeline (deterministic, no network)."""
import json
import os
import pickle
import random

import networkx as nx
import pandas as pd

ORGANISM = "Mus musculus[mouse]"
N_SPROT, N_TREMBL, N_DOMAINS = 120, 25, 30
SOURCES_YML = """organism: {organism}
functions:
  - {stage}
params:
  - ignore_threshold: true
  - redo_similarities: true
  - backup_graph: true
  - iterations: 40
sources:
  mitab:
    - biogrid:
        path: "./sourcedata/raw/biogrid.mitab.txt"
        interactor_columns:
          - "Alt IDs Interactor A"
          - "Alt IDs Interactor B"
    - intact:
        path: "./sourcedata/raw/intact.txt"
        interactor_columns:
          - "Alt. ID(s) interactor A"
          - "Alt. ID(s) interactor B"
    - dip:
        path: "./sourcedata/raw/dip.txt"
        interactor_columns:
          - "ID interactor A"
          - "ID interactor B"
  mint:
    path: "./sourcedata/raw/mint.txt"
  string:
    - exp:
        path: "./sourcedata/raw/string_exp.txt"
        mapping: "./sourcedata/mart_export.txt"
    - rest:
        path: "./sourcedata/raw/string_rest.txt"
        mapping: "./sourcedata/mart_export.txt"
  mippie:
    path: "./sourcedata/raw/mippie.tsv"
    mapping: "./sourcedata/mart_export.txt"
  homology:
    path: "./sourcedata/raw/homology.tsv"
    mapping: "./sourcedata/mart_export.txt"
"""


def write_yaml(preprocess_dir, stage):
    with open(os.path.join(preprocess_dir, "database_sources.yml"), "w") as f:
        f.write(SOURCES_YML.format(organism=ORGANISM, stage=stage))


def _w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def generate(preprocess_dir, data_dir):
    rng = random.Random(7)
    src = os.path.join(preprocess_dir, "sourcedata")
    raw = os.path.join(src, "raw")

    domains = [f"PF{i:05d}" for i in range(1, N_DOMAINS + 1)]
    sprot = [f"P{i:05d}" for i in range(1, N_SPROT + 1)]
    trembl = [f"Q{i:05d}" for i in range(1, N_TREMBL + 1)]
    prot_dom = {p: rng.sample(domains, rng.choice([1, 1, 2])) for p in sprot + trembl}
    alt_acc = {p: f"O{p[1:]}" for p in sprot[:20]}

    ddis = set()
    while len(ddis) < 25:
        a, b = sorted(rng.sample(domains, 2))
        ddis.add((a, b))
    ddis = sorted(ddis)

    def has_ddi(p, q):
        return any(tuple(sorted((a, b))) in ddis for a in prot_dom[p] for b in prot_dom[q])

    all_prots = sprot + trembl
    candidates = [(p, q) for i, p in enumerate(all_prots) for q in all_prots[i + 1:] if has_ddi(p, q)]

    def sample_ppis(frac, noise):
        ppis = [c for c in candidates if rng.random() < frac]
        for _ in range(noise):
            ppis.append(tuple(rng.sample(all_prots, 2)))
        return ppis

    def acc(p):
        return alt_acc.get(p, p) if rng.random() < 0.3 else p

    def dat(prots, with_alt):
        out = []
        for p in prots:
            ac = f"AC   {p};" + (f" {alt_acc[p]};" if with_alt and p in alt_acc else "") + "\n"
            out.append("ID   X_MOUSE\n" + ac)
            for d in prot_dom[p]:
                out.append(f"DR   Pfam; {d}; dom_{d}; 1.\n")
            out.append("//\n")
        return "".join(out)

    _w(os.path.join(src, "uniprot_sprot.dat"), dat(sprot, True))
    _w(os.path.join(src, "uniprot_trembl.dat"), dat(trembl, False))

    gold_ddis = ddis[:20]
    blocks = ["# 3did flat file\n"]
    for a, b in gold_ddis:
        blocks.append(f"#=ID\tn{a}\tn{b}\t(PF{a[2:]}.12\t{b}.5)\n")
        blocks.append("#=3D\t1abc\tA:1-50\tB:2-60\t0.5\n")
        blocks.append("#=3D\t2abc\tA:1-50\tA:70-90\t0.5\n")
        blocks.append("//\n")
    _w(os.path.join(src, "3did_flat"), "".join(blocks))
    _w(os.path.join(src, "INTERACTION.txt"),
       "".join(f"{a}|{b}|3did,ipfam\n" for a, b in ddis) + "header without domains\n")

    pdb = ["# SIFTS\n", "PDB\tCHAIN\tSP_PRIMARY\tPFAM_ID\n"]
    for i, p in enumerate(sprot[:15]):
        pdb.append(f"{i:04d}\tA\t{p}\t{prot_dom[p][0]}\n")
    _w(os.path.join(src, "pdb_chain_pfam.tsv"), "".join(pdb))

    gene = {p: f"ENSMUSG{i:011d}" for i, p in enumerate(sprot, 1)}
    tran = {p: f"ENSMUST{i:011d}" for i, p in enumerate(sprot, 1)}
    prot = {p: f"ENSMUSP{i:011d}" for i, p in enumerate(sprot, 1)}
    entrez = {p: 10000 + i for i, p in enumerate(sprot, 1)}
    unmapped_prot = {t: f"ENSMUSP9{i:010d}" for i, t in enumerate(sprot[:6], 1)}
    unmapped_tran = {t: f"ENSMUST9{i:010d}" for i, t in enumerate(sprot[:6], 1)}
    rows = ["Gene stable ID\tTranscript stable ID\tProtein stable ID\tUniProtKB/Swiss-Prot ID\t"
            "NCBI gene (formerly Entrezgene) ID\tGene name\n"]
    for p in sprot[6:]:
        rows.append(f"{gene[p]}\t{tran[p]}\t{prot[p]}\t{p}\t{entrez[p]}\tg{entrez[p]}\n")
    for p in sprot[:6]:
        rows.append(f"{gene[p]}\t{tran[p]}\t\t{p}\t{entrez[p]}\tg{entrez[p]}\n")
    rows.append("ENSMUSG00000099999\tENSMUST00000099999\tENSMUSP00000099999\t\t\t\n")
    _w(os.path.join(src, "mart_export.txt"), "".join(rows))

    sp_ppi = lambda ppis: [(p, q) for p, q in ppis if p in entrez and q in entrez]  # noqa: E731

    mitab = lambda ppis, cols, fmt: ("\t".join(cols) + "\n" + "".join(  # noqa: E731
        f"{fmt(p)}\t{fmt(q)}\n" for p, q in ppis))
    biogrid = sample_ppis(0.5, 40)
    _w(os.path.join(raw, "biogrid.mitab.txt"),
       mitab(biogrid, ["Alt IDs Interactor A", "Alt IDs Interactor B"],
             lambda p: f"entrez gene/locuslink:{entrez.get(p, 1)}|uniprot/swiss-prot:{acc(p)}"))
    intact = sample_ppis(0.5, 40)
    _w(os.path.join(raw, "intact.txt"),
       mitab(intact, ["Alt. ID(s) interactor A", "Alt. ID(s) interactor B"], lambda p: f"uniprotkb:{acc(p)}")
       + "intact:EBI-1\tintact:EBI-2\n")
    dip = sample_ppis(0.5, 40)
    _w(os.path.join(raw, "dip.txt"),
       mitab(dip, ["ID interactor A", "ID interactor B"], lambda p: f"DIP-1N|refseq:NP_00{p[1:]}|uniprotkb:{acc(p)}"))
    _w(os.path.join(raw, "mint.txt"),
       "".join(f"uniprotkb:{p}\tuniprotkb:{q}\tmint\n" for p, q in sample_ppis(0.5, 40)) + "\t\tbad row\n")

    def string(ppis, extra):
        out = ["protein1 protein2 combined_score\n"]
        for p, q in sp_ppi(ppis):
            pa = prot[p] if p not in unmapped_prot else unmapped_prot[p]
            qa = prot[q] if q not in unmapped_prot else unmapped_prot[q]
            out.append(f"10090.{pa} 10090.{qa} 700\n")
        return "".join(out) + extra

    _w(os.path.join(raw, "string_exp.txt"), string(sample_ppis(0.5, 40), ""))
    _w(os.path.join(raw, "string_rest.txt"), string(sample_ppis(0.5, 40), ""))
    _w(os.path.join(raw, "mippie.tsv"),
       "entrezA\tentrezB\tscore\n" + "".join(f"{entrez[p]}\t{entrez[q]}\t0.9\n" for p, q in sp_ppi(sample_ppis(0.5, 40))))
    _w(os.path.join(raw, "homology.tsv"),
       "Input Protein ID A\tInput Protein ID B\n" + "".join(
           f"{unmapped_tran.get(p, tran[p])}\t{unmapped_tran.get(q, tran[q])}\n"
           for p, q in sp_ppi(sample_ppis(0.5, 40))))

    stub = {unmapped_prot[p]: p for p in unmapped_prot}
    stub.update({unmapped_tran[p]: p for p in unmapped_tran})
    _w(os.path.join(preprocess_dir, "mygene_stub.json"), json.dumps(stub))

    org_dir = os.path.join(data_dir, ORGANISM)
    os.makedirs(org_dir, exist_ok=True)
    ppi = nx.Graph()
    domain_g = nx.Graph()
    ddi = nx.Graph()
    for p, q in candidates:
        if p in entrez and q in entrez:
            ppi.add_edge(str(entrez[p]), str(entrez[q]))
    for (a, b) in ddis[:3]:
        domain_g.add_edge(f"10001/{a}", f"10002/{b}")
        ddi.add_edge(a, b)
    for name, obj in (("PPI", ppi), ("DomainG", domain_g), ("DDI", ddi),
                      ("gid2name", {str(v): k for k, v in entrez.items()})):
        with open(os.path.join(org_dir, f"{name}.pkl"), "wb") as f:
            pickle.dump(obj, f)


def generate_db_data(db_dir):
    exons = pd.DataFrame({
        "Gene stable ID": ["G1", "G1", "G2", "G2"],
        "Transcript stable ID": ["T1", "T1", "T2", "T2"],
        "Exon stable ID": ["E1", "E2", "E3", "E4"],
        "Gene name": ["a", "a", "b", "b"],
        "NCBI gene (formerly Entrezgene) ID": [1.0, 1.0, 2.0, 2.0],
        "Genomic coding start": [10, 50, 100, 150],
        "Genomic coding end": [40, 80, 140, 190],
        "Exon region start (bp)": [5, 45, 95, 145],
        "Exon region end (bp)": [45, 85, 145, 195],
        "CDS start": [1.0, 31.0, None, 1.0],
        "CDS end": [30.0, 60.0, None, 40.0],
    })
    domains = pd.DataFrame({"Transcript stable ID": ["T1", "T1", "T2"], "Pfam ID": ["PF1", "PF2", "PF3"],
                            "Pfam start": [1, 20, 5], "Pfam end": [15, 30, 25]})
    truth_cols = ["Unnamed: 0.1", "Gene stable ID", "Transcript stable ID", "Exon stable ID", "Gene name",
                  "NCBI gene ID", "Genomic coding start", "Genomic coding end", "Pfam ID", "Pfam start", "Pfam end"]
    truth = pd.DataFrame({c: [0] for c in truth_cols}).astype(
        {"NCBI gene ID": "int64", "Genomic coding start": "int64", "Genomic coding end": "int64",
         "Gene stable ID": object, "Transcript stable ID": object, "Exon stable ID": object,
         "Gene name": object, "Pfam ID": object})
    os.makedirs(db_dir, exist_ok=True)
    truth.to_pickle(os.path.join(db_dir, "Human"))
    pd.DataFrame({"x": [0]}).to_pickle(os.path.join(db_dir, "pdb"))
    pd.DataFrame({"x": [0]}).to_pickle(os.path.join(db_dir, "pdb_mouse.pkl"))
    exons.drop(columns=["CDS start", "CDS end"]).to_csv(os.path.join(db_dir, "exon_info_mouse.txt"), sep="\t", index=False)
    domains.to_csv(os.path.join(db_dir, "domain_info_mouse.txt"), sep="\t", index=False)
    pd.DataFrame({"Exon stable ID_x": ["E1", "E2"], "Exon stable ID_y": ["E3", "E4"]}).to_csv(
        os.path.join(db_dir, "PPI_interface_mapped_to_exon_mouse.csv"), index=False)
