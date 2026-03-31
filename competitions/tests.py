from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from competitions.models import Competition, CompetitionAttempt, CompetitionQuestion, CompetitionRegistration
from competitions.services import (
    publish_competition_results,
    register_user_for_competition,
    submit_competition_attempt,
)
from courses.models import Subject
from rewards.models import RewardTransaction
from users.models import User


class CompetitionServiceTests(TestCase):
    def setUp(self):
        self.subject, _ = Subject.objects.get_or_create(
            name='Python',
            defaults={
                'description': 'Python basics',
                'icon': 'bi bi-code',
            },
        )
        self.user = User.objects.create_user(
            username='player1',
            email='player1@example.com',
            password='StrongPass123',
            token=100,
        )

    def _create_competition(self, start_at):
        return Competition.objects.create(
            title='Weekly Python Cup',
            subject=self.subject,
            description='Test competition',
            registration_token_cost=20,
            prize_token_pool=300,
            start_at=start_at,
            duration_minutes=60,
            is_active=True,
        )

    def test_registration_charges_tokens_only_once(self):
        competition = self._create_competition(timezone.now() + timedelta(hours=2))
        success, _ = register_user_for_competition(self.user, competition)
        self.assertTrue(success)
        success, message = register_user_for_competition(self.user, competition)
        self.assertTrue(success)
        self.assertEqual(message, 'msg_competition_already_registered')

        self.user.refresh_from_db()
        self.assertEqual(self.user.token, 80)
        self.assertEqual(CompetitionRegistration.objects.filter(user=self.user, competition=competition).count(), 1)
        self.assertEqual(
            RewardTransaction.objects.filter(user=self.user, source__icontains='Competition registration').count(),
            1,
        )

    def test_registration_closed_after_start(self):
        competition = self._create_competition(timezone.now() - timedelta(minutes=5))
        success, message = register_user_for_competition(self.user, competition)
        self.assertFalse(success)
        self.assertEqual(message, 'msg_competition_registration_closed')

    def test_submit_after_deadline_auto_closes_attempt(self):
        competition = self._create_competition(timezone.now() - timedelta(hours=2))
        question = CompetitionQuestion.objects.create(
            competition=competition,
            order=1,
            question='Python list syntax?',
            option1='[]',
            option2='{}',
            option3='()',
            option4='<>',
            correct_answer=1,
            points=5,
        )
        CompetitionRegistration.objects.create(competition=competition, user=self.user, token_paid=20)
        attempt = CompetitionAttempt.objects.create(
            competition=competition,
            user=self.user,
            started_at=timezone.now() - timedelta(minutes=70),
            answers={str(question.id): 1},
        )

        updated_attempt, message = submit_competition_attempt(
            self.user,
            competition,
            {str(question.id): 2},  # This late answer must be ignored.
        )
        self.assertEqual(updated_attempt.id, attempt.id)
        self.assertEqual(message, 'msg_competition_time_over')
        updated_attempt.refresh_from_db()
        self.assertTrue(updated_attempt.is_submitted)
        self.assertEqual(updated_attempt.score, 5)
        self.assertEqual(updated_attempt.correct_count, 1)

    def test_publish_results_distributes_top3_prizes(self):
        competition = self._create_competition(timezone.now() - timedelta(days=2))
        competition.prize_token_pool = 300
        competition.save(update_fields=['prize_token_pool'])

        users = [
            User.objects.create_user(username=f'u{i}', email=f'u{i}@example.com', password='StrongPass123', token=0)
            for i in range(1, 5)
        ]

        CompetitionAttempt.objects.create(
            competition=competition,
            user=users[0],
            score=10,
            correct_count=10,
            total_questions=10,
            is_submitted=True,
            submitted_at=timezone.now() - timedelta(days=1, minutes=5),
        )
        CompetitionAttempt.objects.create(
            competition=competition,
            user=users[1],
            score=8,
            correct_count=8,
            total_questions=10,
            is_submitted=True,
            submitted_at=timezone.now() - timedelta(days=1, minutes=4),
        )
        CompetitionAttempt.objects.create(
            competition=competition,
            user=users[2],
            score=6,
            correct_count=6,
            total_questions=10,
            is_submitted=True,
            submitted_at=timezone.now() - timedelta(days=1, minutes=3),
        )
        CompetitionAttempt.objects.create(
            competition=competition,
            user=users[3],
            score=4,
            correct_count=4,
            total_questions=10,
            is_submitted=True,
            submitted_at=timezone.now() - timedelta(days=1, minutes=2),
        )

        self.assertTrue(publish_competition_results(competition, force=True))

        rewards = list(
            competition.results.order_by('position').values_list('position', 'token_reward')
        )
        self.assertEqual(rewards, [(1, 150), (2, 90), (3, 60), (4, 0)])

        for expected, user in zip([150, 90, 60, 0], users):
            user.refresh_from_db()
            self.assertEqual(user.token, expected)

        self.assertEqual(
            RewardTransaction.objects.filter(source__icontains='Competition reward').count(),
            3,
        )
