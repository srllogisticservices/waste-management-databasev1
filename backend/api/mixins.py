from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import (
    CanManageComplaints,
    CanManageEnforcement,
    CanManageNationalData,
    CanManagePermits,
    CanManageProjects,
    CanManageWasteData,
    DenyPublicUser,
    user_can_delete_data,
)
from audit.services import (
    log_model_create,
    log_model_delete,
    log_model_update,
    should_audit_instance,
    snapshot_instance,
)


class AuditLoggingMixin:
    """Record create, update, and delete actions for administrator audit review."""

    audit_log_enabled = True

    def perform_create(self, serializer):
        super().perform_create(serializer)
        if self.audit_log_enabled:
            log_model_create(self.request, serializer.instance)

    def perform_update(self, serializer):
        instance = serializer.instance
        before = snapshot_instance(instance) if (
            self.audit_log_enabled and should_audit_instance(instance)
        ) else {}
        super().perform_update(serializer)
        if self.audit_log_enabled:
            instance.refresh_from_db()
            log_model_update(self.request, instance, before=before)

    def perform_destroy(self, instance):
        if self.audit_log_enabled:
            log_model_delete(self.request, instance)
        super().perform_destroy(instance)


class RestrictDeleteMixin:
    """Block DELETE for roles limited to view/update only."""

    def destroy(self, request, *args, **kwargs):
        if not user_can_delete_data(request.user):
            return Response(
                {'detail': 'Your role does not have permission to delete records.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        return super().destroy(request, *args, **kwargs)


class ECDModelViewSet(AuditLoggingMixin, RestrictDeleteMixin, viewsets.ModelViewSet):
    """Standard write API with audit trail and role-based delete restriction."""


class AuthenticatedReadViewSetMixin:
    """Allow any authenticated user to list/retrieve; subclasses set write permissions."""

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return super().get_permissions()


class StaffReadMixin:
    """Staff portal read (excludes Public User role)."""

    read_actions = ('list', 'retrieve')

    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return super().get_permissions()


class GeographyViewSetMixin(StaffReadMixin):
    read_actions = ('list', 'retrieve', 'next_code')

    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageNationalData()]


class WasteDataWriteMixin(StaffReadMixin):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        return [IsAuthenticated(), CanManageWasteData()]


class ContractorRecordsMixin(StaffReadMixin):
    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        from accounts.permissions import CanWriteContractorRecords
        return [IsAuthenticated(), CanWriteContractorRecords()]


class ProjectWriteMixin(StaffReadMixin):
    read_actions = ('list', 'retrieve', 'next_code')

    def get_permissions(self):
        if self.action in self.read_actions:
            return [IsAuthenticated(), DenyPublicUser()]
        if self.action == 'create':
            from accounts.permissions import CanManageProjectsOrStakeholder
            return [IsAuthenticated(), CanManageProjectsOrStakeholder()]
        return [IsAuthenticated(), CanManageProjects()]
