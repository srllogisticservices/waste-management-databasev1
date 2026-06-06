from rest_framework.decorators import api_view, permission_classes
from accounts.permissions import DenyPublicUser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from complaints.models import Complaint
from enforcement.models import IllegalDumpingSite
from geography.models import DisposalSite


@api_view(['GET'])
@permission_classes([IsAuthenticated, DenyPublicUser])
def map_markers(request):
    """GeoJSON-style marker list for Leaflet (complaints, dumping, disposal sites)."""
    layer = request.GET.get('layer', 'all')
    markers = []

    if layer in ('all', 'complaints'):
        for c in Complaint.objects.exclude(
            latitude__isnull=True,
            longitude__isnull=True,
        ):
            markers.append({
                'id': c.id,
                'type': 'complaint',
                'lat': float(c.latitude),
                'lng': float(c.longitude),
                'title': c.reference_number,
                'status': c.status,
                'description': c.location_description,
                'popup': f'<b>{c.reference_number}</b><br>{c.description[:120]}',
            })

    if layer in ('all', 'illegal-dumping'):
        for s in IllegalDumpingSite.objects.exclude(
            latitude__isnull=True,
            longitude__isnull=True,
        ):
            markers.append({
                'id': s.id,
                'type': 'illegal_dumping',
                'lat': float(s.latitude),
                'lng': float(s.longitude),
                'title': s.reference_number,
                'status': s.case_status,
                'description': s.site_description[:120],
                'popup': f'<b>{s.reference_number}</b><br>{s.site_description[:120]}',
            })

    if layer in ('all', 'disposal-sites'):
        for d in DisposalSite.objects.exclude(
            latitude__isnull=True,
            longitude__isnull=True,
        ):
            markers.append({
                'id': d.id,
                'type': 'disposal_site',
                'lat': float(d.latitude),
                'lng': float(d.longitude),
                'title': d.name,
                'status': d.site_type,
                'popup': f'<b>{d.name}</b><br>{d.get_site_type_display()}',
            })

    return Response({'markers': markers, 'count': len(markers)})
