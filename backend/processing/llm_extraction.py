
import json
import logging
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
MAX_TENTATIVES = 2

PROMPT_TEMPLATE = """Tu reçois le texte nettoyé d'une offre d'emploi ou de stage, \
ainsi que des champs déjà extraits par des règles automatiques. Complète les \
champs suivants en te basant sur le texte. Réponds STRICTEMENT en JSON, sans \
aucun texte autour, sans balises markdown, avec exactement ces clés :

{{"titre": null, "entreprise": null, "lieu": null, "stack_technique": null, \
"missions": null, "salary": null, "education_level": null, "work_mode": null, \
"soft_skills": null, "benefits": null, "summary": null, "match_score": null}}

Règles :
- Si une information n'est pas présente dans le texte, laisse la valeur null.
- "titre" est un intitulé de poste court et propre (sans emoji, sans mise en
  forme, sans nom d'entreprise ni lieu dedans), null si le texte n'est pas une
  offre précise.
- "entreprise" et "lieu" : ne les remplis QUE s'ils ne sont pas déjà connus
  (voir champs déjà connus ci-dessous) et si le texte les mentionne clairement.
- "stack_technique" est une liste courte de technologies/outils demandés,
  séparés par des virgules (ex: "Python, Django, PostgreSQL"), null si aucune
  techno précise n'est citée.
- "missions" résume les 2 à 4 responsabilités principales du poste, en une
  phrase courte par mission séparée par des points-virgules.
- "work_mode" doit valoir "télétravail", "hybride", "présentiel" ou null.
- "summary" est un résumé de 1 à 2 phrases en français.
- "match_score" est un nombre entre 0 et 1 (null si non évaluable ici).
- N'invente jamais une valeur absente du texte.

Champs déjà connus : {champs_connus}

Texte de l'offre :
\"\"\"
{texte}
\"\"\"
"""


@dataclass
class LLMExtractionResult:
    titre: str | None = None
    entreprise: str | None = None
    lieu: str | None = None
    stack_technique: str | None = None
    missions: str | None = None
    salary: str | None = None
    education_level: str | None = None
    work_mode: str | None = None
    soft_skills: str | None = None
    benefits: str | None = None
    summary: str | None = None
    match_score: float | None = None


def _appeler_groq(client, prompt: str):
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        max_tokens=1500,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
        extra_body={"reasoning_effort": "low"},
    )

    texte_reponse = response.choices[0].message.content.strip()
    texte_reponse = (
        texte_reponse.removeprefix("```json").removesuffix("```").strip()
    )
    return json.loads(texte_reponse)


def extract_fields_llm(texte: str, champs_connus: dict) -> LLMExtractionResult:
    if not GROQ_API_KEY:
        logger.info("GROQ_API_KEY absente : extraction LLM ignorée")
        return LLMExtractionResult()

    try:
        from groq import Groq

        client = Groq(api_key=GROQ_API_KEY)
        prompt = PROMPT_TEMPLATE.format(
            champs_connus=json.dumps(champs_connus, ensure_ascii=False),
            texte=texte,
        )

        derniere_erreur = None
        for tentative in range(1, MAX_TENTATIVES + 1):
            try:
                data = _appeler_groq(client, prompt)
                return LLMExtractionResult(**{
                    k: data.get(k) for k in LLMExtractionResult.__dataclass_fields__
                })
            except Exception as err:
                derniere_erreur = err
                logger.warning(
                    "Tentative %s/%s d'extraction LLM échouée : %s",
                    tentative, MAX_TENTATIVES, err,
                )

        raise derniere_erreur

    except Exception:
        logger.exception("Échec de l'extraction LLM après plusieurs tentatives")
        return LLMExtractionResult()
