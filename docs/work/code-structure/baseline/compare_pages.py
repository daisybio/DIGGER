"""Compare whole pages and search forms of the old and the current code byte by byte, for random IDs.

  baseline.sh old python /baseline/compare_pages.py record human >old-human.json
  baseline.sh new python /baseline/compare_pages.py record human >new-human.json
  python3 compare_pages.py diff old-human.json new-human.json

Meant for changes that must not alter the HTML at all. Pages with HTTP 500 are compared by status only.
"content" instead of "diff" compares what the snapshot reader finds, for changes that rewrite the scripts of a page. It needs
the current code: baseline.sh new python /baseline/compare_pages.py content run/old-human.json run/new-human.json
"""
import collections
import json
import logging
import random
import sys

FORM_INPUTS = ["", " ", ",", "a,b", " ENST1 , ENST2 ", "NOSUCH", "a~b", "<b>x</b>", "TP53", "trp53", " Trp53 ", "tp53.1",
               "TP53+x", "100%", "ENST00000269305", "ENST00000269305.9", " ENSP00000269305 ", "ENSG00000141510+1",
               "ENSG00000141510%20x", "ENSMUST00000151406.2", "ENSE00003518480", " ENSE0000 3518480 ",
               "ENSE00003518480.1,ENSE00003611871", "ENSE00003611871,ENSE00003518480.1", "ENSMUSG00000027323", "ENST",
               "ENST12x", "xENST12", "ENSG00000141510 7675052 7675236", "ENSG00000141510 1 2", "ENSG00000141510 1 99999"]


def urls(organism):
    import pandas as pd
    from django.conf import settings
    from urllib.parse import urlencode

    def sample(column, table, size):
        query = f'SELECT DISTINCT "{column}" i FROM {table}_{organism}'
        if table == "exons_to_domains_data":
            query += ' WHERE "Pfam ID" IS NOT NULL'
        return random.Random(7).sample(sorted(pd.read_sql_query(query, settings.DATABASE_ENGINE).i), size)

    transcripts = sample("Transcript stable ID", "exons_to_domains_data", 130)
    yield from (f"/ID/{organism}/{i}" for i in transcripts)
    yield from (f"/ID/exon/{organism}/{i}/" for i in sample("Exon stable ID", "exons_to_domains_data", 130))
    yield from (f"/ID/gene/{organism}/{i}/" for i in sample("Gene stable ID", "gene_info", 40))
    yield from (f"/ID/gene/{organism}/multiple/{','.join(transcripts[k:k + 3])}/" for k in range(0, 45, 3))
    for page, field in (("isoform_level", "search"), ("exon_level", "search"), ("exon_level", "search 2"),
                        ("exon_level", "search 3")):
        yield from (f"/{page}?" + urlencode({field: text, "organism": organism}) for text in FORM_INPUTS)


def record(organism):
    sys.stdout = sys.stderr  # the old code prints
    import django
    django.setup()
    from django.conf import settings
    settings.ALLOWED_HOSTS = ["*"]
    settings.MEDIA_ROOT = f"/tmp/media-{organism}"  # the app creates its folders without expecting a second process
    logging.disable(logging.CRITICAL)
    from django.db import connection
    from django.test import Client

    def ilike(execute, sql, params, many, context):
        return execute(sql.replace("ILIKE", "LIKE"), params, many, context)

    client = Client(raise_request_exception=False)
    pages = {}
    with connection.execute_wrapper(ilike):
        for url in urls(organism):
            response = client.get(url)
            body = "" if response.status_code == 500 else response.content.decode()
            pages[url] = [response.status_code, response.get("Location"), body]
    json.dump(pages, sys.__stdout__)


def content(old_file, new_file):
    import django
    django.setup()
    from domain.test_snapshot_reader import read_page
    diff(old_file, new_file, lambda page: [*page[:2], read_page(page[2])])


def diff(old_file, new_file, read=lambda page: page):
    old, new = (json.load(open(f)) for f in (old_file, new_file))
    assert old.keys() == new.keys()
    different = [url for url in old if read(old[url]) != read(new[url])]
    print(len(old), "requests, status", dict(collections.Counter(page[0] for page in old.values())),
          "different:", len(different), different[:10])
    sys.exit(bool(different))


if __name__ == "__main__":
    {"record": record, "diff": diff, "content": content}[sys.argv[1]](*sys.argv[2:])
