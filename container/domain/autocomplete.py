from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from .Process import queries
from .views import _check_organism


# Derived from here https://stackoverflow.com/questions/32465052/using-typeahead-js-in-django-project
@require_http_methods(['GET'])
def gene_symbol_autocomplete(request):
    q = request.GET.get('q')
    o = request.GET.get('o')
    data = {}

    if q:
        # Reject unknown/injected organism before it reaches the raw table name.
        _check_organism(o)
        rows = queries.genes_with_symbol_prefix(q, o)
        data = [{'gene_symbol': row[0], 'ensembl_id': row[1]} for row in rows]

    return JsonResponse(data, safe=False)
