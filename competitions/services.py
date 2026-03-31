from django.db import transaction
from django.utils import timezone

from competitions.models import (
    Competition,
    CompetitionAttempt,
    CompetitionRegistration,
    CompetitionResult,
)
from rewards.models import RewardTransaction
from users.models import User
from users.services import spend_tokens


def register_user_for_competition(user: User, competition: Competition):
    if not competition.is_registration_open():
        return False, 'msg_competition_registration_closed'

    with transaction.atomic():
        exists = CompetitionRegistration.objects.select_for_update().filter(
            competition=competition,
            user=user,
        ).first()
        if exists:
            return True, 'msg_competition_already_registered'

        if not spend_tokens(user, competition.registration_token_cost):
            return False, 'msg_not_enough_tokens'

        CompetitionRegistration.objects.create(
            competition=competition,
            user=user,
            token_paid=competition.registration_token_cost,
        )
        RewardTransaction.objects.create(
            user=user,
            source=f'Competition registration: {competition.title}',
            token_change=-competition.registration_token_cost,
            xp_change=0,
        )
        return True, 'msg_competition_registration_success'


def get_or_start_attempt(user: User, competition: Competition):
    attempt, created = CompetitionAttempt.objects.get_or_create(
        competition=competition,
        user=user,
        defaults={'started_at': timezone.now()},
    )
    if created:
        return attempt, True
    return attempt, False


def _normalize_answers(raw_answers: dict):
    normalized = {}
    for key, value in raw_answers.items():
        try:
            question_id = int(key)
            answer_value = int(value)
        except (TypeError, ValueError):
            continue
        normalized[str(question_id)] = answer_value
    return normalized


def evaluate_competition_answers(competition: Competition, submitted_answers: dict):
    questions = list(competition.questions.all())
    normalized = _normalize_answers(submitted_answers)
    score = 0
    correct_count = 0
    for question in questions:
        selected = normalized.get(str(question.id))
        if selected == question.correct_answer:
            correct_count += 1
            score += question.points
    return {
        'answers': normalized,
        'score': score,
        'correct_count': correct_count,
        'total_questions': len(questions),
    }


def submit_competition_attempt(user: User, competition: Competition, submitted_answers: dict):
    attempt = CompetitionAttempt.objects.filter(competition=competition, user=user).first()
    if not attempt:
        return None, 'msg_competition_not_started'
    if attempt.is_submitted:
        return attempt, 'msg_competition_attempt_already_submitted'
    if timezone.now() >= attempt.get_deadline():
        stats = evaluate_competition_answers(competition, attempt.answers or {})
        attempt.answers = stats['answers']
        attempt.score = stats['score']
        attempt.correct_count = stats['correct_count']
        attempt.total_questions = stats['total_questions']
        attempt.submitted_at = timezone.now()
        attempt.is_submitted = True
        attempt.save(
            update_fields=[
                'answers',
                'score',
                'correct_count',
                'total_questions',
                'submitted_at',
                'is_submitted',
            ]
        )
        return attempt, 'msg_competition_time_over'

    stats = evaluate_competition_answers(competition, submitted_answers)
    attempt.answers = stats['answers']
    attempt.score = stats['score']
    attempt.correct_count = stats['correct_count']
    attempt.total_questions = stats['total_questions']
    attempt.submitted_at = timezone.now()
    attempt.is_submitted = True
    attempt.save(
        update_fields=[
            'answers',
            'score',
            'correct_count',
            'total_questions',
            'submitted_at',
            'is_submitted',
        ]
    )
    return attempt, 'msg_competition_submit_success'


def _prize_split(pool: int):
    if pool <= 0:
        return [0, 0, 0]
    first = pool * 50 // 100
    second = pool * 30 // 100
    third = pool - first - second
    return [first, second, third]


@transaction.atomic
def publish_competition_results(competition: Competition, force: bool = False):
    if not competition.has_ended():
        return False
    if not force and not competition.can_publish_results():
        return False

    attempts = list(
        CompetitionAttempt.objects.filter(competition=competition, is_submitted=True)
        .select_related('user')
        .order_by('-score', '-correct_count', 'submitted_at', 'started_at')
    )
    if not attempts:
        competition.results_published = True
        competition.results_published_at = timezone.now()
        competition.save(update_fields=['results_published', 'results_published_at'])
        return True

    CompetitionResult.objects.filter(competition=competition).delete()
    prize = _prize_split(competition.prize_token_pool)

    for index, attempt in enumerate(attempts, start=1):
        token_reward = prize[index - 1] if index <= 3 else 0
        CompetitionResult.objects.create(
            competition=competition,
            user=attempt.user,
            position=index,
            score=attempt.score,
            correct_count=attempt.correct_count,
            total_questions=attempt.total_questions,
            token_reward=token_reward,
        )

        if token_reward > 0 and not competition.prizes_distributed:
            locked_user = User.objects.select_for_update().get(pk=attempt.user_id)
            locked_user.token += token_reward
            locked_user.save(update_fields=['token'])
            RewardTransaction.objects.create(
                user=locked_user,
                source=f'Competition reward: {competition.title} (#{index})',
                token_change=token_reward,
                xp_change=0,
            )

    competition.results_published = True
    competition.results_published_at = timezone.now()
    if not competition.prizes_distributed:
        competition.prizes_distributed = True
    competition.save(update_fields=['results_published', 'results_published_at', 'prizes_distributed'])
    return True


def publish_due_competition_results():
    now = timezone.now()
    due_competitions = Competition.objects.filter(
        is_active=True,
        results_published=False,
        end_at__lt=now,
    )
    count = 0
    for competition in due_competitions:
        if competition.can_publish_results(now=now):
            if publish_competition_results(competition):
                count += 1
    return count
