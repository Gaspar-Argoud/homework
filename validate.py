"""Local OWL-RL closure, SPARQL rules, SHACL checks and competency answers."""
from pathlib import Path
import argparse
import json
from rdflib import Graph, Namespace, RDF, OWL, RDFS
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate

ROOT = Path(__file__).resolve().parent
I = Namespace('https://example.org/industrial/')
EX = Namespace('https://example.org/industrial/example/')

def load():
    g = Graph()
    for p in sorted((ROOT/'ontology').glob('*.ttl')): g.parse(p)
    g.parse(ROOT/'instances.ttl')
    return g

def check(g):
    conforms, report, text = validate(g, shacl_graph=str(ROOT/'shapes.ttl'), inference='rdfs')
    return conforms, report, text

def reason(g):
    # The axioms use local modules. No owl:imports network retrieval is necessary.
    for turn in range(12):
        old = len(g)
        DeductiveClosure(OWLRL_Semantics).expand(g)
        for rule in sorted((ROOT/'rules').glob('*.rq')):
            for triple in g.query(rule.read_text()).graph: g.add(triple)
        if len(g) == old:return g
    raise RuntimeError('Reasoning did not reach a fixed point')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='results');args=parser.parse_args()
    out=ROOT/args.output;out.mkdir(parents=True,exist_ok=True)
    g=load();asserted=len(g)
    conforms,report,text=check(g)
    (out/'validation.txt').write_text(text)
    if not conforms:raise SystemExit('Invalid instance graph; see validation.txt')
    reason(g)
    # Check both the asserted data and the rules' consequences.
    valid,_,text=check(g)
    (out/'validation-inferred.txt').write_text(text)
    if not valid:raise SystemExit('Inferred graph violates the shapes')
    g.serialize(out/'inferred.ttl',format='turtle')
    answers={}
    for p in sorted((ROOT/'queries').glob('*.rq')):
        result=g.query(p.read_text())
        answers[p.stem]=[{str(k):str(v) for k,v in row.asdict().items()} for row in result]
    (out/'answers.json').write_text(json.dumps(answers,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'asserted_triples':asserted,'inferred_triples':len(g),'shacl':valid,'answers':answers},indent=2))

if __name__ == '__main__':main()
