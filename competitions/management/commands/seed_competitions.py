from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from competitions.models import Competition, CompetitionQuestion
from courses.models import Subject


def _python_questions():
    return [
        ('Python list syntax qaysi?', '[]', '{}', '()', '<>', 1),
        ('for sikli kalit sozi?', 'for', 'loop', 'iterate', 'repeat', 1),
        ('Dictionary key-value saqlaydi?', 'Ha', "Yo'q", 'Faqat list', 'Faqat tuple', 1),
        ('Function yaratish uchun nima ishlatiladi?', 'def', 'func', 'lambda', 'return', 1),
        ('len([1,2,3]) natija?', '3', '2', '1', '4', 1),
        ('Import qilish uchun?', 'import', 'include', 'require', 'using', 1),
    ]


def _math_questions():
    return [
        ('12 + 8 = ?', '20', '18', '22', '16', 1),
        ('9 * 7 = ?', '63', '72', '56', '49', 1),
        ('36 / 6 = ?', '6', '7', '8', '5', 1),
        ('2x + 4 = 10, x = ?', '3', '2', '4', '1', 1),
        ('1/2 + 1/4 = ?', '3/4', '2/4', '1', '1/4', 1),
        ('sqrt(81) = ?', '9', '8', '7', '6', 1),
    ]


def _english_questions():
    return [
        ('Synonym of "fast"?', 'rapid', 'slow', 'late', 'weak', 1),
        ('Antonym of "cold"?', 'hot', 'cool', 'freeze', 'ice', 1),
        ('Plural form of "child"?', 'children', 'childs', 'childes', 'childrens', 1),
        ('"Happy" sozi qaysi turkum?', 'Adjective', 'Verb', 'Noun', 'Adverb', 1),
        ('Correct sentence qaysi?', 'She goes to school.', 'She go to school.', 'She going school.', 'She gone school.', 1),
        ('Synonym of "small"?', 'tiny', 'huge', 'long', 'wide', 1),
    ]


QUESTION_BANK = {
    'python': _python_questions,
    'math': _math_questions,
    'english': _english_questions,
}


def _subject_key(name: str):
    lowered = name.lower()
    if 'python' in lowered:
        return 'python'
    if 'math' in lowered or 'matemat' in lowered:
        return 'math'
    return 'english'


class Command(BaseCommand):
    help = 'Create sample competitions and sample questions for each subject.'

    def handle(self, *args, **options):
        subjects = Subject.objects.all()
        if not subjects.exists():
            self.stdout.write(self.style.WARNING('Subjects not found. Run seed_demo first.'))
            return

        tomorrow = timezone.localdate() + timedelta(days=1)
        start_dt = timezone.make_aware(datetime.combine(tomorrow, time(hour=18, minute=0)))

        for subject in subjects:
            competition, _ = Competition.objects.get_or_create(
                subject=subject,
                title=f'{subject.name} Weekly Tournament',
                defaults={
                    'description': f'{subject.name} bo`yicha haftalik musobaqa.',
                    'registration_token_cost': 20,
                    'prize_token_pool': 300,
                    'start_at': start_dt,
                    'duration_minutes': 60,
                    'is_active': True,
                },
            )

            if competition.questions.exists():
                self.stdout.write(self.style.WARNING(f'Questions already exist for: {competition.title}'))
                continue

            rows = QUESTION_BANK[_subject_key(subject.name)]()
            for index, row in enumerate(rows, start=1):
                question, o1, o2, o3, o4, correct = row
                CompetitionQuestion.objects.create(
                    competition=competition,
                    order=index,
                    question=question,
                    option1=o1,
                    option2=o2,
                    option3=o3,
                    option4=o4,
                    correct_answer=correct,
                    points=1,
                )

            self.stdout.write(self.style.SUCCESS(f'Competition seeded: {competition.title} ({len(rows)} questions)'))
