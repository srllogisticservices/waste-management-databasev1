from django.apps import apps
from django.conf import settings
from django.db.models import Model

from core.models import DatabaseStorageDomain


def _count(model_path):
    """Count records for 'app_label.ModelName'."""
    try:
        app_label, model_name = model_path.strip().split('.')
        model = apps.get_model(app_label, model_name)
        if isinstance(model, Model):
            return model.objects.count()
    except (LookupError, ValueError):
        pass
    return 0


DOMAIN_MODEL_PATHS = {
    'users_roles': ['accounts.User', 'accounts.Role', 'accounts.UserActivityLog'],
    'geography': [
        'geography.Province', 'geography.Municipality', 'geography.Ward',
        'geography.Zone', 'geography.Community', 'geography.DisposalSite',
    ],
    'waste_types_quantities': [
        'waste_data.WasteType', 'waste_data.WasteRecord', 'waste_data.WasteRecordAttachment',
    ],
    'projects_programs': ['projects.Project', 'projects.ProjectActivity', 'projects.ProjectOutput'],
    'contractors_vehicles': ['contractors.Contractor', 'contractors.Vehicle'],
    'collection_landfill': [
        'contractors.CollectionRoute', 'contractors.CollectionSchedule',
        'contractors.CollectionRecord', 'contractors.LandfillDeliveryRecord',
    ],
    'complaints_enquiries': [
        'complaints.ComplaintCategory', 'complaints.Complaint',
        'complaints.Enquiry', 'complaints.ComplaintResponse',
    ],
    'permits_licenses': ['permits.PermitType', 'permits.PermitLicense', 'permits.PermitDocument'],
    'enforcement_actions': [
        'enforcement.InspectionRecord', 'enforcement.EnforcementNotice',
        'enforcement.PenaltyRecord', 'enforcement.FollowUpAction',
    ],
    'illegal_dumping': ['enforcement.IllegalDumpingSite', 'enforcement.DumpingSitePhoto'],
    'resources_publications': ['resources.ResourceCategory', 'resources.PublicationResource'],
    'uploaded_files': [
        'waste_data.WasteRecordAttachment', 'permits.PermitDocument',
        'enforcement.DumpingSitePhoto', 'resources.PublicationResource',
    ],
    'reports_audit': ['audit.AuditLog', 'audit.DataChangeHistory', 'audit.BackupRecord'],
    'provincial_municipal_profiles': [
        'profiles.ProvincialProfile', 'profiles.MunicipalProfile', 'profiles.WasteFacilityInfo',
    ],
}


def count_domain_records(code):
    paths = DOMAIN_MODEL_PATHS.get(code, [])
    details = []
    total = 0
    for path in paths:
        n = _count(path)
        total += n
        details.append({'model': path, 'count': n})
    return total, details


def get_database_engine_info():
    db = settings.DATABASES['default']
    engine = db['ENGINE']
    if 'mysql' in engine:
        label = 'MySQL'
    elif 'sqlite' in engine:
        label = 'SQLite'
    elif 'postgresql' in engine:
        label = 'PostgreSQL'
    else:
        label = engine.split('.')[-1]
    return {
        'engine': engine,
        'engine_label': label,
        'name': str(db.get('NAME', '')),
        'host': db.get('HOST', '') or 'local',
    }


def build_domain_stats():
    domains = DatabaseStorageDomain.objects.filter(
        is_active=True,
        layer__code='database',
    ).select_related('layer').order_by('sort_order')
    results = []
    grand_total = 0
    for domain in domains:
        total, model_details = count_domain_records(domain.code)
        grand_total += total
        results.append({
            'id': domain.id,
            'code': domain.code,
            'name': domain.name,
            'description': domain.description,
            'stores': domain.stores,
            'django_apps': domain.django_apps,
            'example_models': domain.example_models,
            'frontend_route': domain.frontend_route,
            'record_count': total,
            'model_counts': model_details,
        })
    return results, grand_total
