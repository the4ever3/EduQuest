from django.db.models.signals import post_migrate
from django.dispatch import receiver

from games.data_generator import generate_games_dataset


@receiver(post_migrate)
def bootstrap_games_after_migrate(sender, app_config, **kwargs):
    if app_config.label != 'shop':
        return
    generate_games_dataset(per_subject=300, force=False)
