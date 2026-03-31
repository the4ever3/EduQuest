# EduQuest (Advanced Django Gamified Platform)

EduQuest - Django asosidagi gamified learning platforma. Tizim 12 xil interaktiv game type, level unlock, token economy, daily challenge, achievement va leaderboard bilan kengaytirilgan.

## Stack
- Python 3.13
- Django 4.2
- Pillow
- HTML, CSS, JavaScript
- Bootstrap 5
- SQLite
- Docker ishlatilmaydi

## Run (Docker siz)
```bash
py -m pip install -r requirements.txt
py manage.py migrate
py manage.py createsuperuser
py manage.py generate_games
py manage.py seed_competitions
py manage.py generate_math_runner_questions
py manage.py runserver
```

## Language va Theme
- Platforma 3 tilda ishlaydi: Uzbek (`uz`), Russian (`ru`), English (`en`).
- Navbar orqali tilni almashtirish mumkin (`set-language/<lang>/` route sessionga saqlanadi).
- Kunduzgi/Tungi rejim navbar tugmasi orqali almashtiriladi.
- Theme tanlovi brauzer `localStorage` da saqlanadi.

## Dataset Generator
Command:
```bash
py manage.py generate_games
```

Options:
```bash
py manage.py generate_games --per-subject 300
py manage.py generate_games --per-subject 300 --force
```

Nima qiladi:
- Subject/level/game type bazasini tayyorlaydi.
- Kamida 300 ta Python, 300 ta Matematika, 300 ta English vocabulary game challenge yaratadi.
- Shop itemlar va achievementlarni seed qiladi.

## App Structure
- `users`: auth, profile, xp/level/token/streak.
- `courses`: subjects, levels, level unlock, subject certificate.
- `games`: universal game engine, 12 game type, progress tracking, daily challenge.
- `adventure`: adventure map progression + Math Runner canvas game.
- `competitions`: subject-wise tournament system, timed attempts, ranking, PDF results, token prizes.
- `rewards`: reward transactions (token/xp log).
- `leaderboard`: global xp, weekly xp, top token board.
- `achievements`: achievement rules and unlocked records.
- `shop`: token bilan item sotib olish (hint, extra life, avatar, theme, extra time).

## 12 Game Types
1. Quiz Challenge
2. Drag and Drop Code
3. Speed Math
4. Word Builder
5. Memory Match
6. True or False
7. Code Fix Game
8. Algorithm Order
9. Image Guess
10. Sentence Builder
11. Puzzle Challenge
12. Boss Level Challenge

## Level-Based Unlock
- L1: Quiz Challenge, Speed Math
- L2: True or False, Word Builder
- L3: Memory Match, Sentence Builder
- L4: Drag and Drop Code, Code Fix Game
- L5: Algorithm Order
- L6: Image Guess, Puzzle Challenge
- L7: Boss Level Challenge

Bu mapping `GameType.min_level_required` orqali boshqariladi.

## Key Models
- `games.GameType`: `name`, `description`, `min_level_required`
- `games.Game`: `game_type`, `subject`, `level`, `question_data`, `correct_answer`, `xp_reward`, `token_reward`
- `games.UserGameProgress`: `user`, `game`, `score`, `completed`, `attempts`, `best_score`
- `games.DailyChallenge`: har kunlik random challenge (+30 XP, +10 token)
- `courses.SubjectCertificate`: fan tugagach beriladigan sertifikat
- `achievements.Achievement`
- `shop.ShopItem`, `shop.UserShopInventory`, `shop.ShopPurchase`
- `rewards.RewardTransaction`

## Security
- CSRF enabled
- login required routes for game/profile/shop/leaderboard
- server-side validation for scoring and rewards
- unlock checks (user level, subject level, token availability)
- certificate faqat profil toliq bo'lsa beriladi (ism, familiya, sharifi, tugilgan sana, rasm)
- competition submit server-side timer validation (1 hour personal timer + max 3 hour global window)

## Competitions (Musobaqa)
- Subject bo`yicha alohida musobaqa yaratiladi.
- Ro`yxatdan o`tish token orqali amalga oshadi.
- Musobaqa `start_at` da boshlanadi va avtomatik 3 soatda yopiladi.
- Ro`yxatdan o`tgan foydalanuvchi kirgan paytdan 1 soat vaqt oladi (`duration_minutes`), lekin umumiy tugash vaqtidan oshmaydi.
- Natijalar ertasi kuni e`lon qilinadi (home/news va competition sahifasida).
- Top 1/2/3 ga token sovrinlar avtomatik taqsimlanadi (50% / 30% / 20%).
- Natijalarni PDF qilib yuklab olish mumkin.

Command:
```bash
py manage.py seed_competitions
```

Admin routes:
- Django admin: `/admin/`
- Competition admin dashboard: `/competition-admin/`

## Adventure Mode + Math Runner
- Adventure route: `/adventure/` (map: `/adventure/map/`)
- Runner route: `/adventure/play/<node_id>/`
- Submit route: `/adventure/submit/<node_id>/`
- Result route: `/adventure/result/<result_id>/`
- Unlock qoidasi: oldingi node tugagandan keyin keyingisi ochiladi.
- Reward qoidasi: har to'g'ri javob +10 XP, +3 token; har 5 ta ketma-ket to'g'ri javob +20 XP combo bonus.

Math Runner dataset command:
```bash
py manage.py generate_math_runner_questions
py manage.py generate_math_runner_questions --per-topic 200 --force
```

## Admin Panel
`/admin/` orqali boshqariladi:
- Subjects
- Levels
- Game Types
- Games (question dataset)
- Achievements
- Shop Items
- Reward Transactions
