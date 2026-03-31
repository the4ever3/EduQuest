from django.test import TestCase

from adventure.models import AdventureMap, AdventureNode, MathQuestion
from adventure.services.progress import (
    apply_runner_result,
    evaluate_runner_events,
    get_or_create_progress,
    is_node_unlocked,
)
from users.models import User


class AdventureProgressTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='adventure_user',
            email='adventure@example.com',
            password='StrongPass123',
        )
        self.map = AdventureMap.objects.create(
            name='Test Adventure',
            description='Test map',
            total_nodes=2,
        )
        self.node1 = AdventureNode.objects.create(
            map=self.map,
            node_number=1,
            topic=AdventureNode.Topic.ADDITION,
            difficulty=AdventureNode.Difficulty.EASY,
            pass_score=20,
        )
        self.node2 = AdventureNode.objects.create(
            map=self.map,
            node_number=2,
            topic=AdventureNode.Topic.SUBTRACTION,
            difficulty=AdventureNode.Difficulty.EASY,
            pass_score=20,
        )

    def test_node_unlock_progression(self):
        progress = get_or_create_progress(self.user, self.map)
        self.assertTrue(is_node_unlocked(progress, self.node1))
        self.assertFalse(is_node_unlocked(progress, self.node2))

        apply_runner_result(
            self.user,
            self.node1,
            {
                'events': [],
                'score': 40,
                'correct_count': 4,
                'total_questions': 4,
                'xp_earned': 40,
                'token_earned': 12,
                'combo_hits': 0,
            },
        )
        progress.refresh_from_db()
        self.assertIn(1, progress.completed_nodes)
        self.assertTrue(is_node_unlocked(progress, self.node2))

    def test_combo_bonus_awarded_every_five_correct(self):
        question = MathQuestion.objects.create(
            topic=self.node1.topic,
            question_text='2 + 3 = ?',
            correct_answer='5',
            wrong_answer1='4',
            wrong_answer2='6',
            difficulty=AdventureNode.Difficulty.EASY,
        )
        events = [{'question_id': question.id, 'selected_answer': '5'} for _ in range(5)]
        data = evaluate_runner_events(self.node1, events)
        self.assertEqual(data['correct_count'], 5)
        self.assertEqual(data['score'], 50)
        self.assertEqual(data['xp_earned'], 70)  # 50 + 20 combo bonus
        self.assertEqual(data['token_earned'], 15)
