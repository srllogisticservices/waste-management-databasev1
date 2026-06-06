from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import CanApproveStakeholderData, user_can_approve_data
from audit.services import log_model_create, log_model_update, snapshot_instance
from config.common import ApprovalStatus


def user_can_auto_approve(user) -> bool:
    """ECD Officer and System Administrator may auto-approve on create."""
    return user_can_approve_data(user)


class StakeholderApprovalMixin:
    """Approve / reject stakeholder submissions stored in list tables."""

    approval_filter_field = 'approval_status'

    def perform_create(self, serializer):
        user = self.request.user
        if user.is_authenticated and user_can_auto_approve(user):
            serializer.save(
                approval_status=ApprovalStatus.APPROVED,
                reviewed_by=user,
                reviewed_at=timezone.now(),
            )
            self.on_record_approved(serializer.instance)
            serializer.instance.save()
        else:
            serializer.save(approval_status=ApprovalStatus.PENDING_REVIEW)
            self.on_record_pending(serializer.instance)
            serializer.instance.save()
        log_model_create(self.request, serializer.instance)

    def on_record_approved(self, instance):
        if 'is_active' in [f.name for f in instance._meta.fields]:
            instance.is_active = True
        if 'is_public' in [f.name for f in instance._meta.fields]:
            instance.is_public = True

    def on_record_rejected(self, instance):
        if 'is_active' in [f.name for f in instance._meta.fields]:
            instance.is_active = False
        if 'is_public' in [f.name for f in instance._meta.fields]:
            instance.is_public = False

    def on_record_pending(self, instance):
        if 'is_active' in [f.name for f in instance._meta.fields]:
            instance.is_active = False
        if 'is_public' in [f.name for f in instance._meta.fields]:
            instance.is_public = False

    def _apply_review(self, instance, status, request):
        before = snapshot_instance(instance)
        instance.approval_status = status
        instance.reviewed_by = request.user
        instance.reviewed_at = timezone.now()
        notes = request.data.get('review_notes')
        if notes is not None:
            instance.review_notes = notes
        if status == ApprovalStatus.APPROVED:
            self.on_record_approved(instance)
        elif status == ApprovalStatus.REJECTED:
            self.on_record_rejected(instance)
        elif status in (ApprovalStatus.PENDING_REVIEW, ApprovalStatus.REVISION_REQUESTED):
            self.on_record_pending(instance)
        instance.save()
        log_model_update(request, instance, before=before)
        return Response(self.get_serializer(instance).data)

    @action(
        detail=True,
        methods=['post'],
        url_path='approve',
        permission_classes=[IsAuthenticated, CanApproveStakeholderData],
    )
    def approve(self, request, pk=None):
        return self._apply_review(self.get_object(), ApprovalStatus.APPROVED, request)

    @action(
        detail=True,
        methods=['post'],
        url_path='reject',
        permission_classes=[IsAuthenticated, CanApproveStakeholderData],
    )
    def reject(self, request, pk=None):
        return self._apply_review(self.get_object(), ApprovalStatus.REJECTED, request)

    @action(
        detail=True,
        methods=['post'],
        url_path='request-revision',
        permission_classes=[IsAuthenticated, CanApproveStakeholderData],
    )
    def request_revision(self, request, pk=None):
        return self._apply_review(
            self.get_object(),
            ApprovalStatus.REVISION_REQUESTED,
            request,
        )

    @action(
        detail=True,
        methods=['post'],
        url_path='mark-pending',
        permission_classes=[IsAuthenticated, CanApproveStakeholderData],
    )
    def mark_pending(self, request, pk=None):
        return self._apply_review(
            self.get_object(),
            ApprovalStatus.PENDING_REVIEW,
            request,
        )
