from decimal import Decimal

from django.core.management.base import BaseCommand

from geography.models import DisposalSite, Province


DISPOSAL_DESTINATIONS = [
    {
        'name': 'Honiara Municipal Landfill',
        'site_type': DisposalSite.SiteType.LANDFILL,
        'address': 'Mosquito Island / Honiara waste disposal area',
        'latitude': Decimal('-9.4280000'),
        'longitude': Decimal('159.9490000'),
        'capacity_tonnes': Decimal('250000'),
        'operator': 'Honiara City Council / ECD',
        'notes': 'Primary municipal landfill destination for Honiara collection routes.',
    },
    {
        'name': 'Molosi Landfill',
        'site_type': DisposalSite.SiteType.LANDFILL,
        'address': 'Molosi, Guadalcanal Province',
        'latitude': Decimal('-9.5120000'),
        'longitude': Decimal('160.0450000'),
        'capacity_tonnes': Decimal('180000'),
        'operator': 'Guadalcanal Provincial Government',
        'notes': 'Provincial landfill for Guadalcanal waste collection routes.',
    },
    {
        'name': 'Henderson Transfer Station',
        'site_type': DisposalSite.SiteType.TRANSFER,
        'address': 'Henderson, Honiara',
        'latitude': Decimal('-9.4410000'),
        'longitude': Decimal('160.0230000'),
        'capacity_tonnes': Decimal('15000'),
        'operator': 'Contractor transfer hub',
        'notes': 'Transfer station before final haul to landfill.',
    },
    {
        'name': 'ECD Recycling & Recovery Centre',
        'site_type': DisposalSite.SiteType.RECYCLING,
        'address': 'National recovery facility (placeholder)',
        'capacity_tonnes': Decimal('5000'),
        'operator': 'Environment and Conservation Division',
        'notes': 'Recyclables and recoverable materials processing.',
    },
]


class Command(BaseCommand):
    help = 'Seed landfill and disposal destination sites for collection routes'

    def handle(self, *args, **options):
        province, _ = Province.objects.get_or_create(
            code='NAT',
            defaults={'name': 'National (placeholder)', 'is_active': True},
        )

        created = 0
        for data in DISPOSAL_DESTINATIONS:
            _, was_created = DisposalSite.objects.update_or_create(
                name=data['name'],
                province=province,
                defaults={
                    **data,
                    'is_operational': True,
                },
            )
            if was_created:
                created += 1

        landfill_count = DisposalSite.objects.filter(
            site_type=DisposalSite.SiteType.LANDFILL,
            is_operational=True,
        ).count()
        self.stdout.write(
            self.style.SUCCESS(
                f'Disposal destinations ready ({created} new). '
                f'{landfill_count} active landfill(s) available for routes.'
            )
        )
