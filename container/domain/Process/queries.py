"""Every SQL statement of the web app.

The organism is part of the table names and cannot be bound, so check it against VALID_ORGANISMS before calling.
"""
import pandas as pd
from django.conf import settings
from django.db import connection
from sqlalchemy import bindparam, text

engine = settings.DATABASE_ENGINE


def _read(query, **params):
    return pd.read_sql_query(sql=text(query), con=engine, params=params)


def _fetch(query, params):
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        return cursor.fetchall()


def _rows_of_transcripts(columns, table, transcript_ids, organism):
    query = text(f"""
            SELECT {columns}
            FROM {table}_{organism}
            WHERE "Transcript stable ID" IN :transcript_ids
            """).bindparams(bindparam('transcript_ids', expanding=True))
    return pd.read_sql_query(sql=query, con=engine, params={'transcript_ids': list(transcript_ids)})


def gene_info_of_transcripts(transcript_ids, organism):
    return _rows_of_transcripts('*', 'gene_info', transcript_ids, organism)


def names_of_transcripts(transcript_ids, organism):
    return _rows_of_transcripts('"Transcript stable ID", "Transcript name"', 'gene_info', transcript_ids, organism)


def pfams_of_transcripts(transcript_ids, organism):
    return _rows_of_transcripts('DISTINCT "Transcript stable ID", "Pfam ID"', 'exons_to_domains_data',
                                transcript_ids, organism)


def exons_of_transcript(transcript_id, organism):
    return _read(f"""
            SELECT *
            FROM exons_to_domains_data_{organism}
            WHERE "Transcript stable ID"=:transcript_id
            ORDER BY "Exon rank in transcript"
            """, transcript_id=transcript_id)


def transcripts_of_exon(exon_id, organism):
    return _read(f"""
            SELECT *
            FROM exons_to_domains_data_{organism}
            WHERE "Exon stable ID"=:exon_id
            ORDER BY "Exon rank in transcript"
            """, exon_id=exon_id)


def transcripts_of_gene(gene_id, organism):
    return _read(f"""
            SELECT DISTINCT "Transcript stable ID"
            FROM gene_info_{organism}
            WHERE "Gene stable ID"=:gene_id
            """, gene_id=gene_id)


def exons_of_gene(gene_id, organism):
    return _read(f"""
            SELECT *
            FROM exons_to_domains_data_{organism}
            WHERE "Transcript stable ID" IN
                (SELECT DISTINCT "Transcript stable ID"
                FROM gene_info_{organism}
                WHERE "Gene stable ID"=:gene_id )
            """, gene_id=gene_id)


def pfams_of_exons(exon_ids, organism):
    return _read(f"""
            SELECT "Exon stable ID", "Pfam ID"
            FROM exons_to_domains_data_{organism}
            WHERE "Exon stable ID" IN ({','.join([f"'{x}'" for x in exon_ids])})
            """)


def interfaces_of_exon(exon_id, side, organism):
    """Interacting proteins with the exon on one side of the table, 'x' or 'y'."""
    return _read(f"""
            SELECT DISTINCT "Transcript stable ID_x", "u_ac_1", "Transcript stable ID_y", "u_ac_2"
            FROM ppi_data_{organism}
            WHERE "Exon stable ID_{side}"=:exon_id
            """, exon_id=exon_id)


def interfaces_of_transcript(transcript_id, side, organism):
    """Interacting residues with the transcript on one side of the table, 'x' or 'y'."""
    return _read(f"""
            SELECT *
            FROM ppi_data_{organism}
            WHERE "Transcript stable ID_{side}"=:transcript_id
            """, transcript_id=transcript_id)


def distinct_pfams(transcript_ids, organism):
    placeholders = ', '.join(['%s'] * len(transcript_ids))
    rows = _fetch(f"""SELECT DISTINCT "Pfam ID" FROM exons_to_domains_data_{organism}
                      WHERE "Transcript stable ID" IN ({placeholders})""", transcript_ids)
    return [row[0] for row in rows if row[0] is not None]


def name_and_gene_of_transcript(transcript_id, organism):
    return _fetch(f"""SELECT DISTINCT "Transcript name", "Gene stable ID" FROM gene_info_{organism}
                      WHERE "Transcript stable ID" = %s""", [transcript_id])[0]


def gene_id_of_symbol(symbol, organism):
    """Ensembl ID of the first gene with this symbol in any case, or None."""
    with connection.cursor() as cursor:
        cursor.execute(f"""SELECT ensembl_id FROM domain_gene_{organism} WHERE gene_symbol ILIKE %s""", [symbol])
        row = cursor.fetchone()
    return row[0] if row else None


def genes_with_symbol_prefix(prefix, organism):
    return _fetch(f"""
        SELECT gene_symbol, ensembl_id
        FROM domain_gene_{organism}
        WHERE gene_symbol ILIKE %s
        LIMIT 20
        """, [prefix + '%'])
