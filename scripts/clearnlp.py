"""
Trees of the English models of spaCy in the terms of Universal Dependencies

Description:
    The models are trained on OntoNotes in the ClearNLP annotation: a preposition is the head of its
    noun, `be` the head of its predicate, every conjunct depends on the previous one, and many
    relations have other names. `convert` rebuilds the prepositional phrases, the copula, the small
    clauses and the coordination, renames the relations and attaches the punctuation by the rules of
    UD. What the annotation does not have stays lost: the relations of `MISSING`, such as `flat` of
    names.
"""

from dataclasses import dataclass


@dataclass
class Node:
    """Word of a sentence: `head` is its number from 1, 0 for the root"""

    form: str
    lemma: str
    upos: str
    xpos: str
    head: int
    deprel: str


RELATIONS = {
    "acomp": "xcomp",
    "agent": "obl:agent",
    "attr": "xcomp",
    "auxpass": "aux:pass",
    "csubjpass": "csubj:pass",
    "dative": "iobj",
    "dobj": "obj",
    "intj": "discourse",
    "meta": "dep",
    "neg": "advmod",
    "npadvmod": "obl:npmod",
    "nsubjpass": "nsubj:pass",
    "oprd": "xcomp",
    "pcomp": "ccomp",
    "pobj": "obl",
    "poss": "nmod:poss",
    "preconj": "cc:preconj",
    "predet": "det:predet",
    "prep": "obl",
    "prt": "compound:prt",
    "quantmod": "advmod",
    "relcl": "acl:relcl",
}
PREPOSITIONS = {"agent", "dative", "prep"}
# Relations of UD that the converted trees never have
MISSING = {
    "dislocated",
    "fixed",
    "flat",
    "goeswith",
    "list",
    "orphan",
    "reparandum",
    "vocative",
}
FINITE = {"MD", "VBD", "VBP", "VBZ"}
PREDICATES = {"ADJ", "ADV", "AUX", "VERB"}
OPENING = set("([{“‘«")  # noqa: RUF001
CLOSING = {")": "(", "]": "[", "}": "{", "”": "“", "’": "‘", "»": "«"}  # noqa: RUF001


def convert(nodes: list[Node]) -> None:
    """
    Tree of a sentence in the terms of UD

    Arguments:
        nodes (list[Node]): Words with the ClearNLP heads and relations, `root` for the root;
            changed in place
    """
    source = [node.deprel for node in nodes]
    for node in nodes:
        node.deprel = RELATIONS.get(node.deprel, node.deprel)
    prepositions(nodes, source)
    copulas(nodes, source)
    small_clauses(nodes, source)
    coordination(nodes)
    for node, relation in zip(nodes, source, strict=True):
        if relation == "aux" and node.xpos == "TO":
            node.deprel = "mark"
    punctuation(nodes)


def dependents(nodes: list[Node], index: int) -> list[int]:
    return [i for i, node in enumerate(nodes) if node.head == index + 1]


def prepositions(nodes: list[Node], source: list[str]) -> None:
    """The object of a preposition takes its place, and the preposition depends on the object"""
    for index, node in enumerate(nodes):
        relation = source[index]
        conjunct = relation in ("conj", "root") and node.upos == "ADP"
        if relation not in PREPOSITIONS and not conjunct:
            continue
        children = dependents(nodes, index)
        objects = [i for i in children if source[i] in ("pcomp", "pobj")]
        if not objects:
            continue
        main = next((i for i in objects if source[i] == "pobj"), objects[0])
        clause = source[main] == "pcomp" and nodes[main].upos in ("AUX", "VERB")
        if conjunct:
            nodes[main].deprel = node.deprel
        elif relation == "agent":
            nodes[main].deprel = "obl:agent"
        else:
            verbal = node.head and nodes[node.head - 1].upos in PREDICATES
            if clause:
                nodes[main].deprel = "advcl" if verbal else "acl"
            else:
                nodes[main].deprel = "obl" if verbal or not node.head else "nmod"
        nodes[main].head = node.head
        node.head, node.deprel = main + 1, "mark" if clause else "case"
        for i in children:
            if i != main:
                nodes[i].head = main + 1


def copulas(nodes: list[Node], source: list[str]) -> None:
    """The predicate takes the place of `be`, and `be` and its dependents depend on the predicate"""
    for index, node in enumerate(nodes):
        if node.lemma.lower() != "be" or node.upos not in ("AUX", "VERB"):
            continue
        children = dependents(nodes, index)
        relations = {source[i] for i in children}
        if "expl" in relations:
            # There is a book: `be` stays the head
            for i in children:
                if source[i] == "attr":
                    nodes[i].deprel = "nsubj"
            continue
        if relations & {"dobj", "xcomp"}:
            continue
        predicates = [i for i in children if source[i] in ("acomp", "attr")]
        if not predicates and "ccomp" in relations:
            # The problem is that ...: the predicate is a clause with its own subject
            predicates = [i for i in children if source[i] == "ccomp" and i > index]
            if not predicates:
                continue
            for i in children:
                if source[i] == "nsubj":
                    nodes[i].deprel = "nsubj:outer"
        if not predicates:
            # She is at home: the object of the preposition is already in its place
            predicates = [
                i
                for i in children
                if i > index
                and (
                    source[i] in ("pcomp", "pobj")
                    or (nodes[i].deprel == "obl" and source[i] != "npadvmod")
                )
            ]
        if not predicates:
            continue
        main = predicates[0]
        nodes[main].head, nodes[main].deprel = node.head, node.deprel
        node.head, node.deprel = main + 1, "cop"
        for i in children:
            if i != main:
                nodes[i].head = main + 1


def small_clauses(nodes: list[Node], source: list[str]) -> None:
    """Let me know, want him to go: the subject of a clause without a finite verb is the object of
    the verb before it"""
    for index, node in enumerate(nodes):
        if node.deprel != "ccomp" or node.xpos in FINITE:
            continue
        children = dependents(nodes, index)
        finite = any(
            nodes[i].deprel in ("aux", "aux:pass", "cop", "mark") and nodes[i].xpos != "TO"
            for i in children
        )
        subject = next((i for i in children if source[i] == "nsubj"), None)
        if finite or subject is None or not node.head - 1 < subject < index:
            continue
        nodes[subject].head, nodes[subject].deprel = node.head, "obj"
        node.deprel = "xcomp"


def coordination(nodes: list[Node]) -> None:
    """The conjuncts depend on the first one, the conjunctions and commas on the next conjunct"""
    for node in nodes:
        if node.deprel == "conj":
            seen: set[int] = set()
            head = node.head - 1
            while head >= 0 and nodes[head].deprel == "conj" and head not in seen:
                seen.add(head)
                head = nodes[head].head - 1
            if head >= 0:
                node.head = head + 1
    for first in range(len(nodes)):
        children = dependents(nodes, first)
        members = [first, *(i for i in children if nodes[i].deprel == "conj")]
        for i in children:
            separator = nodes[i].deprel == "punct" and nodes[i].form in (",", ";")
            if nodes[i].deprel == "cc" or separator:
                after = [member for member in members if member > i]
                if after and any(member < i for member in members):
                    nodes[i].head = min(after) + 1


def punctuation(nodes: list[Node]) -> None:
    """A mark depends on the top word of the phrase next to it: the final mark on the root, an
    opening one on the phrase after it, a pair on one word"""
    marks = [node.upos == "PUNCT" for node in nodes]
    opened: list[tuple[str, int]] = []

    def parent(index: int) -> int:
        return nodes[index].head - 1

    for index, node in enumerate(nodes):
        if not marks[index]:
            continue
        form = node.form
        if form == '"':
            form = "”" if any(mark == "“" for mark, _ in opened) else "“"
        if form in CLOSING:
            pair = next(
                (k for k in reversed(range(len(opened))) if opened[k][0] == CLOSING[form]), None
            )
            if pair is not None:
                node.head = nodes[opened[pair][1]].head
                del opened[pair:]
                continue
        left = next((i for i in reversed(range(index)) if not marks[i]), None)
        right = next((i for i in range(index + 1, len(nodes)) if not marks[i]), None)
        # The top words of the phrases that end before the mark and start after it
        while left is not None and 0 <= parent(left) < index and not marks[parent(left)]:
            left = parent(left)
        while right is not None and parent(right) > index and not marks[parent(right)]:
            right = parent(right)
        if left is None and right is None:
            continue
        if right is None:
            top, seen = left, {left}
            while parent(top) >= 0 and parent(top) not in seen:
                top = parent(top)
                seen.add(top)
            node.head = top + 1
        elif left is None or form in OPENING:
            node.head = right + 1
        elif form in CLOSING or not 0 <= parent(right) < index:
            node.head = left + 1
        else:
            node.head = right + 1
        if form in OPENING:
            opened.append((form, index))
