from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from api.approval_mixins import StakeholderApprovalMixin
from api.mixins import (
    AuthenticatedReadViewSetMixin,
    ContractorRecordsMixin,
    ECDModelViewSet,
    GeographyViewSetMixin,
    ProjectWriteMixin,
    StaffReadMixin,
    WasteDataWriteMixin,
)

from accounts.models import Role, UserActivityLog
from accounts.permissions import (
    CanManageComplaints,
    CanManageEnforcement,
    CanManageNationalData,
    CanManagePermits,
    CanManageProjects,
    CanManageWasteData,
    CanViewReports,
    DenyPublicUser,
    IsSystemAdmin,
    PublicOrAuthenticated,
    user_is_contractor,
)
from api.serializers import (
    AuditLogSerializer,
    BackupRecordSerializer,
    DataChangeHistorySerializer,
    CollectionRecordSerializer,
    CollectionRouteImageSerializer,
    CollectionRouteSerializer,
    CommunitySerializer,
    ComplaintCategorySerializer,
    ComplaintResponseSerializer,
    ComplaintSerializer,
    ContractorSerializer,
    DisposalSiteSerializer,
    EnquirySerializer,
    IllegalDumpingSiteSerializer,
    InspectionRecordSerializer,
    LandfillDeliveryRecordSerializer,
    MunicipalProfileSerializer,
    MunicipalitySerializer,
    PermitLicenseSerializer,
    PermitTypeSerializer,
    ProjectActivitySerializer,
    ProjectSerializer,
    ProvinceSerializer,
    PublicationResourceSerializer,
    ProvincialProfileSerializer,
    ResourceCategorySerializer,
    RoleSerializer,
    ApplicationModuleSerializer,
    DatabaseStorageDomainSerializer,
    KeySystemModuleSerializer,
    SystemLayerSerializer,
    SystemModuleLinkSerializer,
    UserActivityLogSerializer,
    UserCreateSerializer,
    UserSerializer,
    VehicleSerializer,
    WardSerializer,
    WasteRecordSerializer,
    WasteTypeSerializer,
    ZoneSerializer,
)
from audit.models import AuditLog, BackupRecord, DataChangeHistory
from core.models import (
    ApplicationModule,
    DatabaseStorageDomain,
    KeySystemModule,
    SystemLayer,
    SystemModuleLink,
)
from complaints.models import (
    Complaint,
    ComplaintCategory,
    ComplaintResponse,
    Enquiry,
)
from contractors.models import (
    CollectionRecord,
    CollectionRoute,
    Contractor,
    LandfillDeliveryRecord,
    Vehicle,
)
from enforcement.models import IllegalDumpingSite, InspectionRecord
from geography.models import (
    Community,
    DisposalSite,
    Municipality,
    Province,
    Ward,
    Zone,
)
from permits.models import PermitLicense, PermitType
from profiles.models import MunicipalProfile, ProvincialProfile
from projects.models import Project, ProjectActivity
from resources.models import PublicationResource, ResourceCategory
from waste_data.models import WasteRecord, WasteType

User = get_user_model()


class RoleViewSet(ECDModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsSystemAdmin]


class UserViewSet(ECDModelViewSet):
    queryset = User.objects.select_related('role', 'province', 'municipality')
    filterset_fields = ['role', 'province', 'municipality', 'is_account_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']

    def get_permissions(self):
        if self.action == 'create':
            return [IsSystemAdmin()]
        if self.action in ('list', 'retrieve', 'me'):
            return [IsAuthenticated()]
        return [IsSystemAdmin()]

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        return UserSerializer

    @action(detail=False, methods=['get'])
    def me(self, request):
        return Response(UserSerializer(request.user).data)


class ProvinceViewSet(GeographyViewSetMixin, ECDModelViewSet):
    queryset = Province.objects.all()
    serializer_class = ProvinceSerializer
    search_fields = ['name', 'code']
    filterset_fields = ['is_active']

    @action(detail=False, methods=['get'], url_path='next-code')
    def next_code(self, request):
        from geography.code_generators import generate_next_province_code
        return Response({'code': generate_next_province_code()})


class MunicipalityViewSet(GeographyViewSetMixin, ECDModelViewSet):
    queryset = Municipality.objects.select_related('province')
    serializer_class = MunicipalitySerializer
    filterset_fields = ['province', 'is_active']
    search_fields = ['name', 'code']

    @action(detail=False, methods=['get'], url_path='next-code')
    def next_code(self, request):
        from geography.code_generators import generate_municipality_code
        return Response({'code': generate_municipality_code()})


class WardViewSet(GeographyViewSetMixin, ECDModelViewSet):
    queryset = Ward.objects.select_related('municipality')
    serializer_class = WardSerializer
    filterset_fields = ['municipality']

    @action(detail=False, methods=['get'], url_path='next-code')
    def next_code(self, request):
        from geography.code_generators import generate_ward_code, municipality_ward_prefix
        from geography.models import Municipality

        municipality_id = request.query_params.get('municipality')
        if not municipality_id:
            return Response(
                {'detail': 'Query parameter municipality is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            municipality = Municipality.objects.get(pk=municipality_id, is_active=True)
        except Municipality.DoesNotExist:
            return Response(
                {'detail': 'Municipality not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        code = generate_ward_code(municipality)
        return Response({
            'code': code,
            'municipality': municipality.id,
            'municipality_code': municipality.code,
            'prefix': municipality_ward_prefix(municipality),
        })


class ZoneViewSet(GeographyViewSetMixin, ECDModelViewSet):
    queryset = Zone.objects.select_related('ward')
    serializer_class = ZoneSerializer
    filterset_fields = ['ward']


class CommunityViewSet(GeographyViewSetMixin, ECDModelViewSet):
    queryset = Community.objects.select_related('ward', 'zone')
    serializer_class = CommunitySerializer
    filterset_fields = ['ward', 'zone']


class DisposalSiteViewSet(StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageWasteData()]
    queryset = DisposalSite.objects.select_related('province', 'municipality')
    serializer_class = DisposalSiteSerializer
    filterset_fields = ['province', 'site_type', 'is_operational']


class WasteTypeViewSet(StaffReadMixin, ECDModelViewSet):
    read_actions = ('list', 'retrieve', 'next_code', 'categories', 'templates')

    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageNationalData()]
    queryset = WasteType.objects.all()
    serializer_class = WasteTypeSerializer
    filterset_fields = ['category', 'is_hazardous', 'is_active']
    search_fields = ['name', 'code', 'category']

    @action(detail=False, methods=['get'], url_path='next-code')
    def next_code(self, request):
        from waste_data.code_generators import generate_waste_type_code
        return Response({'code': generate_waste_type_code()})

    @action(detail=False, methods=['get'], url_path='categories')
    def categories(self, request):
        return Response([
            {'value': c.value, 'label': c.label}
            for c in WasteType.Category
        ])

    @action(detail=False, methods=['get'], url_path='templates')
    def templates(self, request):
        from waste_data.catalog import WASTE_TYPE_CATALOG
        return Response(WASTE_TYPE_CATALOG)


class WasteRecordViewSet(AuthenticatedReadViewSetMixin, ECDModelViewSet):
    queryset = WasteRecord.objects.filter(is_deleted=False).select_related(
        'waste_type', 'province', 'municipality', 'disposal_site'
    )
    serializer_class = WasteRecordSerializer
    permission_classes = [CanManageWasteData]
    filterset_fields = ['province', 'municipality', 'waste_type', 'disposal_method']
    search_fields = ['reference_number', 'waste_source', 'collection_location']
    filter_backends = [DjangoFilterBackend]

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'next_reference'):
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageWasteData()]

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)

    @action(detail=False, methods=['get'], url_path='next-reference')
    def next_reference(self, request):
        from waste_data.code_generators import generate_waste_record_reference, waste_type_slug
        from waste_data.models import WasteType

        waste_type_id = request.query_params.get('waste_type')
        if not waste_type_id:
            return Response(
                {'detail': 'Query parameter waste_type is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            waste_type = WasteType.objects.get(pk=waste_type_id, is_active=True)
        except WasteType.DoesNotExist:
            return Response(
                {'detail': 'Waste type not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        reference_number = generate_waste_record_reference(waste_type)
        return Response({
            'reference_number': reference_number,
            'waste_type': waste_type.id,
            'waste_type_code': waste_type.code,
            'prefix': waste_type_slug(waste_type),
        })


class ProjectViewSet(StakeholderApprovalMixin, ProjectWriteMixin, ECDModelViewSet):
    queryset = Project.objects.filter(is_deleted=False)
    serializer_class = ProjectSerializer
    filterset_fields = ['province', 'municipality', 'status', 'approval_status']
    search_fields = ['project_code', 'name']

    @action(detail=False, methods=['get'], url_path='next-code')
    def next_code(self, request):
        from projects.code_generators import generate_project_code
        return Response({'project_code': generate_project_code()})


class ProjectActivityViewSet(ProjectWriteMixin, ECDModelViewSet):
    queryset = ProjectActivity.objects.select_related('project')
    serializer_class = ProjectActivitySerializer
    filterset_fields = ['project']


class ProvincialProfileViewSet(WasteDataWriteMixin, ECDModelViewSet):
    queryset = ProvincialProfile.objects.select_related('province')
    serializer_class = ProvincialProfileSerializer


class MunicipalProfileViewSet(WasteDataWriteMixin, ECDModelViewSet):
    queryset = MunicipalProfile.objects.select_related('municipality')
    serializer_class = MunicipalProfileSerializer


class ContractorViewSet(StakeholderApprovalMixin, StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageProjects()]
    queryset = Contractor.objects.all()
    serializer_class = ContractorSerializer
    filterset_fields = ['province', 'municipality', 'approval_status', 'is_active']


class VehicleViewSet(ContractorRecordsMixin, ECDModelViewSet):
    queryset = Vehicle.objects.select_related('contractor')
    serializer_class = VehicleSerializer
    filterset_fields = ['contractor']


class CollectionRouteViewSet(ContractorRecordsMixin, ECDModelViewSet):
    queryset = CollectionRoute.objects.select_related(
        'municipality',
        'contractor',
        'disposal_site',
        'waste_type',
    ).prefetch_related('images')
    serializer_class = CollectionRouteSerializer
    filterset_fields = ['contractor', 'municipality', 'disposal_site', 'waste_type', 'is_active']
    search_fields = ['name', 'code']

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'next_code'):
            return [IsAuthenticated(), DenyPublicUser()]
        if self.action == 'upload_image':
            from accounts.permissions import CanWriteContractorRecords
            return [IsAuthenticated(), CanWriteContractorRecords()]
        return super().get_permissions()

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user_is_contractor(user):
            profile = getattr(user, 'contractor_profile', None)
            if profile:
                return qs.filter(contractor=profile)
        return qs

    def perform_create(self, serializer):
        extra = {}
        profile = getattr(self.request.user, 'contractor_profile', None)
        if profile and user_is_contractor(self.request.user):
            extra['contractor'] = profile
        serializer.save(**extra)

    @action(detail=False, methods=['get'], url_path='next-code')
    def next_code(self, request):
        from contractors.code_generators import generate_collection_route_code
        return Response({'code': generate_collection_route_code()})

    @action(detail=True, methods=['post'], url_path='images')
    def upload_image(self, request, pk=None):
        route = self.get_object()
        image_file = request.FILES.get('image') or request.FILES.get('file')
        if not image_file:
            return Response(
                {'detail': 'Image file is required (use field name image or file).'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        caption = request.data.get('caption', '')
        obj = CollectionRouteImage.objects.create(
            route=route,
            image=image_file,
            caption=caption,
            uploaded_by=request.user,
        )
        return Response(
            CollectionRouteImageSerializer(obj, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class CollectionRecordViewSet(ContractorRecordsMixin, ECDModelViewSet):
    queryset = CollectionRecord.objects.select_related('route', 'contractor')
    serializer_class = CollectionRecordSerializer
    filterset_fields = ['contractor', 'route', 'collection_date']


class LandfillDeliveryRecordViewSet(ContractorRecordsMixin, ECDModelViewSet):
    queryset = LandfillDeliveryRecord.objects.select_related('disposal_site', 'contractor')
    serializer_class = LandfillDeliveryRecordSerializer


class ComplaintCategoryViewSet(StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageComplaints()]
    queryset = ComplaintCategory.objects.filter(is_active=True)
    serializer_class = ComplaintCategorySerializer


class ComplaintViewSet(StakeholderApprovalMixin, ECDModelViewSet):
    queryset = Complaint.objects.select_related('category', 'assigned_officer')
    serializer_class = ComplaintSerializer
    permission_classes = [PublicOrAuthenticated]
    allow_public_create = True
    filterset_fields = ['status', 'province', 'category', 'approval_status']

    def get_permissions(self):
        if self.action == 'create':
            return [PublicOrAuthenticated()]
        if self.action in ('list', 'retrieve', 'next_reference'):
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageComplaints()]

    @action(detail=False, methods=['get'], url_path='next-reference')
    def next_reference(self, request):
        from complaints.code_generators import generate_complaint_reference
        return Response({'reference_number': generate_complaint_reference()})


class EnquiryViewSet(StakeholderApprovalMixin, ECDModelViewSet):
    queryset = Enquiry.objects.all()
    serializer_class = EnquirySerializer
    permission_classes = [PublicOrAuthenticated]
    allow_public_create = True
    filterset_fields = ['status', 'approval_status']

    def get_permissions(self):
        if self.action == 'create':
            return [PublicOrAuthenticated()]
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated(), DenyPublicUser(), CanManageComplaints()]
        return [IsAuthenticated(), CanManageComplaints()]


class ComplaintResponseViewSet(ECDModelViewSet):
    queryset = ComplaintResponse.objects.select_related('complaint', 'responder')
    serializer_class = ComplaintResponseSerializer
    permission_classes = [CanManageComplaints]
    filterset_fields = ['complaint']


class PermitTypeViewSet(StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManagePermits()]
    queryset = PermitType.objects.filter(is_active=True)
    serializer_class = PermitTypeSerializer


class PermitLicenseViewSet(StaffReadMixin, ECDModelViewSet):
    read_actions = ('list', 'retrieve', 'next_number')

    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManagePermits()]
    queryset = PermitLicense.objects.filter(is_deleted=False)
    serializer_class = PermitLicenseSerializer
    filterset_fields = ['province', 'permit_type', 'renewal_status']
    search_fields = ['permit_number', 'license_holder_name']

    @action(detail=False, methods=['get'], url_path='next-number')
    def next_number(self, request):
        from datetime import datetime

        from permits.code_generators import generate_permit_number

        issue_date_str = request.query_params.get('issue_date')
        issue_date = None
        if issue_date_str:
            try:
                issue_date = datetime.strptime(issue_date_str, '%Y-%m-%d').date()
            except ValueError:
                return Response(
                    {'detail': 'Invalid issue_date. Use YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response({'permit_number': generate_permit_number(issue_date)})


class IllegalDumpingSiteViewSet(StakeholderApprovalMixin, StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageEnforcement()]
    queryset = IllegalDumpingSite.objects.select_related('province', 'municipality')
    serializer_class = IllegalDumpingSiteSerializer
    filterset_fields = ['province', 'case_status', 'approval_status']


class InspectionRecordViewSet(StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageEnforcement()]
    queryset = InspectionRecord.objects.select_related('site', 'inspector')
    serializer_class = InspectionRecordSerializer


class ResourceCategoryViewSet(StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageNationalData()]
    queryset = ResourceCategory.objects.filter(is_active=True)
    serializer_class = ResourceCategorySerializer


class PublicationResourceViewSet(StakeholderApprovalMixin, StaffReadMixin, ECDModelViewSet):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageNationalData()]
    queryset = PublicationResource.objects.select_related('category')
    serializer_class = PublicationResourceSerializer
    filterset_fields = ['resource_type', 'category', 'is_public', 'approval_status']
    search_fields = ['title', 'tags']


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related('user')
    serializer_class = AuditLogSerializer
    permission_classes = [IsSystemAdmin]
    filterset_fields = ['action', 'model_name', 'user']


class DataChangeHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DataChangeHistory.objects.select_related('changed_by')
    serializer_class = DataChangeHistorySerializer
    permission_classes = [IsSystemAdmin]
    filterset_fields = ['model_name', 'object_id', 'field_name', 'changed_by']


class BackupRecordViewSet(ECDModelViewSet):
    queryset = BackupRecord.objects.all()
    serializer_class = BackupRecordSerializer
    permission_classes = [IsSystemAdmin]

    @action(detail=False, methods=['post'])
    def run(self, request):
        call_command('run_backup', type='manual', user_id=request.user.pk)
        latest = BackupRecord.objects.order_by('-created_at').first()
        return Response(
            BackupRecordSerializer(latest).data if latest else {'status': 'started'},
            status=status.HTTP_201_CREATED,
        )


class UserActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UserActivityLog.objects.select_related('user')
    serializer_class = UserActivityLogSerializer
    permission_classes = [IsSystemAdmin]


class KeySystemModuleViewSet(ECDModelViewSet):
    queryset = KeySystemModule.objects.prefetch_related(
        Prefetch(
            'links',
            queryset=SystemModuleLink.objects.filter(is_active=True).order_by('sort_order'),
        )
    ).filter(is_active=True)

    serializer_class = KeySystemModuleSerializer
    filterset_fields = ['code', 'is_active']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsSystemAdmin()]


class SystemModuleLinkViewSet(ECDModelViewSet):
    queryset = SystemModuleLink.objects.select_related('key_module').filter(is_active=True)
    serializer_class = SystemModuleLinkSerializer
    filterset_fields = ['key_module', 'route']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsSystemAdmin()]


class SystemLayerViewSet(ECDModelViewSet):
    queryset = SystemLayer.objects.prefetch_related(
        Prefetch(
            'modules',
            queryset=ApplicationModule.objects.filter(is_active=True).order_by('sort_order'),
        ),
        Prefetch(
            'storage_domains',
            queryset=DatabaseStorageDomain.objects.filter(is_active=True).order_by('sort_order'),
        ),
    ).filter(is_active=True)
    serializer_class = SystemLayerSerializer
    filterset_fields = ['code', 'is_active']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsSystemAdmin()]


class ApplicationModuleViewSet(ECDModelViewSet):
    queryset = ApplicationModule.objects.select_related('layer').filter(is_active=True)
    serializer_class = ApplicationModuleSerializer
    filterset_fields = ['layer', 'code', 'is_active']
    search_fields = ['name', 'code', 'description']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsSystemAdmin()]


class DatabaseStorageDomainViewSet(ECDModelViewSet):
    queryset = DatabaseStorageDomain.objects.select_related('layer').filter(is_active=True)
    serializer_class = DatabaseStorageDomainSerializer
    filterset_fields = ['layer', 'code', 'is_active']
    search_fields = ['name', 'code', 'stores', 'example_models']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsSystemAdmin()]
