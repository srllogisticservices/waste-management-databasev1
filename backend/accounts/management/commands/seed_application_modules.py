from django.core.management.base import BaseCommand

from core.models import ApplicationModule, SystemLayer

APPLICATION_LAYER_DESCRIPTION = (
    'This layer contains the main system logic and functions. It manages user '
    'requests, validates data, processes reports, controls access, and connects '
    'the front-end to the database.'
)

MODULES = [
    {
        'code': 'user_management',
        'name': 'User Management',
        'description': 'User accounts, roles, permissions, and access control.',
        'responsibilities': (
            'User registration; login; password management; role assignment; '
            'permission control; user activity tracking; account activation and deactivation'
        ),
        'django_app': 'accounts',
        'api_base_path': '/api/users/',
        'frontend_route': '',
        'sort_order': 1,
    },
    {
        'code': 'waste_data_management',
        'name': 'Waste Data Management',
        'description': 'Collection and storage of waste-related data from all sources.',
        'responsibilities': (
            'Recording waste type, quantity, source, disposal method, collection location, '
            'landfill/disposal site; file uploads; search and filter waste records'
        ),
        'django_app': 'waste_data',
        'api_base_path': '/api/waste-records/',
        'frontend_route': 'waste-records',
        'sort_order': 2,
    },
    {
        'code': 'project_monitoring',
        'name': 'Project Monitoring',
        'description': 'Waste management projects and program activity tracking.',
        'responsibilities': (
            'Project registration; location mapping; budget and funding; activity tracking; '
            'progress updates; outputs and outcomes; completion reports'
        ),
        'django_app': 'projects',
        'api_base_path': '/api/projects/',
        'frontend_route': 'projects',
        'sort_order': 3,
    },
    {
        'code': 'provincial_municipal_profiles',
        'name': 'Provincial and Municipal Profiles',
        'description': 'Waste profiles for provinces, municipalities, wards, zones, and communities.',
        'responsibilities': (
            'Province and municipal profiles; ward and zone records; service coverage; '
            'facility information; key challenges; priority needs and gaps'
        ),
        'django_app': 'profiles',
        'api_base_path': '/api/provincial-profiles/',
        'frontend_route': 'provinces',
        'sort_order': 4,
    },
    {
        'code': 'contractor_collection_tracking',
        'name': 'Contractor and Collection Tracking',
        'description': 'Waste collection services and contractor performance.',
        'responsibilities': (
            'Contractor and vehicle registration; route assignment; collection schedules; '
            'completed collections; landfill deliveries; performance reporting'
        ),
        'django_app': 'contractors',
        'api_base_path': '/api/contractors/',
        'frontend_route': 'contractors',
        'sort_order': 5,
    },
    {
        'code': 'complaints_enquiries',
        'name': 'Complaints and Enquiries',
        'description': 'Public complaints and stakeholder enquiries management.',
        'responsibilities': (
            'Complaint and enquiry submission; categories; location; status tracking; '
            'assigned officer; responses; resolution reports'
        ),
        'django_app': 'complaints',
        'api_base_path': '/api/complaints/',
        'frontend_route': 'complaints',
        'sort_order': 6,
    },
    {
        'code': 'waste_permit_license',
        'name': 'Waste Permit and License Records',
        'description': 'Waste discharge licenses, permits, approvals, and compliance documents.',
        'responsibilities': (
            'Permit registration; license holder details; permit type; issue and expiry dates; '
            'renewal status; compliance conditions; supporting documents'
        ),
        'django_app': 'permits',
        'api_base_path': '/api/permits/',
        'frontend_route': 'permits',
        'sort_order': 7,
    },
    {
        'code': 'enforcement_illegal_dumping',
        'name': 'Enforcement and Illegal Dumping Monitoring',
        'description': 'Enforcement actions and illegal dumping incident records.',
        'responsibilities': (
            'Illegal dumping site records; GPS/location; photo upload; inspections; '
            'enforcement notices; penalties; follow-up actions; case status tracking'
        ),
        'django_app': 'enforcement',
        'api_base_path': '/api/illegal-dumping/',
        'frontend_route': 'illegal-dumping',
        'sort_order': 8,
    },
    {
        'code': 'resources_publications',
        'name': 'Resources and Publications',
        'description': 'Awareness, education, and communication materials.',
        'responsibilities': (
            'Upload publications and awareness materials; policies and reports; '
            'categorization; search and download files'
        ),
        'django_app': 'resources',
        'api_base_path': '/api/resources/',
        'frontend_route': 'resources',
        'sort_order': 9,
    },
    {
        'code': 'reporting_dashboard',
        'name': 'Reporting and Dashboard',
        'description': 'Dashboards, analytics, and decision-support reporting.',
        'responsibilities': (
            'Dashboard summaries; charts and graphs; waste trends; project, complaint, '
            'contractor, and permit dashboards; export to PDF, Excel, and CSV'
        ),
        'django_app': 'reporting',
        'api_base_path': '/api/dashboard/summary/',
        'frontend_route': 'dashboard',
        'sort_order': 10,
    },
    {
        'code': 'data_import_export',
        'name': 'Data Import and Export',
        'description': 'Bulk data import and export utilities.',
        'responsibilities': (
            'Upload Excel and CSV; import templates; export records to Excel; '
            'export reports to PDF; export datasets to CSV'
        ),
        'django_app': 'api',
        'api_base_path': '/api/import/',
        'frontend_route': 'import',
        'sort_order': 11,
    },
    {
        'code': 'audit_trail_backup',
        'name': 'Audit Trail and Backup',
        'description': 'Data protection, activity logging, and backup recovery.',
        'responsibilities': (
            'Automatic and manual database backup; audit trail; user activity logs; '
            'data edit history; deleted record tracking; recovery process'
        ),
        'django_app': 'audit',
        'api_base_path': '/api/audit-logs/',
        'frontend_route': '',
        'sort_order': 12,
    },
]


class Command(BaseCommand):
    help = 'Seed 2.2 Application Layer and core modules into the database'

    def handle(self, *args, **options):
        layer, _ = SystemLayer.objects.update_or_create(
            code='application',
            defaults={
                'section_number': '2.2',
                'title': 'Application Layer',
                'description': APPLICATION_LAYER_DESCRIPTION,
                'sort_order': 2,
                'is_active': True,
            },
        )
        created = 0
        for data in MODULES:
            _, was_created = ApplicationModule.objects.update_or_create(
                code=data['code'],
                defaults={**data, 'layer': layer},
            )
            if was_created:
                created += 1
        self.stdout.write(
            self.style.SUCCESS(
                f'Application layer "{layer.title}" with {len(MODULES)} modules '
                f'({created} new).'
            )
        )
