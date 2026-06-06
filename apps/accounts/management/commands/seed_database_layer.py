from django.core.management.base import BaseCommand

from core.models import DatabaseStorageDomain, SystemLayer

DATABASE_LAYER_DESCRIPTION = (
    'The database layer stores all waste management records in a structured format. '
    'A relational database such as MySQL is used in production (SQLite for local development).'
)

STORAGE_DOMAINS = [
    {
        'code': 'users_roles',
        'name': 'Users and roles',
        'description': 'System accounts, role definitions, and permission flags.',
        'stores': 'User profiles, role codes, activity logs',
        'django_apps': 'accounts',
        'example_models': 'User, Role, UserActivityLog',
        'sort_order': 1,
    },
    {
        'code': 'geography',
        'name': 'Provinces, wards, zones, and communities',
        'description': 'Administrative and service-area geography hierarchy.',
        'stores': 'Provinces, municipalities, wards, zones, communities, disposal sites',
        'django_apps': 'geography',
        'example_models': 'Province, Municipality, Ward, Zone, Community, DisposalSite',
        'sort_order': 2,
    },
    {
        'code': 'waste_types_quantities',
        'name': 'Waste types and waste quantities',
        'description': 'Waste classification and quantity records from all sources.',
        'stores': 'Waste types, quantities, sources, disposal methods, collection points',
        'django_apps': 'waste_data',
        'example_models': 'WasteType, WasteRecord, WasteRecordAttachment',
        'sort_order': 3,
    },
    {
        'code': 'projects_programs',
        'name': 'Projects and programs',
        'description': 'Waste management projects, activities, outputs, and outcomes.',
        'stores': 'Project details, budgets, progress, activities, outputs',
        'django_apps': 'projects',
        'example_models': 'Project, ProjectActivity, ProjectOutput',
        'sort_order': 4,
    },
    {
        'code': 'contractors_vehicles',
        'name': 'Contractors and vehicles',
        'description': 'Registered contractors and their fleet.',
        'stores': 'Company details, contacts, vehicle registration and capacity',
        'django_apps': 'contractors',
        'example_models': 'Contractor, Vehicle',
        'sort_order': 5,
    },
    {
        'code': 'collection_landfill',
        'name': 'Collection routes and landfill records',
        'description': 'Collection operations and landfill delivery data.',
        'stores': 'Routes, schedules, collection records, landfill deliveries',
        'django_apps': 'contractors, geography',
        'example_models': 'CollectionRoute, CollectionSchedule, CollectionRecord, LandfillDeliveryRecord',
        'sort_order': 6,
    },
    {
        'code': 'complaints_enquiries',
        'name': 'Complaints and enquiries',
        'description': 'Public complaints and stakeholder enquiries.',
        'stores': 'Complaint details, categories, responses, enquiry threads',
        'django_apps': 'complaints',
        'example_models': 'Complaint, Enquiry, ComplaintCategory, ComplaintResponse',
        'sort_order': 7,
    },
    {
        'code': 'permits_licenses',
        'name': 'Permits and licenses',
        'description': 'Waste discharge permits, licenses, and compliance documents.',
        'stores': 'Permit types, license holders, issue/expiry dates, renewal status',
        'django_apps': 'permits',
        'example_models': 'PermitType, PermitLicense, PermitDocument',
        'sort_order': 8,
    },
    {
        'code': 'enforcement_actions',
        'name': 'Enforcement actions',
        'description': 'Inspections, notices, penalties, and follow-up enforcement.',
        'stores': 'Inspection records, enforcement notices, penalties, follow-ups',
        'django_apps': 'enforcement',
        'example_models': 'InspectionRecord, EnforcementNotice, PenaltyRecord, FollowUpAction',
        'sort_order': 9,
    },
    {
        'code': 'illegal_dumping',
        'name': 'Illegal dumping records',
        'description': 'Unauthorized dumping sites and case tracking.',
        'stores': 'Site location, GPS, photos, case status, waste observed',
        'django_apps': 'enforcement',
        'example_models': 'IllegalDumpingSite, DumpingSitePhoto',
        'sort_order': 10,
    },
    {
        'code': 'resources_publications',
        'name': 'Resources and publications',
        'description': 'Awareness materials, policies, guidelines, and reports.',
        'stores': 'Publication metadata, categories, download counts',
        'django_apps': 'resources',
        'example_models': 'ResourceCategory, PublicationResource',
        'sort_order': 11,
    },
    {
        'code': 'uploaded_files',
        'name': 'Uploaded files and documents',
        'description': 'Binary files linked to waste, permit, enforcement, and resource records.',
        'stores': 'File paths under media storage for attachments and uploads',
        'django_apps': 'waste_data, permits, enforcement, resources, projects',
        'example_models': 'WasteRecordAttachment, PermitDocument, DumpingSitePhoto, PublicationResource',
        'sort_order': 12,
    },
    {
        'code': 'reports_audit',
        'name': 'Reports and audit logs',
        'description': 'System activity, data changes, and backup history.',
        'stores': 'Audit trail, field change history, backup records',
        'django_apps': 'audit',
        'example_models': 'AuditLog, DataChangeHistory, BackupRecord',
        'sort_order': 13,
    },
    {
        'code': 'provincial_municipal_profiles',
        'name': 'Provincial and municipal waste profiles',
        'description': 'Waste service coverage, facilities, challenges, and gaps.',
        'stores': 'Provincial and municipal profile records, facility information',
        'django_apps': 'profiles',
        'example_models': 'ProvincialProfile, MunicipalProfile, WasteFacilityInfo',
        'sort_order': 14,
    },
]

FRONTEND_ROUTES = {
    'users_roles': '',
    'geography': 'provinces',
    'waste_types_quantities': 'waste-records',
    'projects_programs': 'projects',
    'contractors_vehicles': 'contractors',
    'collection_landfill': 'collection-records',
    'complaints_enquiries': 'complaints',
    'permits_licenses': 'permits',
    'enforcement_actions': 'illegal-dumping',
    'illegal_dumping': 'illegal-dumping',
    'resources_publications': 'resources',
    'uploaded_files': 'resources',
    'reports_audit': 'database-management',
    'provincial_municipal_profiles': 'provinces',
}


class Command(BaseCommand):
    help = 'Seed 2.3 Database Layer and storage domains into the database'

    def handle(self, *args, **options):
        layer, _ = SystemLayer.objects.update_or_create(
            code='database',
            defaults={
                'section_number': '2.3',
                'title': 'Database Layer',
                'description': DATABASE_LAYER_DESCRIPTION,
                'sort_order': 3,
                'is_active': True,
            },
        )
        created = 0
        for data in STORAGE_DOMAINS:
            payload = {
                **data,
                'layer': layer,
                'frontend_route': FRONTEND_ROUTES.get(data['code'], ''),
            }
            _, was_created = DatabaseStorageDomain.objects.update_or_create(
                code=data['code'],
                defaults=payload,
            )
            if was_created:
                created += 1
        self.stdout.write(
            self.style.SUCCESS(
                f'Database layer "{layer.title}" with {len(STORAGE_DOMAINS)} domains '
                f'({created} new).'
            )
        )
