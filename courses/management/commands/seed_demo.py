from django.core.management.base import BaseCommand

from games.data_generator import generate_games_dataset


class Command(BaseCommand):
    help = 'Seed full EduQuest demo data (subjects, levels, game types, games, shop items, achievements).'

    def add_arguments(self, parser):
        parser.add_argument('--per-subject', type=int, default=300)
        parser.add_argument('--force', action='store_true')

    def handle(self, *args, **options):
        stats = generate_games_dataset(per_subject=options['per_subject'], force=options['force'])
        for subject_name, data in stats.items():
            self.stdout.write(
                self.style.SUCCESS(f'{subject_name}: existing={data["existing"]}, created={data["created"]}')
            )
        self.stdout.write(self.style.SUCCESS('EduQuest seed completed.'))
