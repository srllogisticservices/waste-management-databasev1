from django.core.management.base import BaseCommand

from complaints.models import ComplaintCategory
from geography.models import Province
from permits.models import PermitType


class Command(BaseCommand):
    help = 'Seed minimal reference data for development'

    def handle(self, *args, **options):
        Province.objects.get_or_create(
            code='NAT',
            defaults={'name': 'National (placeholder)'},
        )
        ComplaintCategory.objects.get_or_create(
            name='Illegal dumping',
            defaults={'description': 'Reports of unauthorized waste disposal'},
        )
        ComplaintCategory.objects.get_or_create(
            name='Missed collection',
            defaults={'description': 'Waste collection service not performed'},
        )
        PermitType.objects.get_or_create(
            code='DISCHARGE',
            defaults={'name': 'Waste Discharge License', 'requires_renewal': True},
        )
        self.stdout.write(self.style.SUCCESS('Basic reference data ready.'))
