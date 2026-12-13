import re
import unicodedata

_EMOJI_RUN = re.compile(
    r"([\U0001F300-\U0001FAFF\u2600-\u27BF])\1{2,}"
)

_MULTIPLE_SPACES = re.compile(r"[ \t]+")
_MULTIPLE_NEWLINES = re.compile(r"\n{3,}")

_MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\(https?://[^\)]+\)")
_BARE_URL_RE = re.compile(r"https?://\S+")
_HASHTAG_SPAM_RE = re.compile(r"(?:#\w+[\s,]*){4,}")


# Petites capitales Unicode (« ʀʜ.ᴀssɪsᴛᴀɴᴛᴇ@ʟᴄs.ᴍɢ ») : NFKC ne les convertit pas,
# d'où la table. Sans elle, e-mails et mots-clés écrits ainsi sont illisibles.
_PETITES_CAPITALES = str.maketrans(
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘʀꜱᴛᴜᴠᴡʏᴢ",
    "abcdefghijklmnoprstuvwyz",
)


def normalize_unicode(texte: str) -> str:
    return unicodedata.normalize("NFKC", texte).translate(_PETITES_CAPITALES)


def strip_noise(texte: str) -> str:
    if not texte:
        return ""

    texte = _MARKDOWN_LINK_RE.sub(r"\1", texte)
    texte = _BARE_URL_RE.sub("", texte)
    texte = _HASHTAG_SPAM_RE.sub("", texte)

    return texte


def clean_text(texte: str) -> str:
    if not texte:
        return ""

    texte = normalize_unicode(texte.strip())
    texte = strip_noise(texte)
    texte = _EMOJI_RUN.sub(r"\1\1", texte)
    texte = _MULTIPLE_SPACES.sub(" ", texte)
    texte = _MULTIPLE_NEWLINES.sub("\n\n", texte)

    return texte.strip()


def combine_texte_et_ocr(texte: str | None, texte_ocr: str | None) -> str:
    parties = [p for p in (texte, texte_ocr) if p]
    return clean_text("\n\n".join(parties))
