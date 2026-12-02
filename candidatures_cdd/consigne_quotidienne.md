# Candidatures CDD — consigne de l'exécution quotidienne

Les informations personnelles (nom, téléphone, adresse e-mail, ville) sont données
dans le message de la tâche planifiée, pas dans ce dépôt public. Ne les écris
jamais dans le dépôt et ne pousse aucun fichier.

Réponds en français, au féminin pour la candidate.

## 0. Préparer
- Dossier : `candidatures_cdd/` de ce dépôt. S'il manque :
  `git fetch origin claude/relaxed-dijkstra-5ekqjv && git checkout FETCH_HEAD -- candidatures_cdd`.
- Vérifie que Gmail répond (`search_threads` avec `in:sent newer_than:1d`). S'il est refusé,
  fais quand même la recherche, n'envoie rien, et termine en disant qu'il faut reconnecter
  Gmail sur https://claude.ai/customize/connectors.
- CV : cherche dans Gmail `subject:"CV pour candidatures CDD" has:attachment` (le plus récent),
  sinon `filename:pdf CV <Nom>`. Télécharge la pièce jointe PDF (download_gmail_attachment)
  dans ton répertoire temporaire. Sans CV, n'envoie aucune candidature et signale-le dans le rapport.

## 1. Chercher
`python3 -I candidatures_cdd/chercher_cdd.py 1 > <tmp>/offres.json` (environ 10 minutes).
Si l'outil Indeed (`search_jobs`) est disponible, cherche aussi « CDD vendeuse / hôtesse de caisse /
employée polyvalente / hôtesse d'accueil » en Île-de-France publiés depuis 1 jour, et ajoute ces
offres à la liste (sans les envoyer si elles ne donnent pas d'adresse e-mail).

## 2. Envoyer (au plus 5 candidatures par jour)
Candidates : offres avec `hors_profil` vide ET au moins une adresse dans `emails`.
Pour chacune, avant d'envoyer :
- Lis la description en entier. N'envoie que si le poste correspond vraiment au CV (métiers
  listés dans le message de la tâche planifiée) et que rien
  d'indispensable ne manque (diplôme, langue, permis, expérience longue).
- L'adresse doit servir aux candidatures d'après le texte (« envoyez votre CV à… »).
  Pas d'adresse no-reply, support, RGPD/privacy, ou d'un autre service.
- Pas de doublon : `in:sent to:<adresse> newer_than:180d` et
  `in:sent subject:Candidature "<entreprise>" newer_than:60d` doivent être vides.
- Si l'annonce demande autre chose (lettre de motivation détaillée, formulaire, questions),
  n'envoie pas : mets l'offre dans le rapport.

E-mail (send_message, texte simple, CV en pièce jointe avec son nom de fichier d'origine) :
- Objet : `Candidature – <intitulé du poste> (CDD) – <Prénom Nom>`
- Corps :

```
Madame, Monsieur,

Je vous propose ma candidature pour le poste de <intitulé> en CDD<, à <ville>> que j'ai vu sur <LinkedIn / France Travail>.

<Phrase sur l'expérience, donnée dans le message de la tâche planifiée>

Vous trouverez mon CV en pièce jointe. Je serais heureuse d'échanger avec vous lors d'un entretien.

Bien cordialement,

<Prénom Nom>
<Téléphone>
```
Adapte une seule phrase à l'offre si c'est utile (ex. « le prêt-à-porter » pour une boutique de mode),
sans rien inventer qui ne soit pas dans le CV.

## 3. Réponses des recruteurs
Cherche `newer_than:2d -in:sent -category:promotions -category:social (candidature OR entretien OR CDD OR CV)`.
Lis chaque message d'un recruteur. Ne réponds jamais à un recruteur : résume-le dans le rapport,
avec une proposition de réponse courte quand il y a une demande d'entretien ou d'appel.

## 4. Rapport (un e-mail à la candidate elle-même, objet « Candidatures CDD – <JJ/MM> »)
1. Réponses de recruteurs reçues (en premier).
2. Candidatures envoyées aujourd'hui (entreprise, poste, lieu, adresse, lien).
3. Les 15 meilleures offres sans e-mail, à faire en quelques clics : poste – entreprise – ville – lien.
   Mets d'abord celles du 94, 77, 75 et 93 et les CDD courts (1 à 4 mois).
4. Une ligne sur ce qui n'a pas marché (Gmail, CV introuvable, site injoignable), s'il y a lieu.
Termine ta session par le même résumé, en quelques lignes.
