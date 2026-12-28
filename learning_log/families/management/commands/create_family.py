from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from families.models import Family, Membership


class Command(BaseCommand):
    help = 'Create a family and optionally assign its first administrator.'

    def add_arguments(self, parser):
        parser.add_argument('name', help='Name of the family')
        parser.add_argument(
            '--user',
            help='Username of an existing user to assign as administrator',
        )

    def handle(self, *args, **options):
        name = options['name']
        if Family.objects.filter(name=name).exists():
            raise CommandError(f'A family named "{name}" already exists.')

        username = options['user']
        with transaction.atomic():
            family = Family.objects.create(name=name)
            if username:
                user_model = get_user_model()
                try:
                    user = user_model.objects.get(username=username)
                except user_model.DoesNotExist as error:
                    raise CommandError(
                        f'User "{username}" does not exist.'
                    ) from error
                Membership.objects.create(
                    family=family, user=user, role=Membership.Role.ADMIN
                )

        self.stdout.write(self.style.SUCCESS(f'Family "{name}" created.'))
        self.stdout.write(f'Invite code: {family.invite_code}')
