import csv
import io
from datetime import timedelta

from django.db.models import Count, Sum
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import CanExportData, CanViewReports, DenyPublicUser
from complaints.models import Complaint, Enquiry
from contractors.models import CollectionRecord, Contractor
from enforcement.models import IllegalDumpingSite
from permits.models import PermitLicense
from projects.models import Project
from waste_data.models import WasteRecord


def _complaint_status_label(status_value):
    return dict(Complaint.Status.choices).get(status_value, status_value)


def _project_status_label(status_value):
    return dict(Project.Status.choices).get(status_value, status_value)


def _build_dashboard_summary():
    today = timezone.now().date()
    month_ago = today - timedelta(days=30)
    waste_month = WasteRecord.objects.filter(
        is_deleted=False,
        collection_date__gte=month_ago,
    ).aggregate(total=Sum('quantity'))['total'] or 0
    return {
        'waste_records_total': WasteRecord.objects.filter(is_deleted=False).count(),
        'waste_quantity_last_30_days': float(waste_month),
        'active_projects': Project.objects.filter(
            is_deleted=False,
            status='in_progress',
        ).count(),
        'open_complaints': Complaint.objects.exclude(
            status__in=['resolved', 'closed'],
        ).count(),
        'open_enquiries': Enquiry.objects.filter(status='open').count(),
        'active_contractors': Contractor.objects.filter(is_active=True).count(),
        'permits_expiring_soon': PermitLicense.objects.filter(
            is_deleted=False,
            expiry_date__lte=today + timedelta(days=90),
            expiry_date__gte=today,
        ).count(),
        'illegal_dumping_open': IllegalDumpingSite.objects.exclude(
            case_status='closed',
        ).count(),
        'complaints_by_status': [
            {
                'status': row['status'],
                'status_display': _complaint_status_label(row['status']),
                'count': row['count'],
            }
            for row in Complaint.objects.values('status').annotate(count=Count('id'))
        ],
        'projects_by_status': [
            {
                'status': row['status'],
                'status_display': _project_status_label(row['status']),
                'count': row['count'],
            }
            for row in Project.objects.filter(is_deleted=False)
            .values('status')
            .annotate(count=Count('id'))
        ],
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated, DenyPublicUser])
def dashboard_summary(request):
    """Aggregated KPIs for staff dashboards (all staff roles except Public User)."""
    return Response(_build_dashboard_summary())


@api_view(['GET'])
@permission_classes([AllowAny])
def public_dashboard_summary(request):
    """Public read-only dashboard for unauthenticated visitors."""
    return Response(_build_dashboard_summary())


def _serialize_complaint_row(c, public=False):
    row = {
        'id': c.id,
        'reference_number': c.reference_number,
        'status': c.status,
        'status_display': _complaint_status_label(c.status),
        'category': c.category.name if c.category_id else None,
        'complainant_name': c.complainant_name,
        'location_description': c.location_description,
        'province': c.province.name if c.province_id else None,
        'municipality': c.municipality.name if c.municipality_id else None,
        'created_at': c.created_at.isoformat() if c.created_at else None,
        'approval_status': c.approval_status,
    }
    if not public:
        row.update({
            'complainant_email': c.complainant_email,
            'complainant_phone': c.complainant_phone,
            'description': c.description[:200] if c.description else '',
            'assigned_officer': (
                c.assigned_officer.get_full_name() or c.assigned_officer.username
                if c.assigned_officer_id else None
            ),
            'resolved_at': c.resolved_at.isoformat() if c.resolved_at else None,
        })
    return row


def _serialize_project_row(p, public=False):
    row = {
        'id': p.id,
        'project_code': p.project_code,
        'name': p.name,
        'status': p.status,
        'status_display': _project_status_label(p.status),
        'province': p.province.name if p.province_id else None,
        'municipality': p.municipality.name if p.municipality_id else None,
        'progress_percent': p.progress_percent,
        'start_date': str(p.start_date) if p.start_date else None,
        'end_date': str(p.end_date) if p.end_date else None,
        'approval_status': p.approval_status,
    }
    if not public:
        row.update({
            'description': p.description[:200] if p.description else '',
            'budget_amount': float(p.budget_amount) if p.budget_amount is not None else None,
            'funding_source': p.funding_source,
            'lead_officer': (
                p.lead_officer.get_full_name() or p.lead_officer.username
                if p.lead_officer_id else None
            ),
        })
    return row


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanViewReports])
def dashboard_complaints_by_status_detail(request):
    """Records for one complaint status (management dashboard drill-down)."""
    status_value = request.GET.get('status')
    if not status_value:
        return Response({'detail': 'Query parameter "status" is required.'}, status=400)
    if status_value not in dict(Complaint.Status.choices):
        return Response({'detail': 'Invalid status.'}, status=400)

    qs = (
        Complaint.objects.filter(status=status_value)
        .select_related('category', 'province', 'municipality', 'assigned_officer')
        .order_by('-created_at')
    )
    total = qs.count()
    limit = min(int(request.GET.get('limit', 25)), 50)
    records = [_serialize_complaint_row(c, public=False) for c in qs[:limit]]
    return Response({
        'status': status_value,
        'status_display': _complaint_status_label(status_value),
        'total': total,
        'showing': len(records),
        'records': records,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanViewReports])
def dashboard_projects_by_status_detail(request):
    """Records for one project status (management dashboard drill-down)."""
    status_value = request.GET.get('status')
    if not status_value:
        return Response({'detail': 'Query parameter "status" is required.'}, status=400)
    if status_value not in dict(Project.Status.choices):
        return Response({'detail': 'Invalid status.'}, status=400)

    qs = (
        Project.objects.filter(is_deleted=False, status=status_value)
        .select_related('province', 'municipality', 'lead_officer')
        .order_by('-start_date', 'name')
    )
    total = qs.count()
    limit = min(int(request.GET.get('limit', 25)), 50)
    records = [_serialize_project_row(p, public=False) for p in qs[:limit]]
    return Response({
        'status': status_value,
        'status_display': _project_status_label(status_value),
        'total': total,
        'showing': len(records),
        'records': records,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def public_dashboard_complaints_by_status_detail(request):
    status_value = request.GET.get('status')
    if not status_value or status_value not in dict(Complaint.Status.choices):
        return Response({'detail': 'Invalid or missing status.'}, status=400)
    qs = (
        Complaint.objects.filter(status=status_value)
        .select_related('category', 'province', 'municipality')
        .order_by('-created_at')
    )
    total = qs.count()
    limit = min(int(request.GET.get('limit', 15)), 25)
    records = [_serialize_complaint_row(c, public=True) for c in qs[:limit]]
    return Response({
        'status': status_value,
        'status_display': _complaint_status_label(status_value),
        'total': total,
        'showing': len(records),
        'records': records,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def public_dashboard_projects_by_status_detail(request):
    status_value = request.GET.get('status')
    if not status_value or status_value not in dict(Project.Status.choices):
        return Response({'detail': 'Invalid or missing status.'}, status=400)
    qs = (
        Project.objects.filter(is_deleted=False, status=status_value)
        .select_related('province', 'municipality')
        .order_by('-start_date', 'name')
    )
    total = qs.count()
    limit = min(int(request.GET.get('limit', 15)), 25)
    records = [_serialize_project_row(p, public=True) for p in qs[:limit]]
    return Response({
        'status': status_value,
        'status_display': _project_status_label(status_value),
        'total': total,
        'showing': len(records),
        'records': records,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated, CanViewReports])
def waste_trends(request):
    """Waste collection trends grouped by type."""
    trends = (
        WasteRecord.objects.filter(is_deleted=False)
        .values('waste_type__name')
        .annotate(total_quantity=Sum('quantity'), record_count=Count('id'))
        .order_by('-total_quantity')
    )
    return Response(list(trends))


def _filtered_waste_records(request):
    qs = WasteRecord.objects.filter(is_deleted=False).select_related('waste_type', 'province')
    province = request.GET.get('province')
    if province:
        qs = qs.filter(province_id=province)
    return qs


@api_view(['GET'])
@permission_classes([IsAuthenticated, DenyPublicUser, CanExportData])
def export_waste_records(request):
    """Export waste records as CSV, Excel, or PDF."""
    fmt = request.GET.get('format', 'csv').lower()
    records = _filtered_waste_records(request)

    if fmt == 'xlsx':
        wb = Workbook()
        ws = wb.active
        ws.title = 'Waste Records'
        ws.append([
            'Reference', 'Waste Type', 'Quantity', 'Unit', 'Source',
            'Disposal', 'Location', 'Date', 'Province',
        ])
        for r in records:
            ws.append([
                r.reference_number,
                r.waste_type.name,
                float(r.quantity),
                r.unit,
                r.waste_source,
                r.disposal_method,
                r.collection_location,
                str(r.collection_date),
                r.province.name,
            ])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        response = HttpResponse(
            buffer.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="waste_records.xlsx"'
        return response

    if fmt == 'pdf':
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        pdf.setFont('Helvetica', 12)
        pdf.drawString(50, 800, 'ECD Waste Records Report')
        y = 770
        for r in records[:50]:
            line = f'{r.reference_number}: {r.waste_type.name} - {r.quantity} {r.unit}'
            pdf.drawString(50, y, line[:90])
            y -= 18
            if y < 50:
                pdf.showPage()
                y = 800
        pdf.save()
        buffer.seek(0)
        response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="waste_records.pdf"'
        return response

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="waste_records.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'reference_number', 'waste_type', 'quantity', 'unit', 'waste_source',
        'disposal_method', 'collection_location', 'collection_date', 'province',
    ])
    for r in records:
        writer.writerow([
            r.reference_number,
            r.waste_type.name,
            r.quantity,
            r.unit,
            r.waste_source,
            r.disposal_method,
            r.collection_location,
            r.collection_date,
            r.province.name,
        ])
    return response
