import random
from fractions import Fraction

from django.core.management.base import BaseCommand

from adventure.models import AdventureMap, AdventureNode, MathQuestion


TOPICS = [
    AdventureNode.Topic.ADDITION,
    AdventureNode.Topic.SUBTRACTION,
    AdventureNode.Topic.MULTIPLICATION,
    AdventureNode.Topic.DIVISION,
    AdventureNode.Topic.FRACTIONS,
    AdventureNode.Topic.BASIC_ALGEBRA,
]


def _difficulty_ranges(difficulty: str) -> tuple[int, int]:
    if difficulty == AdventureNode.Difficulty.EASY:
        return 1, 20
    if difficulty == AdventureNode.Difficulty.MEDIUM:
        return 10, 60
    return 30, 120


def _addition_question(difficulty: str):
    low, high = _difficulty_ranges(difficulty)
    a = random.randint(low, high)
    b = random.randint(low, high)
    correct = a + b
    return (
        f'{a} + {b} = ?',
        str(correct),
        str(correct + random.randint(1, 4)),
        str(max(0, correct - random.randint(1, 4))),
    )


def _subtraction_question(difficulty: str):
    low, high = _difficulty_ranges(difficulty)
    a = random.randint(low, high)
    b = random.randint(low, high)
    if b > a:
        a, b = b, a
    correct = a - b
    return (
        f'{a} - {b} = ?',
        str(correct),
        str(correct + random.randint(1, 5)),
        str(max(0, correct - random.randint(1, 5))),
    )


def _multiplication_question(difficulty: str):
    if difficulty == AdventureNode.Difficulty.EASY:
        a = random.randint(2, 12)
        b = random.randint(2, 10)
    elif difficulty == AdventureNode.Difficulty.MEDIUM:
        a = random.randint(6, 20)
        b = random.randint(4, 14)
    else:
        a = random.randint(10, 30)
        b = random.randint(8, 20)
    correct = a * b
    return (
        f'{a} x {b} = ?',
        str(correct),
        str(correct + random.randint(2, 11)),
        str(max(0, correct - random.randint(2, 11))),
    )


def _division_question(difficulty: str):
    if difficulty == AdventureNode.Difficulty.EASY:
        divisor = random.randint(2, 10)
        quotient = random.randint(2, 12)
    elif difficulty == AdventureNode.Difficulty.MEDIUM:
        divisor = random.randint(3, 12)
        quotient = random.randint(5, 20)
    else:
        divisor = random.randint(4, 20)
        quotient = random.randint(6, 25)
    dividend = divisor * quotient
    correct = quotient
    return (
        f'{dividend} / {divisor} = ?',
        str(correct),
        str(correct + random.randint(1, 4)),
        str(max(1, correct - random.randint(1, 4))),
    )


def _fractions_question(difficulty: str):
    if difficulty == AdventureNode.Difficulty.EASY:
        denominator = random.choice([2, 3, 4, 5, 6])
        a = Fraction(random.randint(1, denominator - 1), denominator)
        b = Fraction(random.randint(1, denominator - 1), denominator)
        op = random.choice(['+', '-'])
        if op == '-':
            if a < b:
                a, b = b, a
            result = a - b
        else:
            result = a + b
        text = f'{a} {op} {b} = ?'
    elif difficulty == AdventureNode.Difficulty.MEDIUM:
        den1 = random.randint(2, 8)
        den2 = random.randint(2, 8)
        a = Fraction(random.randint(1, den1 - 1), den1)
        b = Fraction(random.randint(1, den2 - 1), den2)
        result = a + b
        text = f'{a} + {b} = ?'
    else:
        den1 = random.randint(3, 10)
        den2 = random.randint(3, 10)
        a = Fraction(random.randint(1, den1 - 1), den1)
        b = Fraction(random.randint(1, den2 - 1), den2)
        op = random.choice(['+', '-'])
        if op == '-':
            if a < b:
                a, b = b, a
            result = a - b
        else:
            result = a + b
        text = f'{a} {op} {b} = ?'

    correct = str(result)
    wrong1 = str(result + Fraction(1, max(2, result.denominator if result.denominator > 1 else 2)))
    wrong2 = str(max(Fraction(0, 1), result - Fraction(1, max(2, result.denominator if result.denominator > 1 else 2))))
    return text, correct, wrong1, wrong2


def _algebra_question(difficulty: str):
    if difficulty == AdventureNode.Difficulty.EASY:
        x = random.randint(1, 10)
        a = random.randint(1, 4)
        b = random.randint(1, 12)
    elif difficulty == AdventureNode.Difficulty.MEDIUM:
        x = random.randint(2, 20)
        a = random.randint(2, 7)
        b = random.randint(3, 20)
    else:
        x = random.randint(3, 30)
        a = random.randint(3, 12)
        b = random.randint(5, 35)
    c = a * x + b
    text = f'{a}x + {b} = {c}. x = ?'
    return text, str(x), str(x + random.randint(1, 4)), str(max(1, x - random.randint(1, 4)))


def _question_builder(topic: str):
    if topic == AdventureNode.Topic.ADDITION:
        return _addition_question
    if topic == AdventureNode.Topic.SUBTRACTION:
        return _subtraction_question
    if topic == AdventureNode.Topic.MULTIPLICATION:
        return _multiplication_question
    if topic == AdventureNode.Topic.DIVISION:
        return _division_question
    if topic == AdventureNode.Topic.FRACTIONS:
        return _fractions_question
    return _algebra_question


def ensure_adventure_map():
    adventure_map, _ = AdventureMap.objects.get_or_create(
        name='Math Adventure Mode',
        defaults={
            'description': 'Progress through math topics and defeat the final boss node.',
            'total_nodes': 6,
        },
    )

    nodes = [
        (1, AdventureNode.Topic.ADDITION, False, 0, AdventureNode.Difficulty.EASY, 80),
        (2, AdventureNode.Topic.SUBTRACTION, False, 120, AdventureNode.Difficulty.EASY, 90),
        (3, AdventureNode.Topic.MULTIPLICATION, False, 260, AdventureNode.Difficulty.MEDIUM, 100),
        (4, AdventureNode.Topic.DIVISION, False, 420, AdventureNode.Difficulty.MEDIUM, 100),
        (5, AdventureNode.Topic.FRACTIONS, False, 600, AdventureNode.Difficulty.HARD, 110),
        (6, AdventureNode.Topic.BASIC_ALGEBRA, True, 800, AdventureNode.Difficulty.HARD, 120),
    ]
    for node_number, topic, is_boss, required_xp, difficulty, pass_score in nodes:
        AdventureNode.objects.update_or_create(
            map=adventure_map,
            node_number=node_number,
            defaults={
                'topic': topic,
                'is_boss': is_boss,
                'required_xp': required_xp,
                'difficulty': difficulty,
                'pass_score': pass_score,
            },
        )
    return adventure_map


class Command(BaseCommand):
    help = 'Generate dataset for Math Runner topics and seed Adventure map nodes.'

    def add_arguments(self, parser):
        parser.add_argument('--per-topic', type=int, default=200)
        parser.add_argument('--force', action='store_true')

    def handle(self, *args, **options):
        per_topic = max(200, options['per_topic'])
        force = options['force']
        ensure_adventure_map()

        total_created = 0
        for topic in TOPICS:
            if force:
                MathQuestion.objects.filter(topic=topic).delete()
            existing = MathQuestion.objects.filter(topic=topic).count()
            missing = max(0, per_topic - existing)
            if missing == 0:
                self.stdout.write(self.style.WARNING(f'{topic}: existing={existing}, created=0'))
                continue

            builder = _question_builder(topic)
            difficulties = [
                AdventureNode.Difficulty.EASY,
                AdventureNode.Difficulty.MEDIUM,
                AdventureNode.Difficulty.HARD,
            ]
            created = 0
            for index in range(missing):
                difficulty = difficulties[index % len(difficulties)]
                question_text, correct, wrong1, wrong2 = builder(difficulty)
                MathQuestion.objects.create(
                    topic=topic,
                    question_text=question_text,
                    correct_answer=correct,
                    wrong_answer1=wrong1,
                    wrong_answer2=wrong2,
                    difficulty=difficulty,
                    xp_reward=10,
                    token_reward=3,
                    is_active=True,
                )
                created += 1

            total_created += created
            self.stdout.write(self.style.SUCCESS(f'{topic}: existing={existing}, created={created}'))

        self.stdout.write(self.style.SUCCESS(f'Adventure question generation finished. Total created={total_created}'))
