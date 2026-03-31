import json
import random
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from courses.services import has_level_access
from games.models import DailyChallenge, Game, GameAttempt, UserDailyChallenge, UserGameAccess, UserGameProgress
from rewards.models import RewardTransaction
from users.models import User
from users.services import grant_progress, spend_tokens


XP_BALANCE = {
    Game.GameCode.QUIZ_CHALLENGE: 10,
    Game.GameCode.DRAG_DROP_CODE: 15,
    Game.GameCode.SPEED_MATH: 10,
    Game.GameCode.WORD_BUILDER: 12,
    Game.GameCode.MEMORY_MATCH: 12,
    Game.GameCode.TRUE_FALSE: 10,
    Game.GameCode.CODE_FIX_GAME: 15,
    Game.GameCode.ALGORITHM_ORDER: 18,
    Game.GameCode.IMAGE_GUESS: 10,
    Game.GameCode.SENTENCE_BUILDER: 12,
    Game.GameCode.PUZZLE_CHALLENGE: 20,
    Game.GameCode.BOSS_LEVEL_CHALLENGE: 50,
}


def can_play_game(user: User, game: Game) -> bool:
    if not game.is_active:
        return False
    if user.level < game.min_level_required:
        return False
    if not has_level_access(user, game.level):
        return False
    if game.token_unlock_cost > 0:
        return UserGameAccess.objects.filter(user=user, game=game).exists()
    return True


def unlock_game_with_tokens(user: User, game: Game) -> bool:
    if game.token_unlock_cost <= 0:
        return True
    if UserGameAccess.objects.filter(user=user, game=game).exists():
        return True
    if not spend_tokens(user, game.token_unlock_cost):
        return False
    UserGameAccess.objects.create(user=user, game=game)
    RewardTransaction.objects.create(
        user=user,
        source=f'Game unlock: {game.name}',
        token_change=-game.token_unlock_cost,
        xp_change=0,
    )
    return True


def get_daily_challenge() -> DailyChallenge | None:
    today = timezone.localdate()
    daily = DailyChallenge.objects.filter(challenge_date=today).select_related('game').first()
    if daily:
        return daily
    game_ids = list(Game.objects.filter(is_active=True).values_list('id', flat=True))
    if not game_ids:
        return None
    game = Game.objects.get(pk=random.choice(game_ids))
    return DailyChallenge.objects.create(challenge_date=today, game=game, bonus_xp=30, bonus_token=10)


def _normalize_text(value: Any) -> str:
    return str(value).strip().lower()


def _parse_json_answer(raw: str, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return fallback


def _normalize_submission_payload(submitted_answer: Any) -> Any:
    if isinstance(submitted_answer, (dict, list)):
        return submitted_answer
    return {'answer': str(submitted_answer).strip()}


def _evaluate_session_submission(game: Game, submitted_answer: Any) -> dict[str, Any] | None:
    if not isinstance(submitted_answer, dict) or submitted_answer.get('mode') != 'session':
        return None

    raw_responses = submitted_answer.get('responses') or []
    normalized_responses = []
    question_ids = []

    for item in raw_responses[:24]:
        try:
            question_id = int(item.get('game_id'))
        except (TypeError, ValueError):
            continue
        answer = str(item.get('answer', '')).strip()
        if not answer:
            continue
        try:
            timer_ms = max(1000, int(item.get('timer_ms') or 0))
        except (TypeError, ValueError):
            timer_ms = 10000
        try:
            remaining_ms = max(0, int(item.get('remaining_ms') or 0))
        except (TypeError, ValueError):
            remaining_ms = 0
        normalized_responses.append(
            {
                'game_id': question_id,
                'answer': answer,
                'timer_ms': timer_ms,
                'remaining_ms': remaining_ms,
                'phase': str(item.get('phase', '')).strip(),
            }
        )
        question_ids.append(question_id)

    if not question_ids:
        return {
            'score': 0,
            'is_success': False,
            'normalized_submission': {
                'mode': 'session',
                'responses': [],
                'summary': {
                    'total_questions': 0,
                    'correct_count': 0,
                    'accuracy': 0,
                    'best_combo': 0,
                    'combo_hits': 0,
                    'quick_hits': 0,
                    'score_bonus': 0,
                },
            },
        }

    question_map = {
        item.id: item
        for item in Game.objects.filter(
            id__in=question_ids,
            game_type=game.game_type,
            subject=game.subject,
            is_active=True,
        )
    }

    processed_responses = []
    correct_count = 0
    combo_hits = 0
    quick_hits = 0
    streak = 0
    best_combo = 0

    for response in normalized_responses:
        prompt = question_map.get(response['game_id'])
        if not prompt:
            continue
        is_correct = _normalize_text(response['answer']) == _normalize_text(prompt.correct_answer)
        was_quick = response['remaining_ms'] >= int(response['timer_ms'] * 0.45)
        processed = {
            'game_id': prompt.id,
            'question': (prompt.question_data or {}).get('question') or prompt.name,
            'answer': response['answer'],
            'phase': response['phase'],
            'timer_ms': response['timer_ms'],
            'remaining_ms': response['remaining_ms'],
            'is_correct': is_correct,
            'was_quick': was_quick and is_correct,
        }
        processed_responses.append(processed)

        if is_correct:
            correct_count += 1
            streak += 1
            best_combo = max(best_combo, streak)
            if streak % 5 == 0:
                combo_hits += 1
            if was_quick:
                quick_hits += 1
        else:
            streak = 0

    total_questions = len(processed_responses)
    if total_questions <= 0:
        return {
            'score': 0,
            'is_success': False,
            'normalized_submission': {
                'mode': 'session',
                'responses': [],
                'summary': {
                    'total_questions': 0,
                    'correct_count': 0,
                    'accuracy': 0,
                    'best_combo': 0,
                    'combo_hits': 0,
                    'quick_hits': 0,
                    'score_bonus': 0,
                },
            },
        }

    accuracy = int(round((correct_count / total_questions) * 100))
    score_bonus = min(15, combo_hits * 4 + quick_hits)
    final_score = min(100, accuracy + score_bonus)
    is_success = final_score >= 70 or correct_count == total_questions

    return {
        'score': final_score,
        'is_success': is_success,
        'normalized_submission': {
            'mode': 'session',
            'responses': processed_responses,
            'summary': {
                'total_questions': total_questions,
                'correct_count': correct_count,
                'accuracy': accuracy,
                'best_combo': best_combo,
                'combo_hits': combo_hits,
                'quick_hits': quick_hits,
                'score_bonus': score_bonus,
                'final_score': final_score,
            },
        },
    }


def evaluate_game_submission(game: Game, submitted_answer: Any) -> dict[str, Any]:
    session_result = _evaluate_session_submission(game, submitted_answer)
    if session_result is not None:
        return session_result

    expected_text = _normalize_text(game.correct_answer)
    game_type = game.game_type
    question_data = game.question_data or {}

    if game_type in {
        Game.GameCode.QUIZ_CHALLENGE,
        Game.GameCode.WORD_BUILDER,
        Game.GameCode.IMAGE_GUESS,
        Game.GameCode.CODE_FIX_GAME,
        Game.GameCode.PUZZLE_CHALLENGE,
        Game.GameCode.SPEED_MATH,
    }:
        success = _normalize_text(submitted_answer) == expected_text
        return {
            'score': 100 if success else 0,
            'is_success': success,
            'normalized_submission': _normalize_submission_payload(submitted_answer),
        }

    if game_type == Game.GameCode.TRUE_FALSE:
        success = _normalize_text(submitted_answer) in {expected_text, str(expected_text == 'true').lower()}
        return {
            'score': 100 if success else 0,
            'is_success': success,
            'normalized_submission': _normalize_submission_payload(submitted_answer),
        }

    if game_type in {
        Game.GameCode.DRAG_DROP_CODE,
        Game.GameCode.ALGORITHM_ORDER,
        Game.GameCode.SENTENCE_BUILDER,
    }:
        expected_order = _parse_json_answer(game.correct_answer, [])
        submitted_order = submitted_answer if isinstance(submitted_answer, list) else []
        if not expected_order:
            return {
                'score': 0,
                'is_success': False,
                'normalized_submission': _normalize_submission_payload(submitted_answer),
            }
        correct_positions = sum(
            1 for index, step in enumerate(expected_order) if index < len(submitted_order) and submitted_order[index] == step
        )
        score = int((correct_positions / len(expected_order)) * 100)
        return {
            'score': score,
            'is_success': score == 100,
            'normalized_submission': _normalize_submission_payload(submitted_answer),
        }

    if game_type == Game.GameCode.MEMORY_MATCH:
        pairs = question_data.get('pairs', [])
        total_pairs = max(1, len(pairs))
        matched_count = 0
        if isinstance(submitted_answer, dict):
            matched_count = int(submitted_answer.get('matched_count', 0))
        score = min(100, int((matched_count / total_pairs) * 100))
        return {
            'score': score,
            'is_success': score == 100,
            'normalized_submission': _normalize_submission_payload(submitted_answer),
        }

    if game_type == Game.GameCode.BOSS_LEVEL_CHALLENGE:
        expected_answers = question_data.get('answers') or _parse_json_answer(game.correct_answer, [])
        submitted_answers = submitted_answer if isinstance(submitted_answer, list) else []
        total = max(1, len(expected_answers))
        correct = sum(
            1
            for idx, expected in enumerate(expected_answers)
            if idx < len(submitted_answers) and _normalize_text(submitted_answers[idx]) == _normalize_text(expected)
        )
        score = int((correct / total) * 100)
        return {
            'score': score,
            'is_success': score >= 70,
            'normalized_submission': _normalize_submission_payload(submitted_answer),
        }

    success = _normalize_text(submitted_answer) == expected_text
    return {
        'score': 100 if success else 0,
        'is_success': success,
        'normalized_submission': _normalize_submission_payload(submitted_answer),
    }


def _base_rewards(game: Game) -> tuple[int, int]:
    xp = game.xp_reward or XP_BALANCE.get(game.game_type, 10)
    token = game.token_reward or max(1, xp // 5)
    return xp, token


def _compute_rewards(game: Game, score: int, is_success: bool) -> tuple[int, int]:
    base_xp, base_token = _base_rewards(game)
    ratio = score / 100
    xp_earned = int(base_xp * ratio)
    token_earned = int(base_token * ratio)
    if is_success and game.game_type == Game.GameCode.BOSS_LEVEL_CHALLENGE:
        xp_earned = max(xp_earned, 50)
    return xp_earned, token_earned


def _update_progress(user: User, game: Game, score: int, completed: bool) -> UserGameProgress:
    progress, _ = UserGameProgress.objects.get_or_create(
        user=user,
        game=game,
        defaults={'score': score, 'completed': completed, 'attempts': 0, 'best_score': score},
    )
    progress.attempts = F('attempts') + 1
    progress.score = score
    if completed:
        progress.completed = True
    if score > progress.best_score:
        progress.best_score = score
    progress.save()
    progress.refresh_from_db()
    return progress


def _apply_daily_challenge_bonus(user: User, game: Game, is_success: bool) -> tuple[int, int]:
    if not is_success:
        return 0, 0
    daily = DailyChallenge.objects.filter(challenge_date=timezone.localdate(), game=game).first()
    if not daily:
        return 0, 0
    record, _ = UserDailyChallenge.objects.get_or_create(user=user, daily_challenge=daily)
    if record.bonus_awarded:
        return 0, 0
    record.completed = True
    record.completed_at = timezone.now()
    record.bonus_awarded = True
    record.save(update_fields=['completed', 'completed_at', 'bonus_awarded'])
    return daily.bonus_xp, daily.bonus_token


def register_attempt_and_rewards(user: User, game: Game, submitted_answer: Any) -> GameAttempt:
    evaluation = evaluate_game_submission(game, submitted_answer)
    score = evaluation['score']
    is_success = evaluation['is_success']
    xp_earned, token_earned = _compute_rewards(game, score, is_success)
    daily_xp, daily_token = _apply_daily_challenge_bonus(user, game, is_success)
    total_xp = xp_earned + daily_xp
    total_token = token_earned + daily_token

    with transaction.atomic():
        attempt = GameAttempt.objects.create(
            user=user,
            game=game,
            submitted_answer=evaluation['normalized_submission'],
            score=score,
            xp_earned=total_xp,
            token_earned=total_token,
            is_success=is_success,
        )
        grant_progress(user, xp_gain=total_xp, token_gain=total_token)
        _update_progress(user, game, score=score, completed=is_success)
        RewardTransaction.objects.create(
            user=user,
            source=f'Game attempt: {game.get_game_type_display()}',
            token_change=total_token,
            xp_change=total_xp,
        )
        return attempt


def weekly_xp_range() -> tuple:
    now = timezone.now()
    return now - timedelta(days=7), now
