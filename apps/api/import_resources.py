from import_export import fields, resources
from import_export.widgets import ForeignKeyWidget

from complaints.models import Complaint, ComplaintCategory
from contractors.models import Contractor
from enforcement.models import IllegalDumpingSite
from geography.models import Province
from permits.models import PermitLicense, PermitType
from projects.models import Project
from waste_data.models import WasteRecord, WasteType


class WasteRecordResource(resources.ModelResource):
    waste_type = fields.Field(
        column_name='waste_type_code',
        attribute='waste_type',
        widget=ForeignKeyWidget(WasteType, 'code'),
    )
    province = fields.Field(
        column_name='province_code',
        attribute='province',
        widget=ForeignKeyWidget(Province, 'code'),
    )

    class Meta:
        model = WasteRecord
        import_id_fields = ('reference_number',)
        fields = (
            'reference_number', 'waste_type', 'quantity', 'unit',
            'waste_source', 'disposal_method', 'collection_location',
            'collection_date', 'province', 'notes',
        )


class PermitLicenseResource(resources.ModelResource):
    permit_type = fields.Field(
        column_name='permit_type_code',
        attribute='permit_type',
        widget=ForeignKeyWidget(PermitType, 'code'),
    )

    class Meta:
        model = PermitLicense
        import_id_fields = ('permit_number',)
        fields = (
            'permit_number', 'permit_type', 'license_holder_name',
            'issue_date', 'expiry_date', 'renewal_status', 'compliance_conditions',
        )


class ComplaintResource(resources.ModelResource):
    category = fields.Field(
        column_name='category_name',
        attribute='category',
        widget=ForeignKeyWidget(ComplaintCategory, 'name'),
    )

    class Meta:
        model = Complaint
        import_id_fields = ('reference_number',)
        fields = (
            'reference_number', 'category', 'complainant_name',
            'complainant_email', 'complainant_phone', 'description',
            'location_description', 'status', 'latitude', 'longitude',
        )


class IllegalDumpingResource(resources.ModelResource):
    province = fields.Field(
        column_name='province_code',
        attribute='province',
        widget=ForeignKeyWidget(Province, 'code'),
    )

    class Meta:
        model = IllegalDumpingSite
        import_id_fields = ('reference_number',)
        fields = (
            'reference_number', 'site_description', 'province',
            'reported_date', 'latitude', 'longitude', 'case_status',
        )


class ProjectResource(resources.ModelResource):
    province = fields.Field(
        column_name='province_code',
        attribute='province',
        widget=ForeignKeyWidget(Province, 'code'),
    )

    class Meta:
        model = Project
        import_id_fields = ('project_code',)
        fields = (
            'project_code', 'name', 'description', 'province',
            'status', 'progress_percent', 'budget_amount', 'start_date', 'end_date',
        )


class ContractorResource(resources.ModelResource):
    class Meta:
        model = Contractor
        import_id_fields = ('company_name',)
        fields = (
            'company_name', 'registration_number', 'contact_person',
            'phone', 'email', 'address', 'is_active',
        )


IMPORT_REGISTRY = {
    'waste-records': {'resource': WasteRecordResource, 'formats': ('csv', 'xlsx')},
    'permits': {'resource': PermitLicenseResource, 'formats': ('csv', 'xlsx')},
    'complaints': {'resource': ComplaintResource, 'formats': ('csv', 'xlsx')},
    'illegal-dumping': {'resource': IllegalDumpingResource, 'formats': ('csv', 'xlsx')},
    'projects': {'resource': ProjectResource, 'formats': ('csv', 'xlsx')},
    'contractors': {'resource': ContractorResource, 'formats': ('csv', 'xlsx')},
}
