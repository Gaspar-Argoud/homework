"""Behavioral checks of the competency questions and important non-inferences."""
import sys
from pathlib import Path
import unittest
from rdflib import Graph, Literal, RDF, OWL, XSD, URIRef
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validate import load, check, reason, I, EX, ROOT

def illustrative_triples():
    source = (ROOT / 'instances.ttl').read_text()
    assertions, illustrations = source.split('# Derived illustrations (also reproducible by the rules)')
    prefixes = '\n'.join(line for line in assertions.splitlines() if line.startswith('@prefix'))
    return Graph().parse(data=prefixes + illustrations, format='turtle')


class ModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = load()
        cls.illustrations = illustrative_triples()
        for triple in cls.illustrations:
            source.remove(triple)
        cls.graph = reason(source)

    def test_asserted_and_inferred_data_validate(self):
        self.assertTrue(check(load())[0]);self.assertTrue(check(self.graph)[0])

    def test_tools_use_location_hierarchy_and_explicit_availability(self):
        rows=list(self.graph.query((ROOT/'queries/01-available-tools.rq').read_text()))
        self.assertEqual([(EX.spanner,EX.rackBay)],[(r.tool,r.place) for r in rows])

    def test_actual_visits_are_ordered(self):
        rows=list(self.graph.query((ROOT/'queries/02-visited-places.rq').read_text()))
        self.assertEqual([EX.rack,EX.crossing,EX.workshop],[r.place for r in rows])

    def test_conflict_requires_space_time_and_distinct_actors(self):
        self.assertIn((EX.routeA,I.potentialConflictWith,EX.routeB),self.graph)
        self.assertIn((EX.routeB,I.potentialConflictWith,EX.routeA),self.graph)
        for route in (EX.routeLater,EX.routeDisjoint,EX.routeTouch,EX.routeA):
            self.assertNotIn((EX.routeA,I.potentialConflictWith,route),self.graph)
        rows=list(self.graph.query((ROOT/'queries/03-conflict-evidence.rq').read_text()))
        self.assertEqual(1,len(rows))
        self.assertEqual((EX.routeA,EX.routeB),(rows[0].a,rows[0].b))

    def test_relative_time_works_without_absolute_dates(self):
        self.assertIn((EX.unknownA,I.before,EX.unknownC),self.graph)
        self.assertNotIn((EX.unknownA,I.timeIntersects,EX.unknownB),self.graph)

    def test_numeric_allen_relations_and_inverses(self):
        for triple in [(EX.aTime,I.before,EX.later),
                       (EX.firstVisitTime,I.meets,EX.aTime),
                       (EX.aTime,I.overlaps,EX.bTime),
                       (EX.aTime,I.during,EX.window),
                       (EX.window,I.containsInterval,EX.aTime),
                       (EX.firstVisitTime,I.starts,EX.move1Time),
                       (EX.move1Time,I.startedBy,EX.firstVisitTime),
                       (EX.lastVisitTime,I.finishes,EX.move1Time),
                       (EX.move1Time,I.finishedBy,EX.lastVisitTime)]:
            self.assertIn(triple,self.graph)

    def test_effects_require_explicit_success(self):
        self.assertIn((EX.load,I.requiresState,EX.empty),self.graph)
        self.assertIn((EX.load,I.establishesState,EX.loaded),self.graph)
        self.assertNotIn((EX.failedLoad,I.establishesState,EX.loaded),self.graph)

    def test_invalid_interval_is_rejected(self):
        g=load();g.set((EX.aTime,I.end,Literal('2026-11-16T09:59:00Z',datatype=XSD.dateTime)))
        self.assertFalse(check(g)[0])

    def test_duplicate_visit_order_is_rejected(self):
        g=load();g.set((EX.v2,I.visitIndex,Literal(1,datatype=XSD.positiveInteger)))
        self.assertFalse(check(g)[0])

    def test_containment_cycle_is_rejected(self):
        g=load();g.add((EX.factory,I.partOf,EX.rack));self.assertFalse(check(g)[0])

    def test_missing_actor_is_not_silently_invented(self):
        g=load();g.remove((EX.load,I.hasActor,None));self.assertFalse(check(g)[0])

    def test_ontology_has_no_scenario_individuals(self):
        from rdflib import Graph, RDFS
        g=Graph()
        for p in (ROOT/'ontology').glob('*.ttl'):g.parse(p)
        self.assertFalse(any(str(s).startswith(str(EX)) for s in g.subjects()))
        for typ in (OWL.Class,OWL.ObjectProperty,OWL.DatatypeProperty):
            for s in g.subjects(RDF.type,typ):
                self.assertTrue(list(g.objects(s,RDFS.label)),str(s))
                self.assertTrue(list(g.objects(s,RDFS.comment)),str(s))

    def test_explicit_coverage_and_reproducibility(self):
        ontology = Graph()
        data = Graph().parse(ROOT / 'instances.ttl')
        for path in (ROOT / 'ontology').glob('*.ttl'):
            ontology.parse(path)
        for term in ontology.subjects(RDF.type, OWL.Class):
            self.assertTrue(any(data.subjects(RDF.type, term)), term)
        for kind in (OWL.ObjectProperty, OWL.DatatypeProperty):
            for term in ontology.subjects(RDF.type, kind):
                self.assertTrue(any(data.subject_objects(term)), term)
        for triple in self.illustrations:
            self.assertIn(triple, self.graph)

    def test_all_remaining_competency_questions(self):
        expected = {
            '04-robot-location': [(EX.crossing,)],
            '05-events-before-move': [(EX.preflight,)],
            '06-machine-functions': [
                (URIRef('https://ci.mines-stetienne.fr/kg/itmfactory/bosch-apas#this'),),
                (EX.robot1,), (EX.robot2,),
            ],
            '07-colocated-robots': [(EX.robot1, EX.robot2, EX.crossing)],
        }
        for name, result in expected.items():
            with self.subTest(query=name):
                query = (ROOT / 'queries' / f'{name}.rq').read_text()
                self.assertEqual(result, [tuple(row) for row in self.graph.query(query)])

    def test_spatial_composition_connections_and_handling(self):
        for triple in [
            (EX.crossing, I.rccTPPI, EX.crossingPatch),
            (EX.crossingAlias, I.rccDC, EX.sideLane),
            (EX.routeA, I.crosses, EX.routeLater),
            (URIRef('https://ci.mines-stetienne.fr/kg/itmfactory/vl10#this'), I.directlyFeeds,
             URIRef('https://ci.mines-stetienne.fr/kg/itmfactory/dx10#this')),
            (EX.move1, I.carries, EX.crate),
            (EX.move1, I.leavesPayloadAt, EX.workshop),
            (EX.drop, I.availableAfterReleaseAt, EX.workshop),
        ]:
            self.assertIn(triple, self.graph)

    def test_invalid_handling_is_rejected(self):
        scenarios = [
            (EX.drop, I.releasesPick, EX.failedLoad),
            (EX.drop, I.atPlace, EX.crossing),
            (EX.pickup, I.atPlace, EX.workshop),
        ]
        for change in scenarios:
            with self.subTest(change=change):
                graph = load()
                graph.set(change)
                self.assertFalse(check(graph)[0])
        graph = load()
        for predicate, value in list(graph.predicate_objects(EX.pickup)):
            graph.add((EX.duplicatePick, predicate, value))
        self.assertFalse(check(graph)[0])


if __name__ == '__main__':unittest.main()
