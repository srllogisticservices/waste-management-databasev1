from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Seed roles and basic reference data for development'

    def handle(self, *args, **options):
        call_command('seed_roles')
        call_command('seed_basics')
        call_command('seed_waste_types')
        call_command('seed_application_modules')
        call_command('seed_database_layer')
        call_command('seed_key_system_modules')
        self.stdout.write(self.style.SUCCESS('Development data ready.'))
        self.stdout.write('')
        self.stdout.write('Next steps:')
        self.stdout.write('  1. python manage.py createsuperuser')
        self.stdout.write('  2. Assign System Administrator role in Django Admin > Users')
        self.stdout.write('  3. python manage.py runserver')
        self.stdout.write('  4. Serve frontend: cd ../frontend && python -m http.server 5173')
        self.stdout.write('')
        self.stdout.write('See docs/SETUP.md for full checklist.')
