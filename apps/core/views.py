from django.core.management import call_command
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import DenyPublicUser, IsSystemAdmin
from audit.models import BackupRecord
from core.database_stats import build_domain_stats, get_database_engine_info


@api_view(['GET'])
@permission_classes([IsAuthenticated, DenyPublicUser])
def database_management_overview(request):
    """Unified database management dashboard: engine, domains, counts, backups."""
    domains, grand_total = build_domain_stats()
    engine = get_database_engine_info()
    latest_backup = BackupRecord.objects.order_by('-created_at').first()
    recent_backups = BackupRecord.objects.order_by('-created_at')[:5]

    return Response({
        'layer': {
            'section': '2.3',
            'title': 'Database Layer',
            'description': (
                'The database layer stores all waste management records in a '
                'structured format using a relational database (MySQL in production).'
            ),
        },
        'engine': engine,
        'summary': {
            'total_records': grand_total,
            'domain_count': len(domains),
            'active_domains': sum(1 for d in domains if d['record_count'] > 0),
        },
        'domains': domains,
        'backups': {
            'latest': {
                'id': latest_backup.id,
                'backup_type': latest_backup.backup_type,
                'status': latest_backup.status,
                'file_path': latest_backup.file_path,
                'file_size_bytes': latest_backup.file_size_bytes,
                'created_at': latest_backup.created_at,
            } if latest_backup else None,
            'recent': [
                {
                    'id': b.id,
                    'backup_type': b.backup_type,
                    'status': b.status,
                    'file_size_bytes': b.file_size_bytes,
                    'created_at': b.created_at,
                }
                for b in recent_backups
            ],
        },
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsSystemAdmin])
def database_management_run_backup(request):
    call_command('run_backup', type='manual', user_id=request.user.pk)
    latest = BackupRecord.objects.order_by('-created_at').first()
    return Response(
        {
            'status': latest.status if latest else 'pending',
            'file_path': latest.file_path if latest else '',
        },
        status=status.HTTP_201_CREATED,
    )
