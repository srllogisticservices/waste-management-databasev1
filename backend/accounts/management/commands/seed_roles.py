from django.core.management.base import BaseCommand

from accounts.models import Role
from accounts.role_access import ROLE_DESCRIPTIONS


ROLE_DEFINITIONS = [
    {
        'code': Role.Code.SYSTEM_ADMIN,
        'name': 'System Administrator',
        'description': ROLE_DESCRIPTIONS[Role.Code.SYSTEM_ADMIN],
        'can_manage_users': True,
        'can_manage_waste_data': True,
        'can_manage_projects': True,
        'can_manage_complaints': True,
        'can_manage_permits': True,
        'can_manage_enforcement': True,
        'can_view_reports': True,
        'can_export_data': True,
        'can_import_data': True,
    },
    {
        'code': Role.Code.ECD_OFFICER,
        'name': 'ECD Officer',
        'description': ROLE_DESCRIPTIONS[Role.Code.ECD_OFFICER],
        'can_manage_waste_data': True,
        'can_manage_projects': True,
        'can_manage_complaints': True,
        'can_manage_permits': True,
        'can_manage_enforcement': True,
        'can_view_reports': True,
        'can_export_data': True,
        'can_import_data': True,
    },
    {
        'code': Role.Code.PROVINCIAL_OFFICER,
        'name': 'Provincial Officer',
        'description': ROLE_DESCRIPTIONS[Role.Code.PROVINCIAL_OFFICER],
        'can_manage_waste_data': True,
        'can_manage_projects': True,
        'can_manage_complaints': True,
        'can_view_reports': True,
        'can_export_data': True,
    },
    {
        'code': Role.Code.MUNICIPAL_OFFICER,
        'name': 'Municipal Council Officer',
        'description': ROLE_DESCRIPTIONS[Role.Code.MUNICIPAL_OFFICER],
        'can_manage_waste_data': True,
        'can_manage_complaints': True,
        'can_view_reports': True,
    },
    {
        'code': Role.Code.CONTRACTOR,
        'name': 'Contractor',
        'description': ROLE_DESCRIPTIONS[Role.Code.CONTRACTOR],
    },
    {
        'code': Role.Code.DATA_ENTRY,
        'name': 'Data Entry Officer',
        'description': ROLE_DESCRIPTIONS[Role.Code.DATA_ENTRY],
        'can_manage_waste_data': True,
    },
    {
        'code': Role.Code.STAKEHOLDER,
        'name': 'Stakeholder',
        'description': ROLE_DESCRIPTIONS[Role.Code.STAKEHOLDER],
        'can_manage_projects': True,
        'can_view_reports': True,
    },
    {
        'code': Role.Code.PUBLIC,
        'name': 'Public User',
        'description': ROLE_DESCRIPTIONS[Role.Code.PUBLIC],
    },
]


class Command(BaseCommand):
    help = 'Seed default ECD user roles for RBAC'

    def handle(self, *args, **options):
        created = 0
        for data in ROLE_DEFINITIONS:
            _, was_created = Role.objects.update_or_create(
                code=data['code'],
                defaults=data,
            )
            if was_created:
                created += 1
        self.stdout.write(self.style.SUCCESS(f'Roles ready ({created} new).'))
