from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.models import Role, UserActivityLog
from core.models import (
    ApplicationModule,
    DatabaseStorageDomain,
    KeySystemModule,
    SystemLayer,
    SystemModuleLink,
)
from audit.models import AuditLog, BackupRecord, DataChangeHistory
from complaints.models import (
    Complaint,
    ComplaintCategory,
    ComplaintResponse,
    Enquiry,
)
from contractors.models import (
    CollectionRecord,
    CollectionRoute,
    CollectionRouteImage,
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


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'


class UserSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.name', read_only=True)
    role_code = serializers.CharField(source='role.code', read_only=True)
    can_delete_data = serializers.SerializerMethodField()
    is_system_admin = serializers.SerializerMethodField()
    role_permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'phone',
            'organization', 'job_title', 'role', 'role_name', 'role_code',
            'can_delete_data', 'is_system_admin', 'role_permissions',
            'province', 'municipality', 'is_account_active', 'is_active',
            'date_joined',
        ]
        read_only_fields = ['date_joined']

    def get_can_delete_data(self, obj):
        from accounts.permissions import user_can_delete_data
        return user_can_delete_data(obj)

    def get_is_system_admin(self, obj):
        from accounts.permissions import user_is_system_admin
        return user_is_system_admin(obj)

    def get_role_permissions(self, obj):
        from accounts.role_access import build_user_permissions
        return build_user_permissions(obj)


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            'username', 'email', 'password', 'first_name', 'last_name',
            'phone', 'role', 'province', 'municipality',
        ]

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class ProvinceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Province
        fields = '__all__'
        read_only_fields = ('code', 'created_at', 'updated_at')


class MunicipalitySerializer(serializers.ModelSerializer):
    province_name = serializers.CharField(source='province.name', read_only=True)

    class Meta:
        model = Municipality
        fields = '__all__'
        read_only_fields = ('code', 'created_at', 'updated_at')


class WardSerializer(serializers.ModelSerializer):
    municipality_name = serializers.CharField(source='municipality.name', read_only=True)

    class Meta:
        model = Ward
        fields = '__all__'
        read_only_fields = ('code', 'created_at', 'updated_at')


class ZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = '__all__'


class CommunitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Community
        fields = '__all__'


class DisposalSiteSerializer(serializers.ModelSerializer):
    province_name = serializers.CharField(source='province.name', read_only=True)
    municipality_name = serializers.CharField(source='municipality.name', read_only=True)
    site_type_display = serializers.CharField(source='get_site_type_display', read_only=True)

    class Meta:
        model = DisposalSite
        fields = '__all__'


class WasteTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = WasteType
        fields = '__all__'
        read_only_fields = ('code', 'created_at', 'updated_at')


class WasteRecordSerializer(serializers.ModelSerializer):
    waste_type_name = serializers.CharField(source='waste_type.name', read_only=True)
    waste_type_code = serializers.CharField(source='waste_type.code', read_only=True)

    class Meta:
        model = WasteRecord
        fields = '__all__'
        read_only_fields = ('reference_number', 'created_at', 'updated_at')


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = '__all__'
        read_only_fields = (
            'project_code', 'approval_status', 'reviewed_by', 'reviewed_at',
            'created_at', 'updated_at',
        )


class ProjectActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectActivity
        fields = '__all__'


class ProvincialProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProvincialProfile
        fields = '__all__'


class MunicipalProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = MunicipalProfile
        fields = '__all__'


class ContractorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contractor
        fields = '__all__'
        read_only_fields = ('approval_status', 'reviewed_by', 'reviewed_at', 'created_at', 'updated_at')


class VehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = '__all__'


class CollectionRouteImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = CollectionRouteImage
        fields = ['id', 'route', 'image', 'image_url', 'caption', 'created_at']
        read_only_fields = ['route', 'created_at']

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url


class CollectionRouteSerializer(serializers.ModelSerializer):
    contractor_name = serializers.CharField(source='contractor.company_name', read_only=True)
    contractor_registration_id = serializers.CharField(
        source='contractor.registration_number',
        read_only=True,
    )
    waste_type_name = serializers.CharField(source='waste_type.name', read_only=True)
    waste_type_code = serializers.CharField(source='waste_type.code', read_only=True)
    disposal_site_name = serializers.CharField(source='disposal_site.name', read_only=True)
    municipality_name = serializers.CharField(source='municipality.name', read_only=True)
    images = CollectionRouteImageSerializer(many=True, read_only=True)

    class Meta:
        model = CollectionRoute
        fields = [
            'id', 'name', 'code', 'municipality', 'municipality_name',
            'contractor', 'contractor_name', 'contractor_registration_id',
            'disposal_site', 'disposal_site_name',
            'waste_type', 'waste_type_name', 'waste_type_code',
            'estimated_tonnes_collected', 'description', 'wards_covered',
            'is_active', 'images', 'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']

    def validate(self, attrs):
        if self.instance is None:
            data = {**getattr(self, 'initial_data', {}), **attrs}
            for field in ('contractor', 'disposal_site', 'waste_type', 'name', 'code', 'municipality'):
                if not data.get(field):
                    raise serializers.ValidationError({field: 'This field is required.'})
        return attrs


class CollectionRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = CollectionRecord
        fields = '__all__'


class LandfillDeliveryRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = LandfillDeliveryRecord
        fields = '__all__'


class ComplaintCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplaintCategory
        fields = '__all__'


class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = '__all__'
        read_only_fields = (
            'reference_number', 'approval_status', 'reviewed_by', 'reviewed_at',
            'created_at', 'updated_at',
        )


class EnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = Enquiry
        fields = '__all__'
        read_only_fields = (
            'approval_status', 'reviewed_by', 'reviewed_at', 'created_at', 'updated_at',
        )


class ComplaintResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplaintResponse
        fields = '__all__'


class PermitTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PermitType
        fields = '__all__'


class PermitLicenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PermitLicense
        fields = '__all__'
        read_only_fields = ('permit_number', 'created_at', 'updated_at')


class IllegalDumpingSiteSerializer(serializers.ModelSerializer):
    class Meta:
        model = IllegalDumpingSite
        fields = '__all__'
        read_only_fields = (
            'approval_status', 'reviewed_by', 'reviewed_at', 'created_at', 'updated_at',
        )


class InspectionRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = InspectionRecord
        fields = '__all__'


class ResourceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ResourceCategory
        fields = '__all__'


class PublicationResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = PublicationResource
        fields = '__all__'
        read_only_fields = (
            'approval_status', 'reviewed_by', 'reviewed_at', 'created_at', 'updated_at',
        )


class AuditLogSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = '__all__'

    def get_user_display(self, obj):
        if not obj.user:
            return '—'
        return obj.user.get_full_name() or obj.user.username


class DataChangeHistorySerializer(serializers.ModelSerializer):
    changed_by_display = serializers.SerializerMethodField()

    class Meta:
        model = DataChangeHistory
        fields = '__all__'

    def get_changed_by_display(self, obj):
        if not obj.changed_by:
            return '—'
        return obj.changed_by.get_full_name() or obj.changed_by.username


class BackupRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = BackupRecord
        fields = '__all__'


class UserActivityLogSerializer(serializers.ModelSerializer):
    user_display = serializers.SerializerMethodField()

    class Meta:
        model = UserActivityLog
        fields = '__all__'

    def get_user_display(self, obj):
        if not obj.user:
            return '—'
        return obj.user.get_full_name() or obj.user.username


class SystemModuleLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemModuleLink
        fields = '__all__'


class KeySystemModuleSerializer(serializers.ModelSerializer):
    links = SystemModuleLinkSerializer(many=True, read_only=True)

    class Meta:
        model = KeySystemModule
        fields = '__all__'


class ApplicationModuleSerializer(serializers.ModelSerializer):
    key_system_module_name = serializers.CharField(
        source='key_system_module.name',
        read_only=True,
    )
    layer_title = serializers.CharField(source='layer.title', read_only=True)
    layer_section = serializers.CharField(source='layer.section_number', read_only=True)

    class Meta:
        model = ApplicationModule
        fields = '__all__'


class DatabaseStorageDomainSerializer(serializers.ModelSerializer):
    layer_title = serializers.CharField(source='layer.title', read_only=True)
    layer_section = serializers.CharField(source='layer.section_number', read_only=True)

    class Meta:
        model = DatabaseStorageDomain
        fields = '__all__'


class SystemLayerSerializer(serializers.ModelSerializer):
    modules = ApplicationModuleSerializer(many=True, read_only=True)
    storage_domains = DatabaseStorageDomainSerializer(many=True, read_only=True)

    class Meta:
        model = SystemLayer
        fields = '__all__'


class PendingCsvImportSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    uploaded_by_name = serializers.SerializerMethodField()
    reviewed_by_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    imported_by_name = serializers.SerializerMethodField()
    required_columns = serializers.SerializerMethodField()

    class Meta:
        from waste_data.models import PendingCsvImport

        model = PendingCsvImport
        fields = (
            'id', 'module', 'original_filename', 'status', 'status_display',
            'row_count', 'missing_columns', 'validation_errors', 'review_summary',
            'import_result', 'uploaded_by', 'uploaded_by_name',
            'reviewed_by', 'reviewed_by_name', 'reviewed_at', 'review_notes',
            'approved_by', 'approved_by_name', 'approved_at', 'approval_remarks',
            'rejection_remarks', 'imported_by', 'imported_by_name', 'imported_at',
            'import_remarks', 'records_imported', 'records_updated',
            'records_skipped', 'records_failed', 'required_columns',
            'created_at', 'updated_at',
        )
        read_only_fields = fields

    def get_uploaded_by_name(self, obj):
        return _user_display(obj.uploaded_by)

    def get_reviewed_by_name(self, obj):
        return _user_display(obj.reviewed_by)

    def get_approved_by_name(self, obj):
        return _user_display(obj.approved_by)

    def get_imported_by_name(self, obj):
        return _user_display(obj.imported_by)

    def get_required_columns(self, obj):
        from waste_data.csv_import import WASTE_RECORD_CSV_COLUMNS
        return WASTE_RECORD_CSV_COLUMNS


def _user_display(user):
    if user:
        return user.get_full_name() or user.username
    return None
