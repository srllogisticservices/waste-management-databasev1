import re

from waste_data.models import WasteRecord, WasteType

REFERENCE_START = 20000
WASTE_TYPE_CODE_PATTERN = re.compile(r'^WT(\d+)$', re.IGNORECASE)


def generate_waste_type_code() -> str:
    """Return next waste type code: WT001, WT002, ..."""
    max_num = 0
    for code in WasteType.objects.values_list('code', flat=True):
        match = WASTE_TYPE_CODE_PATTERN.match(code or '')
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f'WT{max_num + 1:03d}'


def waste_type_slug(waste_type: WasteType) -> str:
    """Build prefix from waste type code, e.g. WT001 -> wt001."""
    base = (waste_type.code or waste_type.name or 'waste').lower()
    slug = re.sub(r'[^a-z0-9]+', '_', base).strip('_')
    return slug or 'waste'


def generate_waste_record_reference(waste_type: WasteType) -> str:
    """
    Generate reference per waste type: {type_slug}_{number}
    e.g. waste_data_20000, msw_20001 (sequence starts at 20000 per type).
    """
    slug = waste_type_slug(waste_type)
    pattern = re.compile(rf'^{re.escape(slug)}_(\d+)$', re.IGNORECASE)
    max_num = REFERENCE_START - 1

    refs = WasteRecord.objects.filter(
        waste_type=waste_type,
        is_deleted=False,
    ).values_list('reference_number', flat=True)

    for ref in refs:
        match = pattern.match(ref or '')
        if match:
            max_num = max(max_num, int(match.group(1)))

    return f'{slug}_{max_num + 1}'
