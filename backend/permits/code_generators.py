import re
from datetime import date

from permits.models import PermitLicense

PERMIT_NUMBER_PATTERN = re.compile(r'^(\d{4})(\d{2})(\d{3})$')


def permit_number_prefix(for_date: date) -> str:
    """Year + month prefix, e.g. 202606 for June 2026."""
    return f'{for_date.year}{for_date.month:02d}'


def generate_permit_number(issue_date: date | None = None) -> str:
    """
    Return next permit number: YYYYMM + 3-digit sequence (000, 001, …).
    Sequence resets each calendar month, e.g. 202606000, 202606001.
    """
    issue_date = issue_date or date.today()
    prefix = permit_number_prefix(issue_date)
    max_seq = -1

    for number in PermitLicense.objects.filter(is_deleted=False).values_list(
        'permit_number', flat=True,
    ):
        match = PERMIT_NUMBER_PATTERN.match(number or '')
        if match and f'{match.group(1)}{match.group(2)}' == prefix:
            max_seq = max(max_seq, int(match.group(3)))

    return f'{prefix}{max_seq + 1:03d}'
