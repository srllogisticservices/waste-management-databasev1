import re

from projects.models import Project

PROJECT_CODE_START = 100
PROJECT_CODE_PATTERN = re.compile(r'^PM(\d+)$', re.IGNORECASE)


def generate_project_code() -> str:
    """Return next project code: PM100, PM101, PM102, ..."""
    max_num = PROJECT_CODE_START - 1
    for code in Project.objects.filter(is_deleted=False).values_list('project_code', flat=True):
        match = PROJECT_CODE_PATTERN.match(code or '')
        if match:
            max_num = max(max_num, int(match.group(1)))
    return f'PM{max_num + 1}'
