from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from audit.models import AuditLog
from audit.services import get_client_ip, record_activity, record_audit

User = get_user_model()


class AuditedTokenObtainPairView(TokenObtainPairView):
    """Issue JWT tokens and record successful staff login for the audit trail."""

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code != 200:
            return response

        username = request.data.get('username')
        if not username:
            return response

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return response

        ip = get_client_ip(request)
        if ip:
            user.last_login_ip = ip
            user.save(update_fields=['last_login_ip'])

        record_audit(
            request,
            AuditLog.ActionType.LOGIN,
            model_name='User',
            object_id=str(user.pk),
            object_repr=user.username,
        )
        record_activity(
            request,
            'login',
            resource_type='auth',
            resource_id=str(user.pk),
            details={'username': user.username},
        )
        return response


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Record logout before the client clears its token."""
    record_audit(
        request,
        AuditLog.ActionType.LOGOUT,
        model_name='User',
        object_id=str(request.user.pk),
        object_repr=request.user.username,
    )
    record_activity(
        request,
        'logout',
        resource_type='auth',
        resource_id=str(request.user.pk),
        details={'username': request.user.username},
    )
    return Response({'detail': 'Logged out.'}, status=status.HTTP_200_OK)
