from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from api import auth_views, import_views, views
from core import views as core_views
from reporting import map_views, views as report_views

router = DefaultRouter()
router.register(r'roles', views.RoleViewSet)
router.register(r'users', views.UserViewSet, basename='user')
router.register(r'provinces', views.ProvinceViewSet)
router.register(r'municipalities', views.MunicipalityViewSet)
router.register(r'wards', views.WardViewSet)
router.register(r'zones', views.ZoneViewSet)
router.register(r'communities', views.CommunityViewSet)
router.register(r'disposal-sites', views.DisposalSiteViewSet)
router.register(r'waste-types', views.WasteTypeViewSet)
router.register(r'waste-records', views.WasteRecordViewSet)
router.register(r'projects', views.ProjectViewSet)
router.register(r'project-activities', views.ProjectActivityViewSet)
router.register(r'provincial-profiles', views.ProvincialProfileViewSet)
router.register(r'municipal-profiles', views.MunicipalProfileViewSet)
router.register(r'contractors', views.ContractorViewSet)
router.register(r'vehicles', views.VehicleViewSet)
router.register(r'collection-routes', views.CollectionRouteViewSet)
router.register(r'collection-records', views.CollectionRecordViewSet)
router.register(r'landfill-deliveries', views.LandfillDeliveryRecordViewSet)
router.register(r'complaint-categories', views.ComplaintCategoryViewSet)
router.register(r'complaints', views.ComplaintViewSet)
router.register(r'enquiries', views.EnquiryViewSet)
router.register(r'complaint-responses', views.ComplaintResponseViewSet)
router.register(r'permit-types', views.PermitTypeViewSet)
router.register(r'permits', views.PermitLicenseViewSet)
router.register(r'illegal-dumping', views.IllegalDumpingSiteViewSet)
router.register(r'inspections', views.InspectionRecordViewSet)
router.register(r'resource-categories', views.ResourceCategoryViewSet)
router.register(r'resources', views.PublicationResourceViewSet)
router.register(r'audit-logs', views.AuditLogViewSet)
router.register(r'change-history', views.DataChangeHistoryViewSet)
router.register(r'backups', views.BackupRecordViewSet)
router.register(r'activity-logs', views.UserActivityLogViewSet)
router.register(r'key-system-modules', views.KeySystemModuleViewSet)
router.register(r'system-module-links', views.SystemModuleLinkViewSet)
router.register(r'system-layers', views.SystemLayerViewSet)
router.register(r'application-modules', views.ApplicationModuleViewSet)
router.register(r'database-domains', views.DatabaseStorageDomainViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('auth/login/', auth_views.AuditedTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/logout/', auth_views.logout_view, name='token_logout'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('dashboard/summary/', report_views.dashboard_summary, name='dashboard_summary'),
    path('dashboard/public/', report_views.public_dashboard_summary, name='public_dashboard_summary'),
    path(
        'dashboard/complaints-by-status/',
        report_views.dashboard_complaints_by_status_detail,
        name='dashboard_complaints_by_status',
    ),
    path(
        'dashboard/projects-by-status/',
        report_views.dashboard_projects_by_status_detail,
        name='dashboard_projects_by_status',
    ),
    path(
        'dashboard/public/complaints-by-status/',
        report_views.public_dashboard_complaints_by_status_detail,
        name='public_dashboard_complaints_by_status',
    ),
    path(
        'dashboard/public/projects-by-status/',
        report_views.public_dashboard_projects_by_status_detail,
        name='public_dashboard_projects_by_status',
    ),
    path('reports/waste-trends/', report_views.waste_trends, name='waste_trends'),
    path('export/waste-records/', report_views.export_waste_records, name='export_waste_records'),
    path('database-management/overview/', core_views.database_management_overview, name='db_mgmt_overview'),
    path('database-management/backup/', core_views.database_management_run_backup, name='db_mgmt_backup'),
    path('maps/markers/', map_views.map_markers, name='map_markers'),
    path('import/modules/', import_views.import_modules_list, name='import_modules'),
    path('import/<str:module>/template/', import_views.import_template, name='import_template'),
    path('import/<str:module>/upload/', import_views.import_upload, name='import_upload'),
    path(
        'import/waste-records/submit/',
        import_views.waste_records_csv_submit,
        name='waste_records_csv_submit',
    ),
    path(
        'import/pending/',
        import_views.pending_csv_imports_list,
        name='pending_csv_imports_list',
    ),
    path(
        'import/pending/<int:pk>/',
        import_views.pending_csv_import_detail,
        name='pending_csv_import_detail',
    ),
    path(
        'import/pending/<int:pk>/preview/',
        import_views.pending_csv_import_preview,
        name='pending_csv_import_preview',
    ),
    path(
        'import/pending/<int:pk>/approve/',
        import_views.pending_csv_import_approve,
        name='pending_csv_import_approve',
    ),
    path(
        'import/pending/<int:pk>/execute/',
        import_views.pending_csv_import_execute,
        name='pending_csv_import_execute',
    ),
    path(
        'import/pending/<int:pk>/reject/',
        import_views.pending_csv_import_reject,
        name='pending_csv_import_reject',
    ),
]
