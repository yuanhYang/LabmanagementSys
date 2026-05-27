from django.core.management.base import BaseCommand
from django.db import transaction

from user_management.auth_utils import build_default_password
from user_management.models import User


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='only show counts, do not update')
        parser.add_argument('--min-length', type=int, default=6)

    @transaction.atomic
    def handle(self, *args, **options):
        dry_run = options['dry_run']
        min_length = int(options['min_length'] or 6)

        updated = 0
        scanned = 0

        qs = User.objects.all().only('id', 'user_id', 'username', 'password')

        for user in qs.iterator():
            scanned += 1
            identifier = (user.user_id or '').strip()
            if not identifier or len(identifier) >= min_length:
                continue

            if not user.check_password(identifier):
                continue

            new_password = build_default_password(identifier, min_length=min_length)
            if new_password == identifier:
                continue

            if not dry_run:
                user.set_password(new_password)
                user.save(update_fields=['password'])
            updated += 1

        self.stdout.write(f'scanned={scanned} updated={updated} dry_run={dry_run}')
