import json
import random

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from achievements.services import grant_eligible_achievements
from config.translations import translate_request
from courses.services import has_level_access, issue_subject_certificate_if_eligible
from games.models import Game, GameAttempt, GameType, UserGameProgress
from games.services import can_play_game, get_daily_challenge, register_attempt_and_rewards, unlock_game_with_tokens


GAME_SCRIPT_MAP = {
    Game.GameCode.QUIZ_CHALLENGE: 'js/games/quiz_challenge.js',
    Game.GameCode.DRAG_DROP_CODE: 'js/games/drag_drop_code.js',
    Game.GameCode.SPEED_MATH: 'js/games/speed_math.js',
    Game.GameCode.WORD_BUILDER: 'js/games/word_builder.js',
    Game.GameCode.MEMORY_MATCH: 'js/games/memory_match.js',
    Game.GameCode.TRUE_FALSE: 'js/games/true_false.js',
    Game.GameCode.CODE_FIX_GAME: 'js/games/code_fix_game.js',
    Game.GameCode.ALGORITHM_ORDER: 'js/games/algorithm_order.js',
    Game.GameCode.IMAGE_GUESS: 'js/games/image_guess.js',
    Game.GameCode.SENTENCE_BUILDER: 'js/games/sentence_builder.js',
    Game.GameCode.PUZZLE_CHALLENGE: 'js/games/puzzle_challenge.js',
    Game.GameCode.BOSS_LEVEL_CHALLENGE: 'js/games/boss_level_challenge.js',
}

SESSION_GAME_TYPES = {
    Game.GameCode.QUIZ_CHALLENGE,
    Game.GameCode.SPEED_MATH,
}

SESSION_ROUND_COUNT = {
    Game.GameCode.QUIZ_CHALLENGE: 8,
    Game.GameCode.SPEED_MATH: 10,
}


def _build_game_ui_text(request: HttpRequest) -> dict[str, str]:
    return {
        'start': translate_request(request, 'start'),
        'pause': translate_request(request, 'pause'),
        'resume': translate_request(request, 'resume'),
        'continue': translate_request(request, 'continue'),
        'restart': translate_request(request, 'restart'),
        'summary': translate_request(request, 'summary'),
        'accuracy': translate_request(request, 'accuracy'),
        'best_combo': translate_request(request, 'best_combo'),
        'correct': translate_request(request, 'correct_feedback'),
        'wrong': translate_request(request, 'wrong_feedback'),
        'perfect': translate_request(request, 'perfect_streak'),
        'too_slow': translate_request(request, 'too_slow'),
        'time_bonus': translate_request(request, 'time_bonus'),
        'focus_bonus': translate_request(request, 'focus_bonus'),
        'mission_complete': translate_request(request, 'mission_complete'),
        'game_over': translate_request(request, 'game_over'),
        'warmup': translate_request(request, 'round_warmup'),
        'rush': translate_request(request, 'round_rush'),
        'finale': translate_request(request, 'round_finale'),
        'tap_to_start': translate_request(request, 'tap_to_start'),
        'go': translate_request(request, 'go_label'),
        'round': translate_request(request, 'round_label'),
        'combo': translate_request(request, 'combo'),
        'question': translate_request(request, 'question_label'),
        'playing': translate_request(request, 'playing_now'),
    }


def _serialize_session_question(item: Game, index: int, total_rounds: int) -> dict[str, object]:
    question_data = item.question_data or {}
    if index < max(2, total_rounds // 3):
        phase = 'warmup'
    elif index >= max(0, total_rounds - 3):
        phase = 'finale'
    else:
        phase = 'rush'
    return {
        'game_id': item.id,
        'question': question_data.get('question') or item.name,
        'options': question_data.get('options', []),
        'correct_answer': item.correct_answer,
        'time_limit_ms': int((question_data.get('time_limit') or 16) * 1000),
        'difficulty_value': item.level.level_number if item.level_id else 1,
        'phase': phase,
        'subject': item.subject.name,
    }


def _build_game_session(user, game: Game) -> dict[str, object] | None:
    if game.game_type not in SESSION_GAME_TYPES:
        return None

    limit = SESSION_ROUND_COUNT.get(game.game_type, 8)
    candidates = []
    seen_ids = set()

    queryset = (
        Game.objects.filter(
            is_active=True,
            game_type=game.game_type,
            subject=game.subject,
        )
        .select_related('subject', 'level')
        .order_by('level__level_number', 'id')
    )
    for item in queryset:
        if item.id in seen_ids:
            continue
        if user.level < item.min_level_required or not has_level_access(user, item.level):
            continue
        candidates.append(item)
        seen_ids.add(item.id)

    if game.id not in seen_ids:
        candidates.insert(0, game)
        seen_ids.add(game.id)

    if len(candidates) > limit:
        primary = [item for item in candidates if item.id == game.id]
        others = [item for item in candidates if item.id != game.id]
        random.shuffle(others)
        candidates = primary + others[: max(0, limit - len(primary))]

    candidates = sorted(candidates, key=lambda item: (item.level.level_number if item.level_id else 1, random.random()))
    total_rounds = len(candidates)

    return {
        'mode': game.game_type,
        'rounds': [
            _serialize_session_question(item, index=index, total_rounds=total_rounds)
            for index, item in enumerate(candidates)
        ],
        'total_rounds': total_rounds,
        'subject': game.subject.name,
        'game_name': game.name,
        'xp_preview': game.xp_reward,
        'token_preview': game.token_reward,
    }


def _extract_submitted_answer(request: HttpRequest, game: Game):
    game_type = game.game_type
    if game_type in SESSION_GAME_TYPES:
        payload = request.POST.get('session_answer', '{}')
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            return {'mode': 'session', 'responses': []}
    if game_type in {
        Game.GameCode.DRAG_DROP_CODE,
        Game.GameCode.ALGORITHM_ORDER,
        Game.GameCode.SENTENCE_BUILDER,
    }:
        payload = request.POST.get('ordered_answer', '[]')
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            return []
    if game_type == Game.GameCode.MEMORY_MATCH:
        try:
            value = int(request.POST.get('matched_count', 0))
        except ValueError:
            value = 0
        return {'matched_count': value}
    if game_type == Game.GameCode.BOSS_LEVEL_CHALLENGE:
        answers = []
        index = 0
        while True:
            key = f'boss_answer_{index}'
            if key not in request.POST:
                break
            answers.append(request.POST.get(key, ''))
            index += 1
        if answers:
            return answers
        payload = request.POST.get('boss_answers', '[]')
        try:
            return json.loads(payload)
        except json.JSONDecodeError:
            return []
    return request.POST.get('answer', '').strip()


def _enrich_game_access(request: HttpRequest, game: Game) -> Game:
    user = request.user
    game.level_access = has_level_access(user, game.level)
    game.type_access = user.level >= game.min_level_required
    game.can_play = can_play_game(user, game)
    game.lock_reason = ''
    if not game.type_access:
        game.lock_reason = translate_request(request, 'min_level_required_value', level=game.min_level_required)
    elif not game.level_access:
        game.lock_reason = translate_request(request, 'level_locked_reason')
    elif game.token_unlock_cost > 0 and not game.can_play:
        game.lock_reason = translate_request(request, 'token_with_count', count=game.token_unlock_cost)
    return game


@login_required
def game_list_view(request: HttpRequest) -> HttpResponse:
    game_types = GameType.objects.filter(is_active=True).order_by('min_level_required')
    type_cards = []
    for game_type in game_types:
        sample = (
            Game.objects.filter(game_type=game_type.code, is_active=True)
            .select_related('subject', 'level')
            .order_by('id')
            .first()
        )
        total_games = Game.objects.filter(game_type=game_type.code, is_active=True).count()
        completed = UserGameProgress.objects.filter(
            user=request.user,
            completed=True,
            game__game_type=game_type.code,
        ).count()
        type_cards.append(
            {
                'type': game_type,
                'sample': sample,
                'total_games': total_games,
                'completed_games': completed,
                'is_unlocked': request.user.level >= game_type.min_level_required,
            }
        )

    daily = get_daily_challenge()
    return render(
        request,
        'games/game_list.html',
        {
            'type_cards': type_cards,
            'daily': daily,
        },
    )


@login_required
def game_type_view(request: HttpRequest, game_type_code: str) -> HttpResponse:
    game_type = get_object_or_404(GameType, code=game_type_code, is_active=True)
    if request.user.level < game_type.min_level_required:
        messages.error(
            request,
            translate_request(request, 'msg_game_type_min_level', level=game_type.min_level_required),
        )
        return redirect('games:game_list')

    games_qs = Game.objects.filter(game_type=game_type.code, is_active=True).select_related('subject', 'level')
    if subject_id := request.GET.get('subject'):
        games_qs = games_qs.filter(subject_id=subject_id)
    game_ids = [
        game.id
        for game in games_qs
        if request.user.level >= game.min_level_required and has_level_access(request.user, game.level)
    ]
    if not game_ids:
        messages.warning(request, translate_request(request, 'msg_dataset_missing'))
        return redirect('games:game_list')
    return redirect('games:play_game', game_id=random.choice(game_ids))


@login_required
def play_game_view(request: HttpRequest, game_id: int) -> HttpResponse:
    game = get_object_or_404(Game.objects.select_related('subject', 'level', 'game_type_ref'), pk=game_id, is_active=True)
    _enrich_game_access(request, game)
    if not game.can_play:
        if game.level_access and game.type_access and game.token_unlock_cost > 0:
            return render(request, 'games/unlock_game.html', {'game': game})
        messages.error(request, game.lock_reason or translate_request(request, 'msg_game_locked'))
        return redirect('games:game_list')

    if request.method == 'POST':
        submitted_answer = _extract_submitted_answer(request, game)
        attempt = register_attempt_and_rewards(request.user, game, submitted_answer=submitted_answer)
        new_achievements = grant_eligible_achievements(request.user)
        if new_achievements:
            names = ', '.join(item.name for item in new_achievements[:3])
            messages.success(request, translate_request(request, 'msg_new_achievement', names=names))
        certificate = issue_subject_certificate_if_eligible(request.user, game.subject)
        if certificate:
            messages.success(
                request,
                translate_request(request, 'msg_certificate_awarded', subject=game.subject.name),
            )
        elif attempt.is_success and not request.user.is_certificate_profile_complete():
            messages.info(
                request,
                translate_request(request, 'msg_fill_profile_for_certificate'),
            )
        return redirect('games:result', attempt_id=attempt.id)

    daily = get_daily_challenge()
    is_daily_game = bool(daily and daily.game_id == game.id and daily.challenge_date == timezone.localdate())
    game_session = _build_game_session(request.user, game)
    return render(
        request,
        'games/play.html',
        {
            'game': game,
            'question_data': game.question_data,
            'game_session': game_session,
            'game_ui_text': _build_game_ui_text(request),
            'script_path': GAME_SCRIPT_MAP.get(game.game_type),
            'is_daily_game': is_daily_game,
            'daily': daily,
        },
    )


@login_required
@require_POST
def unlock_game_view(request: HttpRequest, game_id: int) -> HttpResponse:
    game = get_object_or_404(Game.objects.select_related('level', 'game_type_ref'), pk=game_id, is_active=True)
    if request.user.level < game.min_level_required:
        messages.error(request, translate_request(request, 'msg_increase_level_first'))
        return redirect('games:game_list')
    if not has_level_access(request.user, game.level):
        messages.error(request, translate_request(request, 'msg_open_subject_level_first'))
        return redirect('courses:subject_detail', subject_id=game.subject_id)
    if unlock_game_with_tokens(request.user, game):
        messages.success(request, translate_request(request, 'msg_game_opened'))
    else:
        messages.error(request, translate_request(request, 'msg_not_enough_tokens'))
    return redirect('games:play_game', game_id=game.id)


@login_required
def daily_challenge_view(request: HttpRequest) -> HttpResponse:
    daily = get_daily_challenge()
    if not daily:
        messages.warning(request, translate_request(request, 'msg_daily_not_found'))
        return redirect('games:game_list')
    return redirect('games:play_game', game_id=daily.game_id)


@login_required
def game_result_view(request: HttpRequest, attempt_id: int) -> HttpResponse:
    attempt = get_object_or_404(
        GameAttempt.objects.select_related('game', 'game__subject'),
        pk=attempt_id,
        user=request.user,
    )
    next_game_url = reverse('games:type_play', args=[attempt.game.game_type])
    return render(
        request,
        'games/game_result.html',
        {
            'attempt': attempt,
            'next_game_url': next_game_url,
        },
    )
