import re

from complaints.models import Complaint

COMPLAINT_REF_PATTERN = re.compile(r'^COMP(\d+)$', re.IGNORECASE)


def generate_complaint_reference() -> str:
    """Return next complaint reference: COMP001, COMP002, ..."""
    max_num = 0
    for ref in Complaint.objects.values_list('reference_number', flat=True):
        match = COMPLAINT_REF_PATTERN.match(ref or '')
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f'COMP{max_num + 1:03d}'
