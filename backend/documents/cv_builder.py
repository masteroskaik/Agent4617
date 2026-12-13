
import logging
from pathlib import Path

from weasyprint import HTML
from weasyprint.text.fonts import FontConfiguration

from backend.documents import profil_candidat as profil

logger = logging.getLogger(__name__)

# Polices fournies avec le projet : sans elles, Windows remplace Carlito (absente)
# par une police plus large et le bas du CV sort de la page.
DOSSIER_POLICES = Path(__file__).parent / "fonts"


def _police(fichier: str) -> str:
    return (DOSSIER_POLICES / fichier).resolve().as_uri()


CSS_POLICES = f"""
        @font-face {{ font-family: 'CarlitoEmbarque'; font-weight: normal; font-style: normal;
                      src: url('{_police("Carlito-Regular.ttf")}'); }}
        @font-face {{ font-family: 'CarlitoEmbarque'; font-weight: bold; font-style: normal;
                      src: url('{_police("Carlito-Bold.ttf")}'); }}
        @font-face {{ font-family: 'CarlitoEmbarque'; font-weight: normal; font-style: italic;
                      src: url('{_police("Carlito-Italic.ttf")}'); }}
        @font-face {{ font-family: 'CarlitoEmbarque'; font-weight: bold; font-style: italic;
                      src: url('{_police("Carlito-BoldItalic.ttf")}'); }}
        @font-face {{ font-family: 'SerifEmbarque'; font-weight: bold; font-style: normal;
                      src: url('{_police("DejaVuSerif-Bold.ttf")}'); }}
"""

# Niveaux de condensation si le CV dépasse une page (police différente, texte long) :
# 0 complet, 1 sans « savoir-être », 2 un seul projet.
NIVEAU_MAX = 2

FOND_SIDEBAR = "#1C1C1C"
ACCENT = "#4FA9E0"


def _svg(path_content, viewbox="0 0 24 24"):
    return (
        f'<svg viewBox="{viewbox}" width="1em" height="1em" style="vertical-align:-2px">'
        f'{path_content}</svg>'
    )


ICON_MAIL = _svg(
    '<rect x="2.5" y="5" width="19" height="14" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<path d="M3.5 6.5l8.5 7 8.5-7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'
)
ICON_PHONE = _svg(
    '<path fill="currentColor" d="M21 16.42v3a2 2 0 0 1-2.18 2 19.6 19.6 0 0 1-8.55-3.04 '
    '19.3 19.3 0 0 1-5.94-5.94A19.6 19.6 0 0 1 1.29 4.9 2 2 0 0 1 3.27 2.7h3a2 2 0 0 1 2 1.72 '
    '12.7 12.7 0 0 0 .69 2.78 2 2 0 0 1-.45 2.11l-1.27 1.27a16 16 0 0 0 5.94 5.94l1.27-1.27a2 2 0 0 1 '
    '2.11-.45c.9.34 1.83.57 2.78.69a2 2 0 0 1 1.71 2.02z"/>'
)
ICON_PIN = _svg(
    '<path fill="currentColor" d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7z"/>'
    '<circle cx="12" cy="9" r="2.6" fill="white"/>'
)
ICON_CAP = _svg(
    '<path fill="currentColor" d="M12 3L1 9l11 6 9-4.91V17h2V9L12 3z"/>'
    '<path fill="currentColor" d="M5 13.2v4.4L12 21l7-3.4v-4.4l-7 3.7-7-3.7z" opacity="0.85"/>'
)
ICON_AWARD = _svg(
    '<circle cx="12" cy="8.5" r="6" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round" d="M8.2 13.6L6.8 22l5.2-3 5.2 3-1.4-8.4"/>'
)
ICON_CODE = _svg(
    '<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" d="M16 18l6-6-6-6M8 6l-6 6 6 6"/>'
)
ICON_STAR = _svg(
    '<path fill="currentColor" d="M12 2.5l3.09 6.26 6.91 1-5 4.87 1.18 6.87L12 17.9l-6.18 3.6 '
    '1.18-6.87-5-4.87 6.91-1z"/>'
)
ICON_USER = _svg(
    '<circle cx="12" cy="8" r="4" fill="currentColor"/>'
    '<path fill="currentColor" d="M4 20c0-4.4 3.6-7 8-7s8 2.6 8 7v1H4z"/>'
)
ICON_CONTACT = _svg(
    '<rect x="2" y="4" width="20" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<circle cx="8.5" cy="10" r="2" fill="currentColor"/>'
    '<path d="M5 16.5c0-1.9 1.6-3.2 3.5-3.2s3.5 1.3 3.5 3.2" fill="none" stroke="currentColor" '
    'stroke-width="1.6" stroke-linecap="round"/>'
    '<path d="M14.5 9.5h5M14.5 13.5h5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
)
ICON_FOLDER = _svg(
    '<path fill="currentColor" d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>'
)
ICON_BRIEFCASE = _svg(
    '<rect x="3" y="7" width="18" height="13" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2" fill="none" stroke="currentColor" stroke-width="1.8"/>'
)
ICON_LAPTOP = _svg(
    '<rect x="4" y="5" width="16" height="11" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<path d="M2 19h20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'
)
ICON_GITHUB = _svg(
    '<path fill="currentColor" d="M12 2a10 10 0 0 0-3.16 19.49c.5.09.68-.22.68-.48v-1.7c-2.78.6-3.37-1.34-3.37-1.34'
    '-.46-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.89 1.52 2.34 1.08 2.91.83'
    '.09-.65.35-1.08.63-1.33-2.22-.25-4.56-1.11-4.56-4.95 0-1.09.39-1.99 1.03-2.69-.1-.25-.45-1.27.1-2.64'
    '0 0 .84-.27 2.75 1.03a9.6 9.6 0 0 1 5 0c1.91-1.3 2.75-1.03 2.75-1.03.55 1.37.2 2.39.1 2.64.64.7 1.03 1.6 1.03 2.69'
    '0 3.85-2.34 4.7-4.57 4.95.36.31.68.92.68 1.85v2.75c0 .26.18.57.69.48A10 10 0 0 0 12 2z"/>'
)
ICON_GLOBE = _svg(
    '<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/>'
    '<path fill="none" stroke="currentColor" stroke-width="1.8" d="M3 12h18M12 3a14 14 0 0 1 0 18'
    'M12 3a14 14 0 0 0 0 18"/>'
)


def _badge(icon, bg, fg="white", size="6.5mm"):
    return f'<span class="badge" style="background:{bg};color:{fg};width:{size};height:{size};">{icon}</span>'


def _bloc_contact():
    extra = ""
    if profil.GITHUB:
        extra += f'<div class="c-item"><span class="c-ico">{ICON_GITHUB}</span> {profil.GITHUB}</div>'
    if profil.PORTFOLIO:
        extra += f'<div class="c-item"><span class="c-ico">{ICON_GLOBE}</span> {profil.PORTFOLIO}</div>'
    return f"""
    <div class="contact-block">
        <div class="c-item"><span class="c-ico">{ICON_MAIL}</span> {profil.EMAIL}</div>
        <div class="c-item"><span class="c-ico">{ICON_PHONE}</span> {profil.TELEPHONES}</div>
        <div class="c-item"><span class="c-ico">{ICON_PIN}</span> {profil.LOCALISATION}</div>
        {extra}
    </div>
    """


def _bloc_formation(formation=None):
    if formation:
        parcours = (
            f"<div class='f-etab'>{formation['parcours']}</div>" if formation.get("parcours") else ""
        )
        return (
            f"<div class='f-item'><div class='f-titre'>{formation['diplome']}</div>{parcours}"
            f"<div class='f-etab'>{formation['ecole']}</div>"
            f"<div class='f-date'>{formation['statut']}</div></div>"
        )
    return "".join(
        f"<div class='f-item'><div class='f-titre'>{t}</div><div class='f-etab'>{e}</div>"
        f"<div class='f-date'>{d}</div></div>"
        for t, e, d in profil.FORMATION
    )


def _bloc_certifications(certifications=None):
    certifications = certifications or profil.CERTIFICATIONS
    return "<ul class='cert-list'>" + "".join(f"<li>{c}</li>" for c in certifications) + "</ul>"


def _bloc_competences(competences=None):
    blocs = ""
    for cat, items in (competences or profil.COMPETENCES).items():
        tags = "".join(f"<span class='tag'>{i}</span>" for i in items)
        blocs += f"<div class='comp-bloc'><h4>{cat}</h4><div class='tags'>{tags}</div></div>"
    return blocs


def _bloc_projets(projets):
    items = ""
    for p in projets:
        items += f"""
        <div class="proj-item">
            <span class="proj-dot"></span>
            <div class="proj-top">
                <span class="proj-nom">{p['nom']}</span>
                <span class="proj-date">{p['periode']}</span>
            </div>
            <p class="proj-desc">{p['desc']}</p>
        </div>
        """
    return f'<div class="proj-timeline">{items}</div>'


def _bloc_langues(langues=None):
    return "".join(
        f"<div class='lang-item'><div class='lang-top'><span class='lang-nom'>{nom}</span>"
        f"<span class='lang-niv'>{niveau}</span></div>"
        f"<div class='lang-bar'><div class='lang-fill' style='width:{pct}%'></div></div></div>"
        for nom, niveau, pct in (langues or profil.LANGUES)
    )


def _bloc_interets(interets=None):
    return "<div class='interets'>" + "".join(
        f"<span class='int-tag'>{i}</span>" for i in (interets or profil.CENTRES_INTERET)
    ) + "</div>"


def _bloc_experiences(experiences, titre="Expérience", icone=None):
    if not experiences:
        return ""
    items = "".join(
        f"""
        <div class="proj-item">
            <span class="proj-dot"></span>
            <div class="proj-top">
                <span class="proj-nom">{e['poste']} — {e['structure']}</span>
                <span class="proj-date">{e['periode']}</span>
            </div>
            <p class="proj-desc">{e['desc']}</p>
        </div>
        """
        for e in experiences
    )
    return (
        f'<h2 class="main-h">{_badge(icone or ICON_BRIEFCASE, ACCENT)} {titre}</h2>'
        f'<div class="proj-timeline">{items}</div>'
    )


def _bloc_points_forts(points_forts=None):
    points_forts = points_forts or profil.POINTS_FORTS
    return "<ul class='pf-list'>" + "".join(f"<li>{p}</li>" for p in points_forts) + "</ul>"


def _bloc_stats(stats=None):
    """Chiffres clés, empilés dans la barre latérale sombre."""
    return "".join(
        f'<div class="kpi-item"><div class="kpi-num">{s["num"]}</div>'
        f'<div class="kpi-label">{s["label"]}</div></div>'
        for s in (stats or profil.STATS)
    )


def build_cv_html(projets: list[dict], profil_data: dict | None = None, compact: int = 0) -> str:
    """`profil_data` (voir profils.py) remplace titre, présentation, compétences,
    certifications, points forts et chiffres ; sans lui, profil général."""
    d = profil_data or {}
    if compact >= 2:
        projets = projets[:1]
    points_forts = (
        ""
        if compact >= 1
        else f'<h2 class="main-h">{_badge(ICON_STAR, ACCENT)} Savoir-être</h2>'
        f'{_bloc_points_forts(d.get("points_forts"))}'
    )
    photo_src = profil.get_photo_src()

    return f"""
    <html><head><meta charset="utf-8"><style>
        {CSS_POLICES}
        @page {{ size: A4; margin: 0; }}
        * {{ box-sizing: border-box; }}
        html, body {{ height: 297mm; margin: 0; }}
        body {{ font-family: 'CarlitoEmbarque', 'Carlito', 'Calibri', 'Segoe UI', Arial, sans-serif; color: #2b2b2b; font-size: 10pt; }}
        .page {{ position: relative; width: 210mm; height: 297mm; overflow: hidden; display: flex; }}

        .sidebar {{ width: 36%; background: linear-gradient(160deg, {FOND_SIDEBAR} 0%, #0a0a0a 100%);
                    color: #eee; padding: 58mm 10mm 10mm 10mm; position: relative;
                    background-image: radial-gradient(rgba(255,255,255,0.04) 1px, transparent 1px),
                    linear-gradient(160deg, {FOND_SIDEBAR} 0%, #0a0a0a 100%);
                    background-size: 14px 14px, 100% 100%; }}
        .avatar-wrap {{ position: absolute; top: 10mm; left: 50%; transform: translateX(-50%);
                        width: 44mm; height: 44mm; border-radius: 50%; overflow: hidden;
                        background: {ACCENT}; border: 5px solid #2a2a2a;
                        box-shadow: 0 5px 16px rgba(0,0,0,0.45), 0 0 0 3px {ACCENT}66; }}
        .avatar-wrap img {{ width: 100%; height: 100%; object-fit: cover; }}

        .badge {{ display: inline-flex; align-items: center; justify-content: center;
                  border-radius: 50%; font-size: 8.5pt; margin-right: 6px; flex-shrink: 0; }}
        .sidebar h3 {{ font-size: 9.8pt; text-transform: uppercase; letter-spacing: 0.5px;
                       background: rgba(255,255,255,0.08); color: white; display: flex;
                       align-items: center; padding: 5px 13px; border-radius: 12px;
                       margin: 18px 0 9px 0; }}
        .sidebar h3:first-of-type {{ margin-top: 4px; }}
        .contact-block .c-item {{ font-size: 9.2pt; margin-bottom: 7px; color: #ccc; }}
        .c-ico {{ display: inline-block; width: 14px; color: {ACCENT}; }}

        .f-item {{ margin-bottom: 10px; }}
        .f-titre {{ font-weight: bold; font-size: 9.5pt; color: white; }}
        .f-etab {{ font-size: 8.8pt; color: #aaa; }}
        .f-date {{ font-size: 8.2pt; color: {ACCENT}; font-weight: bold; }}

        .cert-list {{ margin: 0; padding-left: 14px; font-size: 8.9pt; color: #ccc; line-height: 1.6; }}
        .cert-list li {{ margin-bottom: 6px; }}
        .lang-item {{ margin-bottom: 9px; }}
        .lang-top {{ display: flex; justify-content: space-between; align-items: baseline;
                     font-size: 9.2pt; color: #e4e4e4; margin-bottom: 3px; }}
        .lang-nom {{ font-weight: bold; }}
        .lang-niv {{ color: #9fb3c8; font-size: 8.6pt; }}
        .lang-bar {{ height: 4px; background: #ffffff26; border-radius: 2px; }}
        .lang-fill {{ height: 4px; background: {ACCENT}; border-radius: 2px; }}
        .kpi-item {{ margin-bottom: 8px; }}
        .kpi-num {{ font-size: 15pt; font-weight: bold; color: {ACCENT}; line-height: 1.1; }}
        .kpi-label {{ font-size: 8.3pt; color: #cfcfcf; line-height: 1.3; }}
        .interets {{ line-height: 2; }}
        .int-tag {{ display: inline-block; background: #ffffff14; color: #e6e6e6; border: 1px solid #ffffff2a;
                    padding: 1px 9px; border-radius: 10px; font-size: 8.8pt; margin: 0 4px 4px 0; }}

        .main {{ width: 64%; padding: 10mm 12mm 8mm 12mm; }}
        h2.main-h {{ font-size: 12pt; text-transform: uppercase; letter-spacing: 0.5px;
                     color: #1c1c1c; margin: 0 0 7px 0; display: flex; align-items: center; }}
        .nom-main h1 {{ margin: 0; font-size: 17pt; color: #1c1c1c; font-family: 'SerifEmbarque', 'DejaVu Serif', Georgia, serif; }}
        .nom-main .titre {{ color: {ACCENT}; font-size: 10pt; font-weight: bold; margin: 3px 0 12px 0; }}
        .accroche {{ font-size: 9.2pt; line-height: 1.45; margin-bottom: 9px; color: #333;
                     border-left: 3px solid {ACCENT}55; padding-left: 12px; }}

        .proj-timeline {{ position: relative; border-left: 2px solid {ACCENT}55; padding-left: 16px; margin-left: 3px; }}
        .proj-item {{ margin-bottom: 8px; position: relative; }}
        .proj-dot {{ position: absolute; left: -21px; top: 4px; width: 8px; height: 8px;
                     border-radius: 50%; background: {ACCENT}; box-shadow: 0 0 0 3px white; }}
        .proj-top {{ display: flex; justify-content: space-between; align-items: baseline; }}
        .proj-nom {{ font-weight: bold; font-size: 10pt; color: #1c1c1c; }}
        .proj-date {{ font-size: 8pt; color: {ACCENT}; font-weight: bold; white-space: nowrap; }}
        .proj-desc {{ font-size: 8.7pt; line-height: 1.38; margin: 3px 0 0 0; color: #333; }}

        .comp-bloc {{ margin-bottom: 5px; }}
        .comp-bloc h4 {{ font-size: 8.8pt; margin: 0 0 4px 0; color: #333; }}
        .tags {{ display: flex; flex-wrap: wrap; gap: 3px; }}
        .tag {{ background: #EEF5FB; color: #1c1c1c; padding: 2px 7px;
                border-radius: 10px; font-size: 7.8pt; border: 1px solid {ACCENT}55;
                box-shadow: 0 1px 2px rgba(0,0,0,0.06); }}

        .pf-list {{ margin: 5px 0 0 0; padding-left: 16px; font-size: 9pt; line-height: 1.4; }}

        .stats-row {{ display: flex; gap: 8px; margin: 2px 0 9px 0; }}
        .stat-item {{ flex: 1; text-align: center; background: #F7FAFC; border: 1px solid {ACCENT}55;
                      border-radius: 8px; padding: 6px 6px; }}
        .stat-num {{ font-size: 14pt; font-weight: bold; line-height: 1.1; color: {ACCENT}; }}
        .stat-label {{ font-size: 7pt; color: #555; margin-top: 2px; line-height: 1.25; }}
    </style></head>
    <body><div class="page">
        <div class="sidebar">
            <div class="avatar-wrap"><img src="{photo_src}" alt="Photo"/></div>
            <h3>{_badge(ICON_CONTACT, ACCENT, size="6mm")} Contact</h3>
            {_bloc_contact()}

            <h3>{_badge(ICON_CAP, ACCENT, size="6mm")} Formation</h3>
            {_bloc_formation(d.get("formation"))}

            <h3>{_badge(ICON_AWARD, ACCENT, size="6mm")} Certifications</h3>
            {_bloc_certifications(d.get("certifications"))}

            <h3>{_badge(ICON_GLOBE, ACCENT, size="6mm")} Langues</h3>
            {_bloc_langues(d.get("langues"))}

            <h3>{_badge(ICON_AWARD, ACCENT, size="6mm")} Chiffres clés</h3>
            {_bloc_stats(d.get("stats"))}

            <h3>{_badge(ICON_STAR, ACCENT, size="6mm")} Centres d'intérêt</h3>
            {_bloc_interets(d.get("interets"))}
        </div>
        <div class="main">
            <div class="nom-main">
                <h1>{profil.NOM_COMPLET}</h1>
                <div class="titre">{d.get("titre") or profil.TITRE}</div>
            </div>
            <h2 class="main-h">{_badge(ICON_USER, ACCENT)} À propos</h2>
            <p class="accroche">{d.get("presentation") or profil.PROFIL}</p>

            {_bloc_experiences(d.get("experiences"))}

            {_bloc_experiences(d.get("freelance"), "Freelance", ICON_LAPTOP)}

            <h2 class="main-h">{_badge(ICON_FOLDER, ACCENT)} Projets</h2>
            {_bloc_projets(projets)}

            <h2 class="main-h">{_badge(ICON_CODE, ACCENT)} Compétences</h2>
            {_bloc_competences(d.get("competences"))}

            {points_forts}
        </div>
    </div></body></html>
    """


def tient_sur_une_page(html: str, font_config: FontConfiguration | None = None) -> bool:
    """Le gabarit a une hauteur fixe et COUPE ce qui dépasse : on le mesure donc en
    retirant cette contrainte et en comptant les pages que le contenu demanderait."""
    libre = html.replace("html, body { height: 297mm; margin: 0; }", "html, body { margin: 0; }")
    libre = libre.replace(
        "height: 297mm; overflow: hidden; display: flex;", "min-height: 297mm; display: flex;"
    )
    if libre == html:
        raise RuntimeError("Le gabarit du CV a changé : adapter tient_sur_une_page().")
    return len(HTML(string=libre).render(font_config=font_config).pages) == 1


def choisir_cv(
    projets: list[dict], profil_data: dict | None = None, font_config: FontConfiguration | None = None
) -> tuple[str, int, bool]:
    """Premier niveau de condensation qui tient sur une page : (html, niveau, tient)."""
    html = ""
    for niveau in range(NIVEAU_MAX + 1):
        html = build_cv_html(projets, profil_data, compact=niveau)
        if tient_sur_une_page(html, font_config):
            return html, niveau, True
    return html, NIVEAU_MAX, False


_FONT_CONFIG: FontConfiguration | None = None


def _font_config() -> FontConfiguration:
    """Une seule configuration pour tout le processus : l'enregistrement des polices
    est la partie lente d'un rendu."""
    global _FONT_CONFIG
    if _FONT_CONFIG is None:
        _FONT_CONFIG = FontConfiguration()
    return _FONT_CONFIG


def generate_cv_pdf(
    projets: list[dict], output_path: str, profil_data: dict | None = None
) -> tuple[str, int]:
    """Écrit le CV. Retourne (chemin, niveau de condensation) ; niveau NIVEAU_MAX + 1
    si même le CV le plus court dépasse encore une page."""
    font_config = _font_config()
    html, niveau, tient = choisir_cv(projets, profil_data, font_config)
    if not tient:
        logger.warning("Le CV dépasse une page même condensé : le bas sera coupé.")
        niveau = NIVEAU_MAX + 1
    elif niveau:
        logger.warning("CV condensé au niveau %s pour tenir sur une page.", niveau)
    HTML(string=html).write_pdf(output_path, font_config=font_config)
    return output_path, niveau


def build_cv_pdf(projets: list[dict], output_path: str, profil_data: dict | None = None) -> str:
    return generate_cv_pdf(projets, output_path, profil_data)[0]
