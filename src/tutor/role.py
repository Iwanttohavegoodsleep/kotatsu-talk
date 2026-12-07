"""The tutor's role name for one conversation (pure functions, no I/O)."""

import re

ROLE_SCHEMA: dict = {
    "type": "object",
    "properties": {"role": {"type": "string"}},
    "required": ["role"],
}

ROLE_MAX_CHARS = 8

# Words that name or imply one gender; a role containing any of them is thrown away.
GENDERED = ("彼女", "彼", "女", "男", "姉", "兄", "妹", "弟", "娘", "息子", "おばさん", "おじさん", "おばあさん", "おじいさん", "お姉さん", "お兄さん",
            "母", "父", "ママ", "パパ", "奥さん", "奥様", "主人", "夫", "妻", "嫁", "婿", "彼氏", "旦那", "婆", "爺", "姫", "王子", "王女", "婦", "紳士", "淑女", "ボーイ", "ガール", "メイド", "執事")

# Hiragana, katakana, the long mark ー, CJK ideographs and 々; nothing else (no spaces, Latin,
# ・ or the iteration marks ヽヾ, which sit inside the katakana block).
_ROLE_CHARS = re.compile(r"^[ぁ-ゖァ-ヺー一-鿿々]{1,%d}$" % ROLE_MAX_CHARS)


def pick_role(raw: object) -> str | None:
    if not isinstance(raw, dict):
        return None
    role = raw.get("role")
    if not isinstance(role, str):
        return None
    role = role.strip()
    if not _ROLE_CHARS.match(role):
        return None
    if any(g in role for g in GENDERED):
        return None
    return role
