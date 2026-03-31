from __future__ import annotations

from django.utils import timezone

from courses.models import Level, Subject, SubjectCertificate, UserLevelAccess
from games.models import UserGameProgress
from users.models import User


def has_level_access(user: User, level: Level) -> bool:
    if not level.is_locked:
        return True
    if user.xp >= level.required_xp:
        return True
    return UserLevelAccess.objects.filter(user=user, level=level).exists()


def _completed_level_count(user: User, subject: Subject) -> int:
    return (
        UserGameProgress.objects.filter(user=user, completed=True, game__subject=subject)
        .values('game__level')
        .distinct()
        .count()
    )


def is_subject_completed(user: User, subject: Subject) -> bool:
    total_levels = subject.levels.count()
    if total_levels == 0:
        return False
    return _completed_level_count(user, subject) >= total_levels


def _certificate_code(user: User, subject: Subject) -> str:
    stamp = timezone.now().strftime('%Y%m%d%H%M%S')
    return f'EDU-{subject.id:02d}-{user.id:04d}-{stamp}'


def issue_subject_certificate_if_eligible(user: User, subject: Subject) -> SubjectCertificate | None:
    if SubjectCertificate.objects.filter(user=user, subject=subject).exists():
        return None
    if not user.is_certificate_profile_complete():
        return None
    if not is_subject_completed(user, subject):
        return None
    return SubjectCertificate.objects.create(
        user=user,
        subject=subject,
        certificate_code=_certificate_code(user, subject),
        full_name=user.full_name_for_certificate,
        birth_date=user.birth_date,
    )


def issue_all_eligible_certificates(user: User) -> list[SubjectCertificate]:
    new_certificates = []
    for subject in Subject.objects.all():
        certificate = issue_subject_certificate_if_eligible(user, subject)
        if certificate:
            new_certificates.append(certificate)
    return new_certificates
