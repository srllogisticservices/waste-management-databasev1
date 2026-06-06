from django.core.management.base import BaseCommand

from core.models import ApplicationModule, KeySystemModule, SystemModuleLink

KEY_MODULES = [
    {
        'number': 1,
        'code': 'site_administration',
        'name': 'Site Administration',
        'description': (
            'This module manages system users, roles, permissions, groups, authentication, '
            'and user activity logs. It ensures that only authorized users can access, '
            'edit, approve, or report data.'
        ),
        'links': [
            {'label': 'Users', 'route': 'users', 'api_path': '/api/users/'},
            {'label': 'Roles', 'route': 'roles', 'api_path': '/api/roles/'},
            {'label': 'Audit logs', 'route': 'audit-logs', 'api_path': '/api/audit-logs/'},
            {'label': 'Change history', 'route': 'change-history', 'api_path': '/api/change-history/'},
            {'label': 'Activity logs', 'route': 'activity-logs', 'api_path': '/api/activity-logs/'},
            {'label': 'Backups', 'route': 'database-management', 'api_path': '/api/backups/'},
        ],
    },
    {
        'number': 2,
        'code': 'core_system',
        'name': 'Core System',
        'description': (
            'This module manages application modules, database storage domains, and system '
            'layers. It provides the technical structure that connects the frontend, backend, '
            'database, reporting, and security components.'
        ),
        'links': [
            {'label': 'Key system modules', 'route': 'system-modules', 'api_path': '/api/key-system-modules/'},
            {'label': 'Application layer (2.2)', 'route': 'application-layer', 'api_path': '/api/system-layers/'},
            {'label': 'Database management (2.3)', 'route': 'database-management', 'api_path': '/api/database-management/overview/'},
            {'label': 'Database domains', 'route': 'database-domains', 'api_path': '/api/database-domains/'},
            {'label': 'Data import', 'route': 'import', 'api_path': '/api/import/'},
        ],
    },
    {
        'number': 3,
        'code': 'geography',
        'name': 'Geography',
        'description': (
            'This module stores location-based information including provinces, municipalities, '
            'wards, zones, communities, and disposal sites. It helps map waste management services '
            'and identify priority areas.'
        ),
        'links': [
            {'label': 'Provinces', 'route': 'provinces', 'api_path': '/api/provinces/'},
            {'label': 'Municipalities', 'route': 'municipalities', 'api_path': '/api/municipalities/'},
            {'label': 'Wards', 'route': 'wards', 'api_path': '/api/wards/'},
            {'label': 'Zones', 'route': 'zones', 'api_path': '/api/zones/'},
            {'label': 'Communities', 'route': 'communities', 'api_path': '/api/communities/'},
            {'label': 'Landfill / disposal destinations', 'route': 'disposal-sites', 'api_path': '/api/disposal-sites/'},
            {'label': 'GIS map', 'route': 'maps', 'api_path': '/api/maps/markers/'},
        ],
    },
    {
        'number': 4,
        'code': 'waste_data',
        'name': 'Waste Data',
        'description': (
            'This module records waste types, waste quantities, waste sources, disposal methods, '
            'collection records, and other waste-related datasets. It provides the core information '
            'needed for reporting and analysis.'
        ),
        'links': [
            {'label': 'Waste types', 'route': 'waste-types', 'api_path': '/api/waste-types/'},
            {'label': 'Waste records', 'route': 'waste-records', 'api_path': '/api/waste-records/'},
            {'label': 'Collection records', 'route': 'collection-records', 'api_path': '/api/collection-records/'},
            {'label': 'Collection routes', 'route': 'collection-routes', 'api_path': '/api/collection-routes/'},
            {'label': 'Landfill deliveries', 'route': 'landfill-deliveries', 'api_path': '/api/landfill-deliveries/'},
            {'label': 'Vehicles', 'route': 'vehicles', 'api_path': '/api/vehicles/'},
        ],
    },
    {
        'number': 5,
        'code': 'stakeholder_data_collection',
        'name': 'Stakeholder Data Collection',
        'description': (
            'The system allows data input from provinces, municipalities, contractors, government '
            'agencies, private sector operators, NGOs, communities, and development partners.'
        ),
        'links': [
            {'label': 'Projects & programs', 'route': 'projects', 'api_path': '/api/projects/'},
            {'label': 'Contractors', 'route': 'contractors', 'api_path': '/api/contractors/'},
            {'label': 'Complaints', 'route': 'complaints', 'api_path': '/api/complaints/'},
            {'label': 'Enquiries', 'route': 'enquiries', 'api_path': '/api/enquiries/'},
            {'label': 'Permits & licenses', 'route': 'permits', 'api_path': '/api/permits/'},
            {'label': 'Enforcement / illegal dumping', 'route': 'illegal-dumping', 'api_path': '/api/illegal-dumping/'},
            {'label': 'Resources & publications', 'route': 'resources', 'api_path': '/api/resources/'},
            {'label': 'Public complaint form', 'route': 'public-complaint', 'api_path': '/api/complaints/'},
        ],
    },
    {
        'number': 6,
        'code': 'monitoring_reporting',
        'name': 'Monitoring and Reporting',
        'description': (
            'The platform will generate reports, summaries, charts, dashboards, and exportable '
            'records to support decision-making, compliance monitoring, project evaluation, and '
            'national reporting.'
        ),
        'links': [
            {'label': 'Waste trend report', 'route': 'waste-trends', 'api_path': '/api/reports/waste-trends/'},
            {'label': 'Export waste data', 'route': 'reports-export', 'api_path': '/api/export/waste-records/'},
        ],
    },
]

# Map legacy application module codes to key system modules
APP_MODULE_KEY_MAP = {
    'user_management': 'site_administration',
    'waste_data_management': 'waste_data',
    'project_monitoring': 'stakeholder_data_collection',
    'provincial_municipal_profiles': 'geography',
    'contractor_collection_tracking': 'waste_data',
    'complaints_enquiries': 'stakeholder_data_collection',
    'waste_permit_license': 'stakeholder_data_collection',
    'enforcement_illegal_dumping': 'stakeholder_data_collection',
    'resources_publications': 'stakeholder_data_collection',
    'reporting_dashboard': 'monitoring_reporting',
    'data_import_export': 'core_system',
    'audit_trail_backup': 'site_administration',
}


class Command(BaseCommand):
    help = 'Seed six key system modules and navigation links'

    def handle(self, *args, **options):
        created_modules = 0
        created_links = 0
        key_by_code = {}

        for i, data in enumerate(KEY_MODULES):
            links = data.pop('links')
            mod, was_new = KeySystemModule.objects.update_or_create(
                code=data['code'],
                defaults={**data, 'sort_order': i + 1},
            )
            key_by_code[mod.code] = mod
            if was_new:
                created_modules += 1

            SystemModuleLink.objects.filter(key_module=mod).delete()
            for j, link_data in enumerate(links):
                SystemModuleLink.objects.create(
                    key_module=mod,
                    sort_order=j + 1,
                    is_active=True,
                    **link_data,
                )
                created_links += 1

        for app_mod in ApplicationModule.objects.all():
            key_code = APP_MODULE_KEY_MAP.get(app_mod.code)
            if key_code and key_code in key_by_code:
                app_mod.key_system_module = key_by_code[key_code]
                app_mod.save(update_fields=['key_system_module'])

        self.stdout.write(
            self.style.SUCCESS(
                f'Key system modules: {len(KEY_MODULES)} ({created_modules} new), '
                f'links ({created_links} new).'
            )
        )
