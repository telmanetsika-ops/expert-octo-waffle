"""Recherche quotidienne d'offres de CDD en Île-de-France (LinkedIn + France Travail).

Usage :
  python3 -I chercher_cdd.py [jours] > offres.json
      jours = ancienneté maximale des offres (défaut 1).

Aucune donnée personnelle dans ce fichier : le profil (métiers visés, ville)
est décrit dans PROFIL ci-dessous en termes génériques, et le CV reste dans Gmail.

Sortie : liste JSON triée par score (meilleures d'abord). Pour chaque offre :
  source, id, titre, entreprise, lieu, departement, date, lien, extrait,
  description (LinkedIn seulement), emails (adresses citées dans l'annonce),
  duree_mois, experience_annees, permis, diplome_superieur, temps_partiel,
  hors_profil (raison d'exclusion probable, ou ""), score.
Aucune dépendance externe.
"""
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request

PROFIL = {
    # Métiers correspondant au CV (vente, restauration rapide, accueil, caisse, service client).
    "mots_cles": [
        "cdd vendeuse", "cdd conseillère de vente", "cdd vendeur", "cdd employé polyvalent",
        "cdd équipier restauration", "cdd hôte de caisse", "cdd hôtesse de caisse",
        "cdd hôtesse d'accueil", "cdd agent d'accueil", "cdd employé libre service",
        "cdd conseiller clientèle", "cdd service client", "cdd renfort", "cdd vente prêt-à-porter",
        "cdd employé commercial", "cdd assistant administratif",
    ],
    # Mots du titre qui correspondent au profil (ajoutent des points).
    "titres_ok": r"vend|conseill[eè]re? de vente|conseiller de vente|polyvalent|[ée]quipi|caiss|"
                 r"accueil|h[ôo]te|libre[- ]service|employ[ée]e? commercial|service client|"
                 r"relation client|r[ée]assort|magasin|boutique|restauration|serveu|barista|"
                 r"pr[êe]t[- ][àa][- ]porter|mise en rayon|assistante? administrati",
    # Titres clairement hors profil (métiers qualifiés / encadrement).
    "titres_ko": r"ing[ée]nieur|d[ée]veloppeu|comptable|manager|responsable|directeu|chef |"
                 r"infirmi|m[ée]decin|pharmac|technicien|[ée]lectric|plombi|m[ée]canic|"
                 r"chauffeur|cariste|soudeu|juriste|avocat|auditeur|data|commercial terrain|"
                 r"business developer|cuisinier|boulang|boucher|aide[- ]soignant|"
                 r"auxiliaire de vie|enseignant|professeur|alternan|apprenti|stage|petite enfance|"
                 r"puéricult|atsem|t[ée]l[ée]prospect|t[ée]l[ée]vend|gestionnaire|bilingue|anglais|"
                 r"r[ée]ceptionniste de nuit",
    # Départements les plus proches (94 = domicile) : bonus de proximité.
    "departements_proches": {"94": 3, "77": 2, "75": 2, "93": 2, "91": 1, "92": 0, "95": 0, "78": -1},
}
UA = {"User-Agent": "Mozilla/5.0"}


def lire(url, essais=4):
    for essai in range(essais):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
        except Exception:
            time.sleep(2 + essai * 3)
    return ""


def texte(fragment):
    fragment = re.sub(r"<br ?/?>|</li>|</p>", "\n", fragment or "")
    fragment = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    fragment = re.sub(r"[ \t]+", " ", fragment)
    return re.sub(r"\n\s*\n+", "\n", fragment).strip()


def departement(lieu):
    m = re.search(r"\b(75|77|78|91|92|93|94|95)\b", lieu)
    if m:
        return m.group(1)
    villes = {
        "paris": "75", "créteil": "94", "creteil": "94", "boissy": "94", "vincennes": "94",
        "fontenay": "94", "ivry": "94", "vitry": "94", "thiais": "94", "rungis": "94",
        "saint-maur": "94", "champigny": "94", "chessy": "77", "serris": "77", "marne-la-vall": "77",
        "torcy": "77", "meaux": "77", "melun": "77", "montreuil": "93", "saint-denis": "93",
        "noisy": "93", "bobigny": "93", "évry": "91", "evry": "91", "massy": "91",
        "nanterre": "92", "courbevoie": "92", "boulogne": "92", "versailles": "78", "cergy": "95",
    }
    bas = lieu.lower()
    for v, d in villes.items():
        if v in bas:
            return d
    return ""


def drapeaux(titre, contenu):
    bas = (titre + "\n" + contenu).lower()
    duree = re.search(r"\b(\d{1,2})\s*mois\b", bas)
    exp = re.search(r"(\d{1,2})\s*an(?:s|\(s\)|n[ée]es?)?\s*(?:d['’ ]|minimum|exig|requis|d’exp|d'exp)", bas)
    return {
        "duree_mois": int(duree.group(1)) if duree else None,
        "experience_annees": int(exp.group(1)) if exp and int(exp.group(1)) <= 15 else None,
        "permis": bool(re.search(r"permis (b|de conduire)\s*(exig|oblig|requis|indispensable)", bas)),
        "diplome_superieur": bool(re.search(r"bac\s*\+\s*[3-5]|master|dipl[ôo]me d['’]ing[ée]nieur", bas)),
        "temps_partiel": bool(re.search(r"temps partiel|mi-temps|part[- ]time", bas)),
        "emails": sorted({e.strip(".") for e in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", contenu)
                          if not re.search(r"\.(png|jpe?g|gif|svg)$|linkedin|francetravail|example", e, re.I)}),
    }


def evaluer(o):
    t = o["titre"].lower()
    raison = ""
    if re.search(PROFIL["titres_ko"], t):
        raison = "métier hors profil"
    elif re.search(r"formation|academy|acad[ée]mie|[ée]cole", o["entreprise"].lower()):
        raison = "organisme de formation (pas un vrai CDD)"
    elif re.search(r"\bcdi\b|int[ée]rim|freelance|ind[ée]pendant", t) and "cdd" not in t:
        raison = "pas un CDD"
    elif o["experience_annees"] and o["experience_annees"] >= 3:
        raison = f"{o['experience_annees']} ans d'expérience demandés"
    elif o["diplome_superieur"] and not re.search(PROFIL["titres_ok"], t):
        raison = "diplôme supérieur demandé"
    elif o["permis"]:
        raison = "permis exigé (à vérifier)"
    score = 0
    if re.search(PROFIL["titres_ok"], t):
        score += 5
    score += PROFIL["departements_proches"].get(o["departement"], 0)
    if o["duree_mois"] and 1 <= o["duree_mois"] <= 4:
        score += 2
    if o["emails"]:
        score += 1
    if raison:
        score -= 10
    o["hors_profil"] = raison
    o["score"] = score
    return o


def linkedin(jours):
    offres = {}
    for mot in PROFIL["mots_cles"]:
        for debut in (0, 25):
            url = ("https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?"
                   + urllib.parse.urlencode({"keywords": mot, "location": "Île-de-France",
                                             "f_JT": "T", "f_TPR": f"r{jours * 86400}", "start": debut}))
            page = lire(url)
            blocs = page.split("<li>")[1:]
            for bloc in blocs:
                m = re.search(r"jobPosting:(\d+)", bloc)
                if not m or m.group(1) in offres:
                    continue

                def champ(cls):
                    x = re.search(cls + r"[^>]*>(.*?)</", bloc, re.S)
                    return texte(x.group(1)) if x else ""
                date = re.search(r'datetime="([^"]+)"', bloc)
                offres[m.group(1)] = {
                    "source": "LinkedIn", "id": m.group(1), "titre": champ("base-search-card__title"),
                    "entreprise": champ("base-search-card__subtitle"),
                    "lieu": champ("job-search-card__location"), "date": date.group(1) if date else "",
                    "lien": f"https://www.linkedin.com/jobs/view/{m.group(1)}/",
                }
            if len(blocs) < 10:
                break
            time.sleep(0.5)
    resultat = []
    for o in offres.values():
        if re.search(PROFIL["titres_ko"], o["titre"].lower()):
            o.update(description="", extrait="", departement=departement(o["lieu"]), **drapeaux(o["titre"], ""))
            resultat.append(evaluer(o))
            continue
        page = lire(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{o['id']}")
        m = re.search(r"show-more-less-html__markup[^>]*>(.*?)</div>", page, re.S)
        desc = texte(m.group(1)) if m else ""
        o.update(description=desc[:5000], extrait=desc[:300], departement=departement(o["lieu"]),
                 **drapeaux(o["titre"], desc))
        resultat.append(evaluer(o))
        time.sleep(0.5)
    return resultat


def france_travail(jours):
    emission = 1 if jours <= 1 else 3 if jours <= 3 else 7
    offres = {}
    for mot in PROFIL["mots_cles"]:
        mot = mot.replace("cdd ", "")
        url = ("https://candidat.francetravail.fr/offres/recherche?"
               + urllib.parse.urlencode({"motsCles": mot, "typeContrat": "CDD", "lieux": "11R",
                                         "emission": emission, "offresPartenaires": "true"}))
        page = lire(url)
        for bloc in re.findall(r'<li data-id-offre="([0-9A-Z]+)"(.*?)</li>', page, re.S):
            ident, contenu = bloc
            if ident in offres:
                continue
            titre = re.search(r'media-heading[^>]*>(.*?)</h2>', contenu, re.S)
            sous = re.search(r'class="subtext"[^>]*>(.*?)</p>', contenu, re.S)
            desc = re.search(r'class="description"[^>]*>(.*?)</p>', contenu, re.S)
            contrat = re.search(r'class="contrat[^"]*"[^>]*>(.*?)</p>', contenu, re.S)
            date = re.search(r'class="date"[^>]*>(.*?)</p>', contenu, re.S)
            sous_t = texte(sous.group(1)) if sous else ""
            entreprise, _, lieu = sous_t.rpartition(" - ") if " - " in sous_t else ("", "", sous_t)
            lieu_m = re.search(r"<span>(.*?)</span>", sous.group(1)) if sous else None
            if lieu_m:
                lieu = texte(lieu_m.group(1))
                entreprise = texte(sous.group(1).split("<span>")[0]).rstrip(" -")
            contrat_t = texte(contrat.group(1)) if contrat else ""
            if "CDD" not in contrat_t:
                continue
            extrait = texte(desc.group(1)) if desc else ""
            o = {"source": "France Travail", "id": ident, "titre": texte(titre.group(1)) if titre else "",
                 "entreprise": entreprise.strip(" -\n"), "lieu": lieu, "date": texte(date.group(1)) if date else "",
                 "lien": f"https://candidat.francetravail.fr/offres/recherche/detail/{ident}",
                 "contrat": contrat_t, "extrait": extrait[:300], "description": "",
                 "departement": departement(lieu)}
            o.update(drapeaux(o["titre"], extrait))
            offres[ident] = evaluer(o)
        time.sleep(0.5)
    return list(offres.values())


def main():
    jours = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    offres = linkedin(jours) + france_travail(jours)
    vus, uniques = set(), []
    for o in sorted(offres, key=lambda o: -o["score"]):
        cle = (re.sub(r"\W", "", o["entreprise"].lower()), re.sub(r"\W", "", o["titre"].lower())[:40])
        if cle in vus:
            continue
        vus.add(cle)
        uniques.append(o)
    json.dump(uniques, sys.stdout, ensure_ascii=False, indent=1)
    print(f"{len(uniques)} offres ({sum(1 for o in uniques if not o['hors_profil'])} dans le profil, "
          f"{sum(1 for o in uniques if o['emails'] and not o['hors_profil'])} avec e-mail)", file=sys.stderr)


if __name__ == "__main__":
    main()
