from django.core.management.base import BaseCommand

from waste_data.catalog import WASTE_TYPE_CATALOG
from waste_data.models import WasteType


class Command(BaseCommand):
    help = 'Seed standard waste types with WT001–WT010 codes and categories'

    def handle(self, *args, **options):
        created = 0
        for item in WASTE_TYPE_CATALOG:
            _, was_new = WasteType.objects.update_or_create(
                code=item['code'],
                defaults={
                    'name': item['name'],
                    'category': item['category'],
                    'is_active': True,
                },
            )
            if was_new:
                created += 1
        self.stdout.write(
            self.style.SUCCESS(
                f'Waste types ready ({created} new, {len(WASTE_TYPE_CATALOG)} total).'
            )
        )
