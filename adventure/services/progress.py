from __future__ import annotations

import random
from typing import Any

from django.db import transaction

from adventure.models import (
    AdventureMap,
    AdventureNode,
    AdventureRunResult,
    MathQuestion,
    UserAdventureProgress,
)
from rewards.models import RewardTransaction
from users.models import User
from users.services import grant_progress


COMBO_STREAK = 5
COMBO_XP_BONUS = 20
MAX_EVENTS = 80
MIN_PASS_CORRECT = 8
QUESTION_LIMIT = 20

DEFAULT_NODES = [
    (1, AdventureNode.Topic.ADDITION, False, 0, AdventureNode.Difficulty.EASY, 80),
    (2, AdventureNode.Topic.SUBTRACTION, False, 120, AdventureNode.Difficulty.EASY, 90),
    (3, AdventureNode.Topic.MULTIPLICATION, False, 260, AdventureNode.Difficulty.MEDIUM, 100),
    (4, AdventureNode.Topic.DIVISION, False, 420, AdventureNode.Difficulty.MEDIUM, 100),
    (5, AdventureNode.Topic.FRACTIONS, False, 600, AdventureNode.Difficulty.HARD, 110),
    (6, AdventureNode.Topic.BASIC_ALGEBRA, True, 800, AdventureNode.Difficulty.HARD, 120),
]


def get_default_map() -> AdventureMap | None:
    map_obj = AdventureMap.objects.prefetch_related('nodes').order_by('id').first()
    if map_obj:
        return map_obj

    map_obj = AdventureMap.objects.create(
        name='Math Adventure Mode',
        description='Progress through math topics and finish the final boss node.',
        total_nodes=6,
    )
    for node_number, topic, is_boss, required_xp, difficulty, pass_score in DEFAULT_NODES:
        AdventureNode.objects.create(
            map=map_obj,
            node_number=node_number,
            topic=topic,
            is_boss=is_boss,
            required_xp=required_xp,
            difficulty=difficulty,
            pass_score=pass_score,
        )
    return map_obj


def get_or_create_progress(user: User, map_obj: AdventureMap | None = None) -> UserAdventureProgress:
    map_obj = map_obj or get_default_map()
    progress, _ = UserAdventureProgress.objects.get_or_create(
        user=user,
        defaults={'map': map_obj},
    )
    if map_obj and progress.map_id != map_obj.id:
        progress.map = map_obj
        progress.save(update_fields=['map'])
    if map_obj and not progress.current_node_id:
        first_node = map_obj.nodes.order_by('node_number').first()
        if first_node:
            progress.current_node = first_node
            progress.save(update_fields=['current_node'])
    return progress


def _completed_set(progress: UserAdventureProgress) -> set[int]:
    raw = progress.completed_nodes or []
    numbers = set()
    for item in raw:
        try:
            numbers.add(int(item))
        except (TypeError, ValueError):
            continue
    return numbers


def is_node_unlocked(progress: UserAdventureProgress, node: AdventureNode, user_xp: int | None = None) -> bool:
    xp = progress.user.xp if user_xp is None else user_xp
    if xp < node.required_xp:
        return False
    if node.node_number == 1:
        return True
    completed = _completed_set(progress)
    return (node.node_number - 1) in completed


def _allowed_difficulties(node: AdventureNode) -> list[str]:
    if node.difficulty == AdventureNode.Difficulty.EASY:
        return [AdventureNode.Difficulty.EASY]
    if node.difficulty == AdventureNode.Difficulty.MEDIUM:
        return [AdventureNode.Difficulty.EASY, AdventureNode.Difficulty.MEDIUM]
    return [
        AdventureNode.Difficulty.EASY,
        AdventureNode.Difficulty.MEDIUM,
        AdventureNode.Difficulty.HARD,
    ]


def serialize_questions_for_runner(node: AdventureNode, limit: int = QUESTION_LIMIT) -> list[dict[str, Any]]:
    questions = list(
        MathQuestion.objects.filter(
            topic=node.topic,
            is_active=True,
            difficulty__in=_allowed_difficulties(node),
        ).order_by('?')[:limit]
    )
    payload = []
    for item in questions:
        answers = [item.correct_answer, item.wrong_answer1, item.wrong_answer2]
        random.shuffle(answers)
        payload.append(
            {
                'id': item.id,
                'text': item.question_text,
                'answers': answers,
                'correct': item.correct_answer,
                'difficulty': item.difficulty,
            }
        )
    return payload


def evaluate_runner_events(node: AdventureNode, events: list[dict[str, Any]]) -> dict[str, Any]:
    normalized_events: list[dict[str, Any]] = []
    question_ids: list[int] = []

    for event in events[:MAX_EVENTS]:
        try:
            question_id = int(event.get('question_id'))
        except (TypeError, ValueError):
            continue
        selected_answer = str(event.get('selected_answer', '')).strip()
        if not selected_answer:
            continue
        normalized_events.append(
            {
                'question_id': question_id,
                'selected_answer': selected_answer,
            }
        )
        question_ids.append(question_id)

    if not question_ids:
        return {
            'events': [],
            'score': 0,
            'correct_count': 0,
            'total_questions': 0,
            'xp_earned': 0,
            'token_earned': 0,
            'combo_hits': 0,
        }

    question_map = {
        item.id: item
        for item in MathQuestion.objects.filter(id__in=question_ids, topic=node.topic, is_active=True)
    }
    score = 0
    correct_count = 0
    xp_earned = 0
    token_earned = 0
    combo_hits = 0
    streak = 0
    processed_events: list[dict[str, Any]] = []

    for event in normalized_events:
        question = question_map.get(event['question_id'])
        if not question:
            continue
        is_correct = event['selected_answer'] == question.correct_answer
        processed = {
            'question_id': question.id,
            'selected_answer': event['selected_answer'],
            'correct_answer': question.correct_answer,
            'is_correct': is_correct,
        }
        processed_events.append(processed)
        if is_correct:
            correct_count += 1
            streak += 1
            score += question.xp_reward
            xp_earned += question.xp_reward
            token_earned += question.token_reward
            if streak % COMBO_STREAK == 0:
                combo_hits += 1
                xp_earned += COMBO_XP_BONUS
        else:
            streak = 0

    total_questions = len(processed_events)
    return {
        'events': processed_events,
        'score': score,
        'correct_count': correct_count,
        'total_questions': total_questions,
        'xp_earned': xp_earned,
        'token_earned': token_earned,
        'combo_hits': combo_hits,
    }


def _build_unlocked_topics(map_obj: AdventureMap, completed_numbers: set[int]) -> list[str]:
    return list(
        map_obj.nodes.filter(node_number__in=completed_numbers)
        .order_by('node_number')
        .values_list('topic', flat=True)
    )


def _next_node(map_obj: AdventureMap, completed_numbers: set[int]) -> AdventureNode | None:
    for node in map_obj.nodes.order_by('node_number'):
        if node.node_number not in completed_numbers:
            return node
    return map_obj.nodes.order_by('-node_number').first()


@transaction.atomic
def apply_runner_result(user: User, node: AdventureNode, evaluation: dict[str, Any]) -> tuple[AdventureRunResult, UserAdventureProgress]:
    progress = get_or_create_progress(user, node.map)
    if not is_node_unlocked(progress, node):
        raise PermissionError('Node is locked for this user.')

    completed_numbers = _completed_set(progress)
    pass_by_score = evaluation['score'] >= node.pass_score
    pass_by_correct = evaluation['correct_count'] >= MIN_PASS_CORRECT
    is_passed = pass_by_score or pass_by_correct

    if is_passed:
        completed_numbers.add(node.node_number)

    progress.completed_nodes = sorted(completed_numbers)
    progress.total_score += evaluation['score']
    progress.best_score = max(progress.best_score, evaluation['score'])
    progress.total_adventure_xp += evaluation['xp_earned']
    progress.current_node = _next_node(node.map, completed_numbers)
    progress.unlocked_topics = _build_unlocked_topics(node.map, completed_numbers)
    progress.save(
        update_fields=[
            'completed_nodes',
            'total_score',
            'best_score',
            'total_adventure_xp',
            'current_node',
            'unlocked_topics',
            'updated_at',
        ]
    )

    if evaluation['xp_earned'] or evaluation['token_earned']:
        grant_progress(user, xp_gain=evaluation['xp_earned'], token_gain=evaluation['token_earned'])
        RewardTransaction.objects.create(
            user=user,
            source=f'Adventure node {node.node_number}',
            token_change=evaluation['token_earned'],
            xp_change=evaluation['xp_earned'],
        )

    result = AdventureRunResult.objects.create(
        user=user,
        node=node,
        score=evaluation['score'],
        correct_answers=evaluation['correct_count'],
        total_questions=evaluation['total_questions'],
        xp_earned=evaluation['xp_earned'],
        token_earned=evaluation['token_earned'],
        is_passed=is_passed,
        payload={
            'combo_hits': evaluation['combo_hits'],
            'events': evaluation['events'],
        },
    )
    return result, progress
