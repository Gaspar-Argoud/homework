"""Generate a plain HTML vocabulary reference from the actual ontology and examples."""
from pathlib import Path
import sys, html, json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validate import I, EX, ROOT
from rdflib import Graph, RDF, RDFS, OWL, BNode

schema=Graph()
for f in sorted((ROOT/'ontology').glob('*.ttl')):schema.parse(f)
examples=Graph().parse(ROOT/'results/inferred.ttl')
for p,n in [('i',I),('ex',EX),('owl',OWL),('rdfs',RDFS)]:examples.bind(p,n,replace=True)

def esc(s):return html.escape(str(s))
def short(u):
    return u.n3(examples.namespace_manager)
def example(term,kind):
    triples=examples.triples((None,RDF.type,term)) if kind==OWL.Class else examples.triples((None,term,None))
    found=[t for t in triples if not any(isinstance(x,BNode) for x in t)]
    found.sort(key=lambda t:(t[0]==t[2],str(t)))
    return ' '.join(short(x) for x in found[0])+' .' if found else None

parts=['''<!doctype html><html lang="fr"><meta charset="utf-8">
<title>KRR - Modélisation d’un atelier industriel</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:32px auto;padding:0 16px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #aaa;padding:7px;text-align:left;vertical-align:top}code,pre{font-size:13px;overflow-wrap:anywhere;white-space:pre-wrap}h2{margin-top:2em}</style>
<h1>Modélisation d’un atelier industriel</h1>
<p>Frédéric Dardinier et Gaspar Argoud — KRR, 2026–2027</p>
<p>Le modèle sépare l’équipement, ses fonctions permanentes, les régions spatiales, le temps, les événements et les itinéraires. Les ontologies ne contiennent pas les robots ou les lieux du scénario : ces individus sont dans <a href="instances.ttl">instances.ttl</a>, qui conserve les triplets de l’exemple IT’m Factory et les complète.</p>
<h2>Utilisation</h2><pre>python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python validate.py
python -m unittest discover -s tests</pre>
<p>Le programme charge les six modules locaux, vérifie les données avec SHACL, applique OWL-RL et les règles SPARQL jusqu’au point fixe, puis exécute les questions de compétence. Les sorties sont dans <code>results/</code>. Le graphe inféré est un résultat calculé. Il contient déjà les six modules.</p>
<h2>Choix et limites</h2>
<ul>
<li><b>Fonction et action :</b> une fonction est une capacité persistante ; une action en est une invocation datée. Elles ne sont pas confondues. Les préconditions sont des conditions requises, pas des faits considérés comme vrais. Un effet est déduit seulement lorsque le succès est explicitement décrit, et reste rattaché à l’action.</li>
<li><b>État dans le temps :</b> la position d’un outil et sa disponibilité sont portées par un événement ToolPlacement borné dans le temps. La requête recherche une disponibilité explicitement vraie, au lieu de conclure qu’un outil est libre faute d’information. Des observations contradictoires doivent être résolues par la source ; ce modèle ne définit pas de priorité entre sources.</li>
<li><b>Temps incomplet :</b> les bornes d’un intervalle peuvent manquer. Les relations relatives déjà connues restent exploitables, notamment la transitivité de before et sa composition avec meets. Les comparaisons de bornes et les inverses couvrent les 13 relations d’Allen. Les chaînes OWL matérialisent les compositions à conclusion unique. La table complète conserve les cellules à plusieurs issues possibles.</li>
<li><b>Espace :</b> partOf est transitive et contains son inverse. Les relations de frontière, d’intersection d’intérieurs et de disjonction sont distinguées. Le module expose les huit relations RCC8 et leurs inverses. Les compositions à conclusion unique sont des chaînes OWL. Les relations à plusieurs issues possibles figurent dans la table sans assertion arbitraire. Le modèle part d’observations topologiques et ne calcule pas la géométrie.</li>
<li><b>Plans et observations :</b> un itinéraire est un plan ; seuls les Visit décrivent les lieux effectivement visités. Les indices ordonnent les visites et les segments. Pour un déplacement dont la séquence de visites est complète, la première et la dernière indiquent les lieux de départ et d’arrivée. La position et la co-présence interrogent uniquement les visites observées.</li>
<li><b>Conflit potentiel :</b> deux agents explicitement différents, des régions identiques ou reconnues comme intersectantes, et des intervalles qui se recouvrent suffisent pour signaler un risque. Les intervalles sont [début, fin) : deux bornes qui se touchent ne suffisent pas. Le croisement spatial peut également être déduit pour des plans séparés dans le temps. L’alerte porte sur la co-occupation de régions à la granularité du modèle.</li>
<li><b>Manutention :</b> SHACL contrôle le lieu d’une prise réussie, les prises concurrentes, le lien entre prise et dépôt et le lieu du dépôt. Les règles produisent les effets pour les mouvements observés entre une prise et son dépôt. Ce contrôle suppose une trace de manutention renseignée, avec des instants connus et des visites ordonnées.</li>
<li><b>Monde ouvert :</b> l’absence de conflit déduit ne démontre pas la sécurité. Des coordonnées, une relation spatiale ou une borne manquantes peuvent empêcher une conclusion. Des noms différents ne prouvent pas une différence d’individus ; la règle utilise owl:differentFrom.</li>
<li><b>Axiomes et validation :</b> OWL décrit le sens et permet des inférences. Une cardinalité OWL ne vérifie pas à elle seule la présence d’une donnée : SHACL vérifie acteurs, indices et références, bornes invalides et cycles de containment. OWL-RL est utilisé pour le calcul ; aucun contrôle complet de cohérence OWL-DL n’est revendiqué.</li>
</ul>
<h2>Questions de compétence</h2>
<p><a href="queries/01-available-tools.rq">Outils disponibles</a> : à 10:02 UTC dans rack, la clé spanner est trouvée dans rackBay, sous-partie de rack ; la perceuse marquée indisponible est exclue. Changer les VALUES de la requête pour un autre lieu ou instant.</p>
<p><a href="queries/02-visited-places.rq">Lieux visités</a> : move1 a visité rack, crossing, puis workshop. Le tri porte sur visitIndex, pas sur les identifiants des lieux.</p>
<p><a href="queries/03-conflict-evidence.rq">Conflit et justification</a> : routeA et routeB occupent crossing pendant des intervalles recouvrants. routeLater passe plus tard ; routeDisjoint utilise une région disjointe ; routeTouch ne partage qu’une borne avec routeA. Le résultat conserve les segments, régions et intervalles qui justifient le risque.</p>
<p><a href="queries/04-robot-location.rq">Position du robot</a> à 10:02 UTC : robot1 se trouve dans crossing.</p>
<p><a href="queries/05-events-before-move.rq">Événements précédents</a> : preflight se termine avant le départ de robot1 vers workshop. Un événement exactement à l’heure de départ est exclu de la précédence stricte.</p>
<p><a href="queries/06-machine-functions.rq">Machines capables de transporter</a> : la station Bosch APAS et les deux robots offrent carry.</p>
<p><a href="queries/07-colocated-robots.rq">Robots au même endroit au même moment</a> : robot1 et robot2 ont des visites observées qui se recouvrent dans crossing.</p>
<h2>Axiomes et règles</h2>
<p>Le modèle contient des sous-classes, domaines et portées, une disjonction entre fonction et événement, des inverses, des propriétés transitives et symétriques, des restrictions existentielles et de cardinalité, et des chaînes de propriétés. Par exemple : hasComponent ∘ offersFunction → offersFunction ; realizesFunction ∘ requires → requiresState. Les règles SPARQL ajoutent les comparaisons de dates, les départs et arrivées, le risque entre routes, les connexions entre machines et les effets de manutention.</p>
<p>Les règles sont dans <a href="rules/01-intervals.rq">01-intervals</a>, <a href="rules/02-allen.rq">02-allen</a>, <a href="rules/03-conflicts.rq">03-conflicts</a> <a href="rules/04-effects.rq">04-effects</a>, <a href="rules/05-observed-movement.rq">05-observed-movement</a>, <a href="rules/06-connections.rq">06-connections</a> et <a href="rules/07-payload.rq">07-payload</a>. Les tables <a href="calculus/allen-composition.tsv">Allen</a> et <a href="calculus/rcc8-composition.tsv">RCC8</a> servent de référence pour les compositions. Elles doivent être exécutées après les axiomes : elles ne sont pas automatiquement des règles GraphDB. Le script fourni les exécute sans serveur ni accès réseau.</p>
<h2>Vocabulaire et exemples</h2>
<p>Préfixes des exemples : <code>i: &lt;https://example.org/industrial/&gt;</code> et <code>ex: &lt;https://example.org/industrial/example/&gt;</code>. Les autres préfixes sont ceux des fichiers Turtle. La section finale du fichier d’instances contient des conséquences reproductibles, recopiées pour illustrer explicitement chaque terme. Les tests les retirent avant de vérifier les déductions.</p>''']
terms=[]
for module in ['machines','functions','places','time','events','itineraries']:
    parts.append(f'<h3>{module} — <a href="ontology/{module}.ttl">Turtle</a></h3><table><tr><th>Terme</th><th>Définition et contraintes</th><th>Exemple</th></tr>')
    for term in sorted(schema.subjects(RDFS.isDefinedBy,I['ontology/'+module]),key=str):
        kind=next(schema.objects(term,RDF.type));ex=example(term,kind)
        if not ex:raise RuntimeError('Missing example: '+str(term))
        constraints=[]
        for pred in [RDFS.subClassOf,RDFS.domain,RDFS.range,OWL.inverseOf,OWL.disjointWith]:
            for val in schema.objects(term,pred):
                if not isinstance(val,BNode):constraints.append(short(pred)+' '+short(val))
        for typ in [OWL.SymmetricProperty,OWL.TransitiveProperty]:
            if (term,RDF.type,typ) in schema:constraints.append(short(typ))
        label=next(schema.objects(term,RDFS.label));comment=next(schema.objects(term,RDFS.comment))
        parts.append(f'<tr id="{esc(str(term).split("/")[-1])}"><td><code>{esc(short(term))}</code><br>{esc(label)}</td><td>{esc(comment)}<br><small>{esc(" ; ".join(constraints))}</small></td><td><code>{esc(ex)}</code></td></tr>')
        terms.append(str(term))
    parts.append('</table>')
parts.append('''<h2>Vérification et provenance</h2>
<p>Les tests couvrent les six questions de compétence et la couverture explicite du vocabulaire, le conflit avec ses preuves et ses contre-exemples, le temps partiel, les effets limités aux actions réussies, les erreurs de bornes, les indices dupliqués et les cycles spatiaux. Les résultats sont reproductibles avec les commandes ci-dessus.</p>
<p>Sources : <a href="https://www.emse.fr/~zimmermann/Teaching/KRR/Homework/">sujet d’Antoine Zimmermann</a> et <a href="https://ci.mines-stetienne.fr/kg/">exemple IT’m Factory</a>, consultés le 14 novembre 2026. La copie de l’exemple fourni est dans <code>sources/itm-factory-original.ttl</code>. Les machines d’origine sont réutilisées avec leurs URI ; les robots, outils, visites et horaires ajoutés sont des exemples fictifs.</p>
<p>Aide utilisée : préparation et vérification du modèle, des requêtes et des tests avec une IA (Codex). Les anciennes données de tutoriel GraphDB restent séparées de ce rendu.</p>
</html>''')
(ROOT/'index.html').write_text('\n'.join(parts))
print('Documented',len(terms),'terms with labels, comments and examples')
