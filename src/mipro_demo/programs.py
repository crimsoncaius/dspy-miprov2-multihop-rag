"""DSPy programs: the no-tool baseline and the multi-hop search agent.

No ChainOfThought anywhere — every predictor is a plain dspy.Predict.

MultiHopAgent makes three kinds of LLM calls per question, all of which
receive the full history of previous searches and their retrieved chunks:
  1. decide          — search again, or answer now?
  2. gen_query       — the LLM call behind the search tool: next query +
                       optional start/end date filters
  3. generate_answer — produce the final answer from the gathered evidence

MIPROv2 optimizes the instructions/demos of all three.
"""

from typing import Literal

import dspy

from .retrieval import SearchSession

MAX_HOPS = 5


class BasicQA(dspy.Signature):
    """Answer the question about news events from September to December 2023.
    Always commit to a single short answer — an entity name, a yes/no, or a
    date — even if you are unsure. Do not explain, do not hedge, do not say
    you cannot know."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField(desc="the shortest possible answer span")


class DecideAction(dspy.Signature):
    """You are answering a multi-hop question over a corpus of news articles
    published between September and December 2023. Look at the evidence
    gathered so far and decide the next step.

    Choose "search" if any fact needed by the question is still missing from
    the search history — multi-hop questions usually need 2-4 searches, one
    per entity or claim. Choose "answer" only when the gathered chunks
    already support a confident answer, or when repeated searches keep
    failing to surface the missing fact (the answer may then be
    "Insufficient information")."""

    question: str = dspy.InputField()
    search_history: str = dspy.InputField(
        desc="every previous search query and the article chunks it retrieved"
    )
    hops_remaining: int = dspy.InputField(desc="how many more searches are allowed")
    action: Literal["search", "answer"] = dspy.OutputField()


class GenerateSearchQuery(dspy.Signature):
    """Write the next search query against a news-article corpus (September
    to December 2023) to gather evidence for a multi-hop question.

    Decompose the question into hops and target exactly ONE missing fact per
    search: a single entity, event, or claim. Review the search history
    first — never repeat or lightly rephrase a previous query; if a query
    failed, attack the missing fact from a different angle (other entity
    name, other phrasing, the source outlet's likely wording). Use
    start_date/end_date only when the question constrains time ("between
    October and November", "after the launch", "in December"); otherwise
    leave them empty — an unnecessary filter can hide the evidence.

    When the question attributes a claim to a specific news outlet ("according
    to The Guardian", "a TechCrunch article", "FOX News reported"), put that
    outlet in source_hint — a loose name is fine, it is matched to the corpus
    for you and only softly boosts matching articles, so it never hurts recall.
    Leave source_hint empty when no outlet is named."""

    question: str = dspy.InputField()
    search_history: str = dspy.InputField(
        desc="every previous search query and the article chunks it retrieved"
    )
    query: str = dspy.OutputField(desc="a focused keyword/phrase search query")
    start_date: str = dspy.OutputField(desc="YYYY-MM-DD, or empty string for no lower bound")
    end_date: str = dspy.OutputField(desc="YYYY-MM-DD, or empty string for no upper bound")
    source_hint: str = dspy.OutputField(
        desc="news outlet the question attributes the fact to, or empty string"
    )


class GenerateAnswer(dspy.Signature):
    """Answer the multi-hop question using ONLY the evidence in the search
    history. Combine facts across chunks when the question spans multiple
    articles. Output the shortest exact answer span: an entity name exactly
    as written in the articles, "Yes" or "No" for yes/no questions, or a
    date. If the gathered evidence does not support any answer, output
    exactly "Insufficient information". Never invent facts that are not in
    the chunks."""

    question: str = dspy.InputField()
    search_history: str = dspy.InputField(
        desc="every search query issued and the article chunks retrieved"
    )
    answer: str = dspy.OutputField(desc="shortest exact answer span")


class BaselineNoTool(dspy.Module):
    """Closed-book: answers directly, hallucinations and all."""

    def __init__(self):
        super().__init__()
        self.predict = dspy.Predict(BasicQA)

    def forward(self, question):
        return self.predict(question=question)


class MultiHopAgent(dspy.Module):
    def __init__(self, max_hops=MAX_HOPS):
        super().__init__()
        self.max_hops = max_hops
        self.decide = dspy.Predict(DecideAction)
        self.gen_query = dspy.Predict(GenerateSearchQuery)
        self.generate_answer = dspy.Predict(GenerateAnswer)

    def forward(self, question):
        # fresh session per question -> thread-safe under parallel evaluation
        session = SearchSession()
        events = []
        for hop in range(self.max_hops):
            hops_remaining = self.max_hops - hop
            decision = self.decide(
                question=question,
                search_history=session.render_history(),
                hops_remaining=hops_remaining,
            )
            action = str(decision.action).strip().lower()
            events.append({
                "type": "decision",
                "action": action,
                "hops_remaining": hops_remaining,
            })
            if action == "answer":
                break
            q = self.gen_query(question=question, search_history=session.render_history())
            events.append({
                "type": "query",
                "query": q.query,
                "start_date": q.start_date,
                "end_date": q.end_date,
                "source_hint": getattr(q, "source_hint", ""),
            })
            session.search(
                q.query, q.start_date, q.end_date, source_hint=getattr(q, "source_hint", "")
            )
            # The search layer normalizes filters and records source-resolution
            # details, so the retrieval event points at that authentic result.
            events.append({"type": "retrieval", **session.hops[-1]})

        pred = self.generate_answer(
            question=question, search_history=session.render_history()
        )
        events.append({"type": "answer", "answer": pred.answer})
        return dspy.Prediction(
            answer=pred.answer,
            search_history=session.render_history(),
            # Structured form used by the visual demo. Keeping this alongside
            # the rendered history avoids reparsing presentation text later.
            search_hops=session.hops,
            num_searches=len(session.hops),
            events=events,
        )
