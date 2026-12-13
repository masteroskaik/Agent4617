from backend.processing.cleaning import clean_text, combine_texte_et_ocr
from backend.processing.filtering import extract_fields_by_rules


def test_petites_capitales_converties():
    assert clean_text("ʀʜ.ᴀssɪsᴛᴀɴᴛᴇ@ʟᴄs.ᴍɢ") == "rh.assistante@lcs.mg"


def test_email_en_petites_capitales_extrait_proprement():
    texte = combine_texte_et_ocr("Contact : ʀʜ.ᴀssɪsᴛᴀɴᴛᴇ@ʟᴄs.ᴍɢ.", "Contact rh.assistante@Ics.mg")
    champs = extract_fields_by_rules(texte)
    # Le texte du message passe avant l'OCR (« Ics.mg » avec un I majuscule).
    assert champs.contact_email == "rh.assistante@lcs.mg"


def test_texte_normal_inchange():
    assert clean_text("Développeur Python à Fianarantsoa") == "Développeur Python à Fianarantsoa"
