import tablib
from django.core.files.base import ContentFile
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import HasRolePermission
from api.import_resources import IMPORT_REGISTRY
from api.serializers import PendingCsvImportSerializer
from audit.models import AuditLog
from waste_data.csv_import import (
    STATUS_LABELS,
    build_waste_record_template_dataset,
    execute_waste_record_import,
    preview_waste_records,
    validate_csv_structure,
)
from waste_data.models import PendingCsvImport


class CanImportData(HasRolePermission):
    required_flag = 'can_import_data'


def _get_pending(pk):
    try:
        return PendingCsvImport.objects.select_related(
            'uploaded_by', 'reviewed_by', 'approved_by', 'imported_by',
        ).get(pk=pk)
    except PendingCsvImport.DoesNotExist:
        return None


def _read_pending_file(pending):
    with pending.uploaded_file.open('rb') as stored:
        return stored.read()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def import_modules_list(request):
    return Response([
        {
            'id': key,
            'formats': spec['formats'],
            'approval_required': key == 'waste-records',
        }
        for key, spec in IMPORT_REGISTRY.items()
    ])


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanImportData])
def import_template(request, module):
    if module == 'waste-records':
        dataset = build_waste_record_template_dataset()
        fmt = request.GET.get('format', 'csv')
        if fmt == 'xlsx':
            data = dataset.xlsx
            content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            filename = 'waste-records_template.xlsx'
        else:
            data = dataset.csv
            content_type = 'text/csv'
            filename = 'waste-records_template.csv'
        response = HttpResponse(data, content_type=content_type)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    spec = IMPORT_REGISTRY.get(module)
    if not spec:
        return Response({'detail': 'Unknown module.'}, status=status.HTTP_404_NOT_FOUND)
    fmt = request.GET.get('format', 'csv')
    resource = spec['resource']()
    dataset = resource.export()
    if fmt == 'xlsx':
        data = dataset.xlsx
        content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        filename = f'{module}_template.xlsx'
    else:
        data = dataset.csv
        content_type = 'text/csv'
        filename = f'{module}_template.csv'
    response = HttpResponse(data, content_type=content_type)
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@api_view(['POST'])
@permission_classes([IsAuthenticated, CanImportData])
def import_upload(request, module):
    if module == 'waste-records':
        return Response(
            {
                'detail': (
                    'Waste record CSV imports require approval. '
                    'Use POST /api/import/waste-records/submit/ to upload for review.'
                ),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    spec = IMPORT_REGISTRY.get(module)
    if not spec:
        return Response({'detail': 'Unknown module.'}, status=status.HTTP_404_NOT_FOUND)

    upload = request.FILES.get('file')
    if not upload:
        return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)

    name = upload.name.lower()
    if name.endswith('.xlsx'):
        dataset = tablib.Dataset().load(upload.read(), format='xlsx')
    elif name.endswith('.csv'):
        dataset = tablib.Dataset().load(upload.read().decode('utf-8'), format='csv')
    else:
        return Response(
            {'detail': 'Supported formats: .csv, .xlsx'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    resource = spec['resource']()
    result = resource.import_data(dataset, dry_run=False, raise_errors=False)

    AuditLog.objects.create(
        user=request.user,
        action=AuditLog.ActionType.IMPORT,
        model_name=module,
        object_repr=upload.name,
        changes={
            'new': result.totals.get('new', 0),
            'update': result.totals.get('update', 0),
            'error': result.totals.get('error', 0),
        },
        ip_address=getattr(request, 'audit_ip', None),
    )

    errors = []
    for row in result.row_errors():
        errors.append({'row': row[0], 'errors': [str(e) for e in row[1]]})

    return Response({
        'totals': result.totals,
        'errors': errors[:50],
        'has_more_errors': len(errors) > 50,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated, CanImportData])
def waste_records_csv_submit(request):
    """Steps 1–3: upload CSV, validate structure, save as pending (no DB import)."""
    upload = request.FILES.get('file')
    if not upload:
        return Response({'detail': 'No file uploaded.'}, status=status.HTTP_400_BAD_REQUEST)

    if not upload.name.lower().endswith('.csv'):
        return Response(
            {'detail': 'Waste record approval imports must be CSV (.csv).'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    file_bytes = upload.read()
    validation = validate_csv_structure(file_bytes)

    if validation['valid']:
        import_status = PendingCsvImport.Status.AWAITING_APPROVAL
    else:
        import_status = PendingCsvImport.Status.VALIDATION_FAILED

    pending = PendingCsvImport.objects.create(
        module='waste-records',
        original_filename=upload.name,
        uploaded_file=ContentFile(file_bytes, name=upload.name),
        uploaded_by=request.user,
        status=import_status,
        row_count=validation['row_count'],
        missing_columns=validation.get('missing_columns', []),
        validation_errors={
            'headers_found': validation.get('headers_found', []),
            'status_label': STATUS_LABELS.get(import_status, import_status),
        },
    )

    AuditLog.objects.create(
        user=request.user,
        action=AuditLog.ActionType.IMPORT,
        model_name='waste-records-pending',
        object_repr=upload.name,
        changes={
            'pending_id': pending.pk,
            'status': import_status,
            'row_count': validation['row_count'],
            'missing_columns': validation.get('missing_columns', []),
        },
        ip_address=getattr(request, 'audit_ip', None),
    )

    return Response(
        PendingCsvImportSerializer(pending).data,
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanImportData])
def pending_csv_imports_list(request):
    qs = PendingCsvImport.objects.select_related(
        'uploaded_by', 'reviewed_by', 'approved_by', 'imported_by',
    )
    module = request.GET.get('module')
    if module:
        qs = qs.filter(module=module)
    status_filter = request.GET.get('status')
    if status_filter:
        qs = qs.filter(status=status_filter)
    serializer = PendingCsvImportSerializer(qs[:100], many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanImportData])
def pending_csv_import_detail(request, pk):
    pending = _get_pending(pk)
    if not pending:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
    return Response(PendingCsvImportSerializer(pending).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanImportData])
def pending_csv_import_preview(request, pk):
    """Step 4–5: preview CSV rows and automated review checks before approval."""
    pending = _get_pending(pk)
    if not pending:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    if pending.status == PendingCsvImport.Status.VALIDATION_FAILED:
        return Response(
            {
                'valid': False,
                'detail': 'CSV structure validation failed.',
                'missing_columns': pending.missing_columns,
                'summary': {},
                'rows': [],
            },
        )

    try:
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 50))
    except ValueError:
        page, page_size = 1, 50

    file_bytes = _read_pending_file(pending)
    preview = preview_waste_records(file_bytes, page=page, page_size=page_size)

    if preview.get('valid'):
        pending.review_summary = preview.get('summary', {})
        pending.save(update_fields=['review_summary', 'updated_at'])

    return Response({
        'pending_id': pending.pk,
        'filename': pending.original_filename,
        'status': pending.status,
        'status_display': pending.get_status_display(),
        **preview,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated, CanImportData])
def pending_csv_import_approve(request, pk):
    """Step 6: approval decision — status becomes Approved for Import (no DB write yet)."""
    pending = _get_pending(pk)
    if not pending:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    if pending.status != PendingCsvImport.Status.AWAITING_APPROVAL:
        return Response(
            {
                'detail': (
                    f'Cannot approve import with status '
                    f'"{pending.get_status_display()}".'
                ),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    file_bytes = _read_pending_file(pending)
    revalidation = validate_csv_structure(file_bytes)
    if not revalidation['valid']:
        pending.status = PendingCsvImport.Status.VALIDATION_FAILED
        pending.missing_columns = revalidation['missing_columns']
        pending.save()
        return Response(
            {
                'detail': 'Validation failed on approval.',
                'missing_columns': revalidation['missing_columns'],
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    preview = preview_waste_records(file_bytes, page=1, page_size=10000)
    summary = preview.get('summary', {})
    if not summary.get('can_approve', True):
        return Response(
            {
                'detail': (
                    'Cannot approve: review found blocking errors. '
                    'Preview the file and fix CSV rows first.'
                ),
                'review_summary': summary,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    remarks = (
        request.data.get('approval_remarks')
        or request.data.get('review_notes')
        or ''
    ).strip()

    pending.status = PendingCsvImport.Status.APPROVED_FOR_IMPORT
    pending.approved_by = request.user
    pending.approved_at = timezone.now()
    pending.approval_remarks = remarks
    pending.review_summary = summary
    pending.save()

    AuditLog.objects.create(
        user=request.user,
        action=AuditLog.ActionType.IMPORT,
        model_name='waste-records-pending',
        object_repr=pending.original_filename,
        changes={
            'pending_id': pending.pk,
            'action': 'approved_for_import',
            'review_summary': summary,
        },
        ip_address=getattr(request, 'audit_ip', None),
    )

    return Response(PendingCsvImportSerializer(pending).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated, CanImportData])
def pending_csv_import_execute(request, pk):
    """Steps 7–8: import into waste-management-db after approval."""
    pending = _get_pending(pk)
    if not pending:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    if pending.status != PendingCsvImport.Status.APPROVED_FOR_IMPORT:
        return Response(
            {
                'detail': (
                    f'Import can only run when status is '
                    f'"Approved for Import" (current: {pending.get_status_display()}).'
                ),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    import_remarks = (request.data.get('import_remarks') or '').strip()
    file_bytes = _read_pending_file(pending)
    result = execute_waste_record_import(file_bytes)
    totals = result['totals']
    errors = result['errors']

    pending.records_imported = totals.get('imported', totals.get('new', 0))
    pending.records_updated = totals.get('updated', totals.get('update', 0))
    pending.records_skipped = totals.get('skipped', totals.get('skip', 0))
    pending.records_failed = totals.get('failed', totals.get('error', 0))
    pending.imported_by = request.user
    pending.imported_at = timezone.now()
    pending.import_remarks = import_remarks
    pending.import_result = {
        'totals': totals,
        'errors': errors[:50],
        'has_more_errors': len(errors) > 50,
    }

    imported_count = pending.records_imported + pending.records_updated
    if pending.records_failed > 0 and imported_count == 0:
        pending.status = PendingCsvImport.Status.IMPORT_FAILED
    else:
        pending.status = PendingCsvImport.Status.IMPORTED_SUCCESSFULLY

    pending.save()

    AuditLog.objects.create(
        user=request.user,
        action=AuditLog.ActionType.IMPORT,
        model_name='waste-records',
        object_repr=pending.original_filename,
        changes={
            'pending_id': pending.pk,
            'status': pending.status,
            'records_imported': pending.records_imported,
            'records_updated': pending.records_updated,
            'records_skipped': pending.records_skipped,
            'records_failed': pending.records_failed,
            'approved_by': pending.approved_by_id,
            'approved_at': pending.approved_at.isoformat() if pending.approved_at else None,
        },
        ip_address=getattr(request, 'audit_ip', None),
    )

    return Response(PendingCsvImportSerializer(pending).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated, CanImportData])
def pending_csv_import_reject(request, pk):
    """Step 6 (rejected): file retained, no import."""
    pending = _get_pending(pk)
    if not pending:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    if pending.status not in (
        PendingCsvImport.Status.AWAITING_APPROVAL,
        PendingCsvImport.Status.VALIDATION_FAILED,
        PendingCsvImport.Status.APPROVED_FOR_IMPORT,
    ):
        return Response(
            {'detail': f'Cannot reject import with status "{pending.get_status_display()}".'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    remarks = (
        request.data.get('rejection_remarks')
        or request.data.get('review_notes')
        or ''
    ).strip()

    pending.status = PendingCsvImport.Status.REJECTED
    pending.reviewed_by = request.user
    pending.reviewed_at = timezone.now()
    pending.rejection_remarks = remarks
    pending.review_notes = remarks
    pending.save()

    return Response(PendingCsvImportSerializer(pending).data)
