import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from audit.models import BackupRecord


class Command(BaseCommand):
    help = 'Create database backup in backend/backups/'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            choices=['automatic', 'manual'],
            default='manual',
        )
        parser.add_argument('--user-id', type=int, default=None)

    def handle(self, *args, **options):
        backup_dir = Path(settings.BACKUP_DIR)
        backup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        initiated_by_id = options.get('user_id')

        record = BackupRecord.objects.create(
            backup_type=options['type'],
            status=BackupRecord.Status.PENDING,
            initiated_by_id=initiated_by_id,
        )

        try:
            db = settings.DATABASES['default']
            engine = db['ENGINE']

            if 'mysql' in engine:
                outfile = backup_dir / f'mysql_{timestamp}.sql.gz'
                cmd = [
                    'mysqldump',
                    f"--host={db.get('HOST', '127.0.0.1')}",
                    f"--port={db.get('PORT', '3306')}",
                    f"--user={db['USER']}",
                    f"--password={db['PASSWORD']}",
                    '--single-transaction',
                    '--routines',
                    db['NAME'],
                ]
                import gzip
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr.decode() or 'mysqldump failed')
                with open(outfile, 'wb') as f:
                    f.write(gzip.compress(proc.stdout))
                path = str(outfile)
            elif 'sqlite' in engine:
                src = Path(db['NAME'])
                outfile = backup_dir / f'sqlite_{timestamp}.sqlite3'
                shutil.copy2(src, outfile)
                path = str(outfile)
            else:
                outfile = backup_dir / f'json_{timestamp}.json'
                with open(outfile, 'w', encoding='utf-8') as f:
                    call_command('dumpdata', '--natural-foreign', '--natural-primary', stdout=f)
                path = str(outfile)

            size = Path(path).stat().st_size
            record.file_path = path
            record.file_size_bytes = size
            record.status = BackupRecord.Status.COMPLETED
            record.completed_at = timezone.now()
            record.save()
            self.stdout.write(self.style.SUCCESS(f'Backup saved: {path} ({size} bytes)'))
        except Exception as exc:
            record.status = BackupRecord.Status.FAILED
            record.notes = str(exc)
            record.save()
            self.stderr.write(self.style.ERROR(str(exc)))
            raise
