import re

from geography.models import Municipality, Province, Ward

PROVINCE_CODE_PATTERN = re.compile(r'^PROV(\d+)$', re.IGNORECASE)
MUNICIPALITY_CODE_START = 200
MUNICIPALITY_CODE_PATTERN = re.compile(r'^MP(\d+)$', re.IGNORECASE)
WARD_CODE_START = 300


def generate_next_province_code():
    """Return next province code in sequence: PROV01, PROV02, ..."""
    max_num = 0
    for code in Province.objects.values_list('code', flat=True):
        match = PROVINCE_CODE_PATTERN.match(code or '')
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f'PROV{max_num + 1:02d}'


def generate_municipality_code() -> str:
    """Return next municipality code: MP200, MP201, MP202, ..."""
    max_num = MUNICIPALITY_CODE_START - 1
    for code in Municipality.objects.values_list('code', flat=True):
        match = MUNICIPALITY_CODE_PATTERN.match(code or '')
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f'MP{max_num + 1}'


def municipality_ward_prefix(municipality: Municipality) -> str:
    """
    Build ward code prefix from municipality code, e.g. MUN -> Mun, CHIT -> Chi.
    """
    raw = (municipality.code or municipality.name.split()[0] or 'MUN').strip()
    if not raw:
        return 'Mun'
    if len(raw) >= 3:
        return raw[0].upper() + raw[1:3].lower()
    return raw.capitalize()


def generate_ward_code(municipality: Municipality) -> str:
    """
    Generate ward code per municipality: Mun300, Mun301, Chi300, ...
    Sequence starts at 300 for each municipality.
    """
    prefix = municipality_ward_prefix(municipality)
    pattern = re.compile(rf'^{re.escape(prefix)}(\d+)$', re.IGNORECASE)
    max_num = WARD_CODE_START - 1

    for code in Ward.objects.filter(municipality=municipality).values_list('code', flat=True):
        match = pattern.match(code or '')
        if match:
            max_num = max(max_num, int(match.group(1)))

    return f'{prefix}{max_num + 1}'

