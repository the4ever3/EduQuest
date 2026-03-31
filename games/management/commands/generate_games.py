from django.core.management.base import BaseCommand

from games.data_generator import generate_games_dataset


class Command(BaseCommand):
    help = 'Generate large game dataset for all subjects and game types.'

    def add_arguments(self, parser):
        parser.add_argument('--per-subject', type=int, default=300, help='How many game records per subject.')
        parser.add_argument(
            '--force',
            action='store_true',
            help='Delete existing subject games before generating.',
        )

    def handle(self, *args, **options):
        per_subject = options['per_subject']
        force = options['force']
        stats = generate_games_dataset(per_subject=per_subject, force=force)
        for subject_name, data in stats.items():
            self.stdout.write(
                self.style.SUCCESS(
                    f'{subject_name}: existing={data["existing"]}, created={data["created"]}'
                )
            )
        self.stdout.write(self.style.SUCCESS('Game dataset generation finished.'))
