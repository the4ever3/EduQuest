import json
import random
from dataclasses import dataclass

from achievements.models import Achievement
from courses.models import Level, Subject
from games.models import Game, GameType
from shop.models import ShopItem


@dataclass(frozen=True)
class GameTypeSeed:
    code: str
    name: str
    description: str
    min_level: int
    xp_reward: int
    token_reward: int


GAME_TYPE_SEEDS = [
    GameTypeSeed('quiz_challenge', 'Quiz Challenge', 'Multiple choice savollar.', 1, 10, 2),
    GameTypeSeed('drag_drop_code', 'Drag and Drop Code', 'Kod bloklarini to`g`ri tartiblang.', 4, 15, 3),
    GameTypeSeed('speed_math', 'Speed Math', 'Tezkor matematik misollar.', 1, 10, 2),
    GameTypeSeed('word_builder', 'Word Builder', 'Harflardan to`g`ri so`z yasang.', 2, 12, 2),
    GameTypeSeed('memory_match', 'Memory Match', 'Mos kartalarni toping.', 3, 12, 2),
    GameTypeSeed('true_false', 'True or False', 'Savolga true yoki false tanlang.', 2, 10, 2),
    GameTypeSeed('code_fix_game', 'Code Fix Game', 'Noto`g`ri kodni tuzating.', 4, 15, 3),
    GameTypeSeed('algorithm_order', 'Algorithm Order', 'Algoritm bosqichlarini tartiblang.', 5, 18, 4),
    GameTypeSeed('image_guess', 'Image Guess', 'Rasm bo`yicha javob toping.', 6, 10, 2),
    GameTypeSeed('sentence_builder', 'Sentence Builder', 'So`zlardan gap yasang.', 3, 12, 2),
    GameTypeSeed('puzzle_challenge', 'Puzzle Challenge', 'Mantiqiy topishmoqlar.', 6, 20, 5),
    GameTypeSeed('boss_level_challenge', 'Boss Level Challenge', 'Kombinatsion boss challenge.', 7, 50, 10),
]


SUBJECT_SEEDS = [
    ('Python', 'Python fundamentals and coding practice.', 'bi bi-code-square'),
    ('Matematika', 'Arithmetic, fractions, algebra, and speed drills.', 'bi bi-calculator'),
    ('English vocabulary', 'Vocabulary, synonyms, antonyms, and sentence building.', 'bi bi-translate'),
]


WORD_BANK = {
    'python': ['loop', 'list', 'tuple', 'dict', 'function', 'class', 'import', 'return', 'lambda', 'string'],
    'math': ['sum', 'fraction', 'algebra', 'matrix', 'angle', 'ratio', 'value', 'number', 'equation', 'factor'],
    'english': ['vocabulary', 'synonym', 'antonym', 'grammar', 'sentence', 'adjective', 'verb', 'noun', 'phrase'],
}


def _shuffle_letters(word: str) -> str:
    letters = list(word)
    random.shuffle(letters)
    return ''.join(letters)


def ensure_subjects_and_levels():
    subjects = {}
    for name, description, icon in SUBJECT_SEEDS:
        subject, _ = Subject.objects.update_or_create(
            name=name,
            defaults={
                'description': description,
                'icon': icon,
            },
        )
        subjects[name] = subject
        for level_num in range(1, 8):
            Level.objects.get_or_create(
                subject=subject,
                level_number=level_num,
                defaults={
                    'required_xp': (level_num - 1) * 120,
                    'token_unlock_cost': max(0, (level_num - 1) * 15),
                    'is_locked': level_num > 1,
                },
            )
    return subjects


def ensure_game_types():
    types = {}
    for item in GAME_TYPE_SEEDS:
        obj, _ = GameType.objects.update_or_create(
            code=item.code,
            defaults={
                'name': item.name,
                'description': item.description,
                'min_level_required': item.min_level,
                'default_xp_reward': item.xp_reward,
                'default_token_reward': item.token_reward,
                'is_active': True,
            },
        )
        types[item.code] = obj
    return types


def _subject_key(subject_name: str) -> str:
    lowered = subject_name.lower()
    if 'python' in lowered:
        return 'python'
    if 'math' in lowered:
        return 'math'
    return 'english'


def _build_quiz(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        options = ['{}', '[]', '()', '<>']
        return {
            'question': f'Python list syntax qaysi? Variant #{index + 1}',
            'options': options,
            'answer': '[]',
        }
    if 'math' in subject_name.lower():
        a = (index % 20) + 2
        b = ((index * 3) % 10) + 1
        answer = str(a + b)
        options = [answer, str(a * b), str(abs(a - b)), str(a + b + 1)]
        random.shuffle(options)
        return {
            'question': f'{a} + {b} = ?',
            'options': options,
            'answer': answer,
        }
    return {
        'question': f'Find synonym of "fast" #{index + 1}',
        'options': ['slow', 'rapid', 'weak', 'late'],
        'answer': 'rapid',
    }


def _build_drag_drop(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        steps = [
            'numbers = [1, 2, 3, 4]',
            'for n in numbers:',
            '    print(n)',
        ]
    elif 'math' in subject_name.lower():
        steps = [
            'Given equation: 2x + 4 = 10',
            'Subtract 4 from both sides -> 2x = 6',
            'Divide by 2 -> x = 3',
        ]
    else:
        steps = [
            'Read the sentence',
            'Find unknown word',
            'Choose correct translation',
        ]
    shuffled = steps[:]
    random.shuffle(shuffled)
    return {
        'question': f'Reorder steps #{index + 1}',
        'items': shuffled,
        'answer': steps,
    }


def _build_speed_math(index: int):
    a = random.randint(2, 25)
    b = random.randint(2, 20)
    op = random.choice(['+', '-', '*'])
    if op == '+':
        answer = a + b
    elif op == '-':
        if b > a:
            a, b = b, a
        answer = a - b
    else:
        answer = a * b
    return {'question': f'{a} {op} {b} = ?', 'answer': str(answer), 'time_limit': 20}


def _build_word_builder(subject_name: str, index: int):
    bank = WORD_BANK[_subject_key(subject_name)]
    word = bank[index % len(bank)]
    return {
        'question': f'Build the word from letters #{index + 1}',
        'letters': _shuffle_letters(word),
        'answer': word,
    }


def _build_memory_match(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        pairs = [
            ['list', 'ordered mutable collection'],
            ['dict', 'key value mapping'],
            ['tuple', 'immutable collection'],
        ]
    elif 'math' in subject_name.lower():
        pairs = [
            ['fraction', 'part of a whole'],
            ['algebra', 'work with variables'],
            ['factor', 'number that divides exactly'],
        ]
    else:
        pairs = [
            ['rapid', 'fast'],
            ['ancient', 'very old'],
            ['tiny', 'small'],
        ]
    return {'question': f'Match pairs #{index + 1}', 'pairs': pairs, 'answer': str(len(pairs))}


def _build_true_false(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        statement = 'Python supports for loops.'
        answer = 'true'
    elif 'math' in subject_name.lower():
        statement = 'A triangle has 4 sides.'
        answer = 'false'
    else:
        statement = 'The word "happy" is an adjective.'
        answer = 'true'
    return {'question': f'{statement} (#{index + 1})', 'answer': answer}


def _build_code_fix(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        buggy = "for i in range(5)\n    print(i)"
        fixed = "for i in range(5):\n    print(i)"
    elif 'math' in subject_name.lower():
        buggy = '2x + 4 = 10 -> x = 2'
        fixed = '2x + 4 = 10 -> x = 3'
    else:
        buggy = 'He go to school every day.'
        fixed = 'He goes to school every day.'
    return {'question': f'Fix code/text #{index + 1}', 'buggy_code': buggy, 'answer': fixed}


def _build_algorithm_order(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        steps = ['Define function', 'Call function', 'Return value']
    elif 'math' in subject_name.lower():
        steps = ['Read problem', 'Set formula', 'Compute result', 'Validate answer']
    else:
        steps = ['Read paragraph', 'Find key idea', 'Answer question']
    shuffled = steps[:]
    random.shuffle(shuffled)
    return {'question': f'Order algorithm #{index + 1}', 'items': shuffled, 'answer': steps}


def _build_image_guess(subject_name: str, index: int):
    key = _subject_key(subject_name)
    if key == 'python':
        answer = 'python'
    elif key == 'math':
        answer = 'calculator'
    else:
        answer = 'dictionary'
    image_url = f'https://placehold.co/400x220?text={answer}+{index + 1}'
    return {'question': 'Guess from image', 'image_url': image_url, 'answer': answer}


def _build_sentence_builder(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        sentence = 'Python is easy to learn'
    elif 'math' in subject_name.lower():
        sentence = 'Algebra helps solve equations'
    else:
        sentence = 'Practice improves vocabulary quickly'
    words = sentence.split()
    shuffled = words[:]
    random.shuffle(shuffled)
    return {'question': f'Build sentence #{index + 1}', 'words': shuffled, 'answer': words}


def _build_puzzle(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        question = 'What is output of len([1,2,3]) ?'
        answer = '3'
    elif 'math' in subject_name.lower():
        question = 'What number comes next: 2, 4, 8, 16, ?'
        answer = '32'
    else:
        question = 'Find antonym of "cold".'
        answer = 'hot'
    return {'question': f'{question} #{index + 1}', 'answer': answer}


def _build_boss(subject_name: str, index: int):
    if 'python' in subject_name.lower():
        prompts = [
            {'q': 'Keyword for function?', 'options': ['func', 'def', 'function', 'lambda']},
            {'q': 'List brackets?', 'options': ['{}', '[]', '()', '<>']},
            {'q': 'Loop keyword?', 'options': ['loop', 'for', 'iterate', 'repeat']},
        ]
        answers = ['def', '[]', 'for']
    elif 'math' in subject_name.lower():
        prompts = [
            {'q': '5*6?', 'options': ['25', '30', '35', '40']},
            {'q': '12/3?', 'options': ['2', '3', '4', '5']},
            {'q': 'Square root of 81?', 'options': ['7', '8', '9', '10']},
        ]
        answers = ['30', '4', '9']
    else:
        prompts = [
            {'q': 'Synonym of quick?', 'options': ['slow', 'rapid', 'weak', 'dark']},
            {'q': 'Opposite of begin?', 'options': ['start', 'finish', 'open', 'build']},
            {'q': 'Plural of child?', 'options': ['childs', 'children', 'childes', 'childrens']},
        ]
        answers = ['rapid', 'finish', 'children']
    return {
        'question': f'Boss challenge #{index + 1}',
        'prompts': prompts,
        'answers': answers,
        'answer': answers,
    }


def build_question_payload(game_type_code: str, subject_name: str, index: int):
    if game_type_code == Game.GameCode.QUIZ_CHALLENGE:
        return _build_quiz(subject_name, index)
    if game_type_code == Game.GameCode.DRAG_DROP_CODE:
        return _build_drag_drop(subject_name, index)
    if game_type_code == Game.GameCode.SPEED_MATH:
        return _build_speed_math(index)
    if game_type_code == Game.GameCode.WORD_BUILDER:
        return _build_word_builder(subject_name, index)
    if game_type_code == Game.GameCode.MEMORY_MATCH:
        return _build_memory_match(subject_name, index)
    if game_type_code == Game.GameCode.TRUE_FALSE:
        return _build_true_false(subject_name, index)
    if game_type_code == Game.GameCode.CODE_FIX_GAME:
        return _build_code_fix(subject_name, index)
    if game_type_code == Game.GameCode.ALGORITHM_ORDER:
        return _build_algorithm_order(subject_name, index)
    if game_type_code == Game.GameCode.IMAGE_GUESS:
        return _build_image_guess(subject_name, index)
    if game_type_code == Game.GameCode.SENTENCE_BUILDER:
        return _build_sentence_builder(subject_name, index)
    if game_type_code == Game.GameCode.PUZZLE_CHALLENGE:
        return _build_puzzle(subject_name, index)
    return _build_boss(subject_name, index)


def _serialize_answer(answer):
    if isinstance(answer, (list, dict)):
        return json.dumps(answer)
    return str(answer)


def ensure_shop_items():
    items = [
        ('Hint Pack', ShopItem.ItemType.HINT, 'Gain one hint in hard rounds.', 10, '1'),
        ('Extra Life', ShopItem.ItemType.EXTRA_LIFE, 'One extra attempt in a round.', 15, '1'),
        ('Avatar: Falcon', ShopItem.ItemType.AVATAR, 'Set profile avatar to Falcon.', 30, 'falcon'),
        ('Theme: Ocean Blue', ShopItem.ItemType.THEME, 'Unlock ocean blue theme.', 20, 'ocean_blue'),
        ('Extra Time +10s', ShopItem.ItemType.EXTRA_TIME, 'Adds +10 seconds for timer games.', 12, '10'),
    ]
    for name, item_type, description, token_cost, value in items:
        ShopItem.objects.update_or_create(
            name=name,
            defaults={
                'item_type': item_type,
                'description': description,
                'token_cost': token_cost,
                'value': value,
                'is_active': True,
            },
        )


def ensure_achievements():
    entries = [
        ('First Win', 'Complete your first game.', 'first_win', 1, 20, 5),
        ('10 Games Played', 'Play at least 10 game attempts.', 'games_played', 10, 30, 8),
        ('Python Beginner', 'Complete at least one subject progression set.', 'subject_completions', 1, 40, 10),
        ('Math Master', 'Complete at least two subject progression sets.', 'subject_completions', 2, 60, 15),
        ('1000 XP', 'Reach 1000 total XP.', 'xp_total', 1000, 100, 25),
    ]
    for name, description, condition_key, target, xp_reward, token_reward in entries:
        Achievement.objects.update_or_create(
            name=name,
            defaults={
                'description': description,
                'condition_key': condition_key,
                'condition_target': target,
                'xp_reward': xp_reward,
                'token_reward': token_reward,
                'is_active': True,
            },
        )


def generate_games_dataset(per_subject: int = 300, force: bool = False) -> dict:
    subjects = ensure_subjects_and_levels()
    game_types = ensure_game_types()
    ensure_shop_items()
    ensure_achievements()

    generated = {}
    cycle_codes = [seed.code for seed in GAME_TYPE_SEEDS]
    for subject_name, subject in subjects.items():
        Game.objects.filter(subject=subject).exclude(game_type__in=cycle_codes).delete()
        existing_count = Game.objects.filter(subject=subject).count()
        target = per_subject
        if force:
            Game.objects.filter(subject=subject).delete()
            existing_count = 0
        missing = max(0, target - existing_count)
        generated[subject_name] = {'existing': existing_count, 'created': 0}
        if missing == 0:
            continue

        levels = {item.level_number: item for item in Level.objects.filter(subject=subject)}
        for idx in range(existing_count, existing_count + missing):
            code = cycle_codes[idx % len(cycle_codes)]
            game_type = game_types[code]
            payload = build_question_payload(code, subject_name, idx)
            level = levels.get(game_type.min_level_required) or levels[min(levels.keys())]
            game = Game(
                game_type=code,
                game_type_ref=game_type,
                subject=subject,
                level=level,
                name=f'{game_type.name} #{idx + 1}',
                description=game_type.description,
                question_data={k: v for k, v in payload.items() if k != 'answer'},
                correct_answer=_serialize_answer(payload.get('answer', '')),
                xp_reward=game_type.default_xp_reward,
                token_reward=game_type.default_token_reward,
                token_unlock_cost=max(0, (game_type.min_level_required - 1) * 5),
                is_active=True,
            )
            game.save()
            generated[subject_name]['created'] += 1
    return generated
