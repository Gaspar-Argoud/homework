"""Write the local ontology modules; examples and rules remain separate files."""
from pathlib import Path
import csv
from rdflib import Graph, Namespace, URIRef, BNode, Literal, RDF, RDFS, OWL, XSD
from rdflib.collection import Collection

ROOT = Path(__file__).resolve().parents[1]
E = Namespace('https://example.org/industrial/')
modules = {}
for name in ('machines', 'functions', 'places', 'time', 'events', 'itineraries'):
    g = Graph()
    for prefix, ns in [('i', E), ('owl', OWL), ('rdfs', RDFS), ('xsd', XSD)]: g.bind(prefix, ns)
    iri = E['ontology/' + name]
    g.add((iri, RDF.type, OWL.Ontology))
    g.add((iri, RDFS.label, Literal(name.capitalize(), lang='en')))
    g.add((iri, OWL.versionInfo, Literal('1.0.0')))
    modules[name] = g

def term(module, name, kind, label, comment, parent=None, domain=None, range=None):
    g = modules[module]; u = E[name]
    g.add((u, RDF.type, kind)); g.add((u, RDFS.label, Literal(label, lang='en')))
    g.add((u, RDFS.comment, Literal(comment, lang='en')))
    g.add((u, RDFS.isDefinedBy, E['ontology/' + module]))
    if parent: g.add((u, RDFS.subClassOf, E[parent]))
    if domain: g.add((u, RDFS.domain, E[domain]))
    if range: g.add((u, RDFS.range, range if isinstance(range, URIRef) else E[range]))
    return u

def cls(m,n,label,comment,parent=None):return term(m,n,OWL.Class,label,comment,parent=parent)
def obj(m,n,label,comment,domain=None,range=None):return term(m,n,OWL.ObjectProperty,label,comment,domain=domain,range=range)
def dat(m,n,label,comment,domain,range):return term(m,n,OWL.DatatypeProperty,label,comment,domain=domain,range=range)
def chain(m,out,*parts):
    head=BNode();Collection(modules[m],head,[E[p] for p in parts]);modules[m].add((E[out],OWL.propertyChainAxiom,head))
def restriction(m,c,p,target,cardinality=False):
    g=modules[m];b=BNode();g.add((b,RDF.type,OWL.Restriction));g.add((b,OWL.onProperty,E[p]))
    if cardinality:
        g.add((b,OWL.qualifiedCardinality,Literal(1,datatype=XSD.nonNegativeInteger)));g.add((b,OWL.onClass,E[target]))
    else:g.add((b,OWL.someValuesFrom,E[target]))
    g.add((E[c],RDFS.subClassOf,b))

cls('machines','Device','Device','Physical equipment of an industrial facility.')
cls('machines','Machine','Machine','Device that offers a persistent function.', 'Device')
cls('machines','Robot','Robot','Machine able to act as an agent.', 'Machine')
cls('machines','Tool','Tool','Equipment that can be used to perform a task.', 'Device')
cls('machines','ProductionLine','Production line','Composite industrial system.', 'Device')
obj('machines','hasComponent','has component','Equipment composition; includes indirect components.','Device','Device')
modules['machines'].add((E.hasComponent,RDF.type,OWL.TransitiveProperty))
obj('machines','installedAt','installed at','Static installation location; not the changing position of a mobile robot.','Device','Place')
obj('machines','offersFunction','offers function','Persistent capability offered by a device or its component.','Device','Function')
chain('machines','offersFunction','hasComponent','offersFunction')
restriction('machines','Machine','offersFunction','Function')
modules['machines'].add((E.Robot,RDFS.subClassOf,E.Agent))
ssn=Namespace('http://www.w3.org/ns/ssn/')
modules['machines'].add((ssn.hasSubSystem,RDFS.subPropertyOf,E.hasComponent))

cls('functions','Function','Function','Persistent capability; distinct from a dated execution event.')
cls('functions','TransportFunction','Transport function','Capability to move an item.', 'Function')
cls('functions','ManufacturingFunction','Manufacturing function','Capability to transform a workpiece.', 'Function')
obj('functions','realizesFunction','realizes function','Action invocation of a persistent capability.','Action','Function')
obj('functions','requires','requires','Condition specified by a function; not assumed to hold.','Function','StateAssertion')
obj('functions','yields','yields','Expected state on successful execution; failure does not establish it.','Function','StateAssertion')
modules['functions'].add((E.Function,OWL.disjointWith,E.Event))

cls('places','Place','Place','Spatial region at the granularity chosen for the facility.')
for name,label in [('Warehouse','Warehouse'),('Workshop','Workshop'),('Corridor','Corridor')]:
    cls('places',name,label,label+' region.', 'Place')
obj('places','partOf','part of','Spatial containment, including indirect containment.','Place','Place')
obj('places','contains','contains','Inverse of spatial partOf.','Place','Place')
modules['places'].add((E.partOf,RDF.type,OWL.TransitiveProperty));modules['places'].add((E.partOf,OWL.inverseOf,E.contains))
for n,l,c in [('spatialIntersects','spatially intersects','Regions have overlapping interiors; this groups several RCC8 base relations.'),('spatialDisjoint','spatially disjoint','Regions have no common points.'),('adjacentTo','adjacent to','Regions share a boundary but not their interiors.')]:
    obj('places',n,l,c,'Place','Place');modules['places'].add((E[n],RDF.type,OWL.SymmetricProperty))
chain('places','spatialIntersects','contains','spatialIntersects')

cls('time','TemporalEntity','Temporal entity','Instant or interval used to date an observation or event.')
cls('time','Instant','Instant','Punctual temporal entity.', 'TemporalEntity')
cls('time','Interval','Interval','Non-empty time extent; numeric comparison uses half-open intervals [begin,end). Missing bounds remain unknown.', 'TemporalEntity')
modules['time'].add((E.Instant,OWL.disjointWith,E.Interval))
dat('time','timeValue','time value','Timestamp of a punctual entity.','Instant',XSD.dateTime)
dat('time','begin','begin','Known inclusive start; optional for partially described intervals.','Interval',XSD.dateTime)
dat('time','end','end','Known exclusive end; optional for partially described intervals.','Interval',XSD.dateTime)
for name,label,comment in [('before','before','Strict precedence: one interval ends before the other starts.'),('meets','meets','One interval ends exactly when the other begins.'),('overlaps','overlaps','Allen overlap: a.begin < b.begin < a.end < b.end.'),('during','during','Strict interval inclusion: b.begin < a.begin and a.end < b.end.'),('timeIntersects','temporally intersects','Non-empty overlap of half-open intervals; touching endpoints alone do not overlap.')]:
    obj('time',name,label,comment,'Interval','Interval')
modules['time'].add((E.before,RDF.type,OWL.TransitiveProperty));modules['time'].add((E.timeIntersects,RDF.type,OWL.SymmetricProperty))

cls('events','Agent','Agent','Entity capable of acting; does not imply a human identity.')
cls('events','Event','Event','Occurrence linking time, place, actors and equipment.')
cls('events','Action','Action','Event performed by one actor.', 'Event')
cls('events','Movement','Movement','Action with actual visits and optionally a planned itinerary.', 'Action')
cls('events','Transfer','Transfer','Loading or unloading action.', 'Action')
cls('events','Visit','Visit','Actual occupation of a place during a movement.', 'Event')
cls('events','StateAssertion','State assertion','Contextual state description; never a timeless fact about a moving object.')
cls('events','ToolPlacement','Tool placement','Time-scoped tool location and explicitly reported availability.', 'Event')
obj('events','hasActor','has actor','Actor responsible for an action.','Action','Agent')
obj('events','occursDuring','occurs during','Interval bounding an event.','Event','Interval')
obj('events','occursAt','occurs at','Instant of a punctual event.','Event','Instant')
obj('events','atPlace','at place','Region in which this occurrence takes place.','Event','Place')
obj('events','hasVisit','has visit','Actual visit belonging to a movement.','Movement','Visit')
dat('events','visitIndex','visit index','One-based order of visits within one movement.','Visit',XSD.positiveInteger)
obj('events','placedTool','placed tool','Tool concerned by an availability observation.','ToolPlacement','Tool')
dat('events','available','available','Explicit observation, not inferred from the absence of a reservation.','ToolPlacement',XSD.boolean)
obj('events','ofEntity','of entity','Device described by a state assertion.','StateAssertion','Device')
dat('events','stateName','state name','State value, such as loaded or empty.','StateAssertion',XSD.string)
dat('events','succeeded','succeeded','Explicit execution outcome; absence is not success.','Action',XSD.boolean)
obj('events','requiresState','requires state','Required condition of an action, not proof that it holds.','Action','StateAssertion')
obj('events','expectsState','expects state','Expected effect of an action, conditional on success.','Action','StateAssertion')
obj('events','establishesState','establishes state','Effect justified by an explicitly successful action; scoped to that occurrence.','Action','StateAssertion')
chain('events','requiresState','realizesFunction','requires');chain('events','expectsState','realizesFunction','yields')
restriction('events','Action','hasActor','Agent',True)
restriction('events','Visit','atPlace','Place',True)
restriction('events','ToolPlacement','placedTool','Tool',True)

cls('itineraries','Itinerary','Itinerary','Planned route; it does not prove the robot actually visited its places.')
cls('itineraries','Leg','Leg','Planned occupation of a route segment during an interval.')
obj('itineraries','usesItinerary','uses itinerary','Route associated with a movement; observations remain separate.','Movement','Itinerary')
obj('itineraries','assignedTo','assigned to','Agent expected to follow an itinerary.','Itinerary','Agent')
obj('itineraries','hasLeg','has leg','Ordered segment of an itinerary.','Itinerary','Leg')
obj('itineraries','traverses','traverses','Occupied spatial region of a leg.','Leg','Place')
obj('itineraries','legInterval','leg interval','Planned occupancy interval of a leg.','Leg','Interval')
dat('itineraries','legIndex','leg index','One-based leg order within an itinerary.','Leg',XSD.positiveInteger)
obj('itineraries','potentialConflictWith','potential conflict with','Different agents may occupy a common region at overlapping times. This is not a proved physical collision.','Itinerary','Itinerary')
modules['itineraries'].add((E.potentialConflictWith,RDF.type,OWL.SymmetricProperty))
restriction('itineraries','Leg','traverses','Place',True)
restriction('itineraries','Leg','legInterval','Interval',True)

# Extensions to the original six-module model.
def pair(module, left, right, domain, descriptions):
    for name, description in zip((left, right), descriptions):
        if (E[name], RDF.type, OWL.ObjectProperty) not in modules[module]:
            obj(module, name, name, description, domain, domain)
    relation = (E[left], RDF.type, OWL.SymmetricProperty) if left == right else (
        E[left], OWL.inverseOf, E[right])
    modules[module].add(relation)

for left, right, descriptions in [
    ('before','after',('Ends before the other starts.','Starts after the other ends.')),
    ('meets','metBy',('Ends when the other starts.','Starts when the other ends.')),
    ('overlaps','overlappedBy',('Overlaps the start of the other.','Overlaps the end of the other.')),
    ('starts','startedBy',('Same start and earlier end.','Same start and later end.')),
    ('during','containsInterval',('Strictly inside the other interval.','Strictly contains the other interval.')),
    ('finishes','finishedBy',('Later start and same end.','Earlier start and same end.')),
    ('equalTime','equalTime',('Same endpoints, without identifying the RDF resources.',)*2),
]:
    pair('time', left, right, 'Interval', descriptions)
    if left not in {'before', 'meets'}:
        for predicate in {left, right}:
            modules['time'].add((E[predicate], RDFS.subPropertyOf, E.timeIntersects))

for left, right, descriptions in [
    ('rccDC','rccDC',('Disconnected regions, with no common point.',)*2),
    ('rccEC','rccEC',('Regions touch at their boundaries while their interiors are disjoint.',)*2),
    ('rccPO','rccPO',('Interiors intersect and neither region contains the other.',)*2),
    ('rccTPP','rccTPPI',('Proper part meeting the outer boundary.','Contains a proper part meeting its boundary.')),
    ('rccNTPP','rccNTPPI',('Proper part strictly inside the outer boundary.','Contains a proper part strictly in its interior.')),
    ('rccEQ','rccEQ',('Regions with identical spatial extent.',)*2),
]:
    pair('places', left, right, 'Place', descriptions)
for old, new in [('adjacentTo','rccEC'), ('spatialDisjoint','rccDC')]:
    modules['places'].add((E[old], OWL.equivalentProperty, E[new]))
for name in ('rccTPP', 'rccNTPP'):
    modules['places'].add((E[name], RDFS.subPropertyOf, E.partOf))
for name in ('rccPO','rccTPP','rccTPPI','rccNTPP','rccNTPPI','rccEQ'):
    modules['places'].add((E[name], RDFS.subPropertyOf, E.spatialIntersects))

rcc_names = dict(dc='rccDC', ec='rccEC', po='rccPO', tpp='rccTPP', tppi='rccTPPI',
                 ntpp='rccNTPP', ntppi='rccNTPPI', equalRegion='rccEQ')
for module, table, names in [
    ('time', 'allen', {'contains': 'containsInterval'}),
    ('places', 'rcc8', rcc_names),
]:
    with (ROOT/'calculus'/f'{table}-composition.tsv').open() as source:
        for row in csv.DictReader(source, delimiter='\t'):
            outcomes = row['allowed'].split()
            if len(outcomes) == 1:
                raw = [outcomes[0], row['first'], row['second']]
                result, first, second = [names.get(name, name) for name in raw]
                if result == first == second:
                    modules[module].add((E[result], RDF.type, OWL.TransitiveProperty))
                else:
                    chain(module, result, first, second)

cls('machines', 'ConnectionPoint', 'Connection point', 'Interface belonging to a device.')
cls('machines', 'InputArea', 'Input area', 'Interface accepting material.', 'ConnectionPoint')
cls('machines', 'OutputArea', 'Output area', 'Interface delivering material.', 'ConnectionPoint')
cls('machines', 'Connection', 'Connection', 'Directed physical connection between two interfaces.')
obj('machines', 'hasPoint', 'has connection point', 'An interface of a device.', 'Device', 'ConnectionPoint')
obj('machines', 'fromPoint', 'from point', 'Source interface of the connection.', 'Connection', 'ConnectionPoint')
obj('machines', 'toPoint', 'to point', 'Destination interface of the connection.', 'Connection', 'ConnectionPoint')
obj('machines', 'directlyFeeds', 'directly feeds', 'Machines linked from an output interface to an input interface.', 'Machine', 'Machine')

cls('machines', 'Payload', 'Payload', 'Movable object that a robot can carry.')
cls('events', 'Pick', 'Pick', 'Successful or attempted collection of a payload.', 'Transfer')
cls('events', 'Release', 'Release', 'Successful or attempted deposit of a payload.', 'Transfer')
cls('events', 'PayloadPlacement', 'Payload placement', 'An observation of a payload at a place.', 'Event')
obj('events', 'payload', 'payload', 'Object involved in the occurrence.', 'Event', 'Payload')
obj('events', 'releasesPick', 'releases pick', 'Earlier pick of this payload by the actor of the release.', 'Release', 'Pick')
obj('events', 'carries', 'carries', 'Payload held during the observed movement.', 'Movement', 'Payload')
obj('events', 'leavesPayloadAt', 'leaves payload at', 'Location of the payload just after a completed move or a valid release.', 'Action', 'Place')
obj('events', 'availableAfterReleaseAt', 'available after release at',
    'Place at which a completed release makes the payload available again.', 'Release', 'Place')
obj('events', 'startsAt', 'starts at', 'Location of the first observed visit of this movement.', 'Movement', 'Place')
obj('events', 'endsAt', 'ends at', 'Location of the last observed visit of this movement.', 'Movement', 'Place')
obj('itineraries', 'crosses', 'spatially crosses', 'The plans share or have intersecting route regions.', 'Itinerary', 'Itinerary')
modules['itineraries'].add((E.crosses, RDF.type, OWL.SymmetricProperty))
modules['itineraries'].add((E.potentialConflictWith, RDFS.subPropertyOf, E.crosses))

for name,g in modules.items():g.serialize(ROOT/'ontology'/f'{name}.ttl',format='turtle')
g=Graph();g.bind('owl',OWL);u=E['ontology'];g.add((u,RDF.type,OWL.Ontology))
for name in modules:g.add((u,OWL.imports,E['ontology/'+name]))
g.serialize(ROOT/'ontology.ttl',format='turtle')
print('Written six ontology modules')
