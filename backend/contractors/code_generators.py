from contractors.models import CollectionRoute


def generate_collection_route_code() -> str:
    """Assign sequential route codes: CR-001, CR-002, …"""
    prefix = 'CR-'
    existing = CollectionRoute.objects.filter(code__startswith=prefix).values_list('code', flat=True)
    max_num = 0
    for code in existing:
        suffix = code[len(prefix):]
        if suffix.isdigit():
            max_num = max(max_num, int(suffix))
    return f'{prefix}{max_num + 1:03d}'
