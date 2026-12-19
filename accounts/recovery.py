import secrets
import string

from django.contrib.auth.hashers import check_password, make_password


# Zeichen mit leicht verwechselbaren Buchstaben (I, O) und Ziffern (0, 1) fehlen bewusst.
RECOVERY_ALPHABET = string.ascii_uppercase.replace('I', '').replace('O', '') + '23456789'


def normalize_recovery_code(code):
    """Normalisiert Eingaben wie ``ABCD-EFGH-...`` für den Vergleich."""
    return ''.join(code.split()).replace('-', '').upper()


def generate_recovery_code():
    """Erzeugt einen gut abtippbaren Recovery-Code und seinen Datenbank-Hash."""
    raw_code = ''.join(secrets.choice(RECOVERY_ALPHABET) for _ in range(16))
    display_code = '-'.join(raw_code[index:index + 4] for index in range(0, 16, 4))
    return display_code, make_password(raw_code)


def issue_recovery_code(user):
    """Erzeugt oder ersetzt den Code eines Users."""
    from .models import RecoveryCode

    display_code, code_hash = generate_recovery_code()
    RecoveryCode.objects.update_or_create(
        user=user,
        defaults={'code_hash': code_hash, 'used_at': None},
    )
    return display_code


def recovery_code_matches(raw_code, code_hash):
    return check_password(normalize_recovery_code(raw_code), code_hash)