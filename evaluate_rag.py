"""Small public-fixture regression check. External scoring is explicitly opt-in."""
import argparse
import asyncio
import json
import os
from pathlib import Path
from statistics import mean

from rag_engine import Workspace
from src.providers import settings, SERVICES

CASES = [
    ("Which learning method uses labeled training data?", 1, "supervised learning"),
    ("Which company developed BERT?", 1, "developed by google"),
    ("How is AI used in finance?", 2, "fraud detection"),
    ("शिक्षा में एआई का उपयोग कैसे होता है?", 2, "automated grading"),
    ("यातायातमा एआई कसरी प्रयोग गरिन्छ?", 2, "route optimization"),
]


async def evaluate(args):
    engine = Workspace()
    pdf = Path(__file__).with_name("sample_document.pdf")
    engine.add(pdf.name, pdf.read_bytes())
    if args.ragas:
        from openai import AsyncOpenAI
        from ragas.llms import llm_factory
        from ragas.metrics.collections import Faithfulness
        judge = llm_factory(os.getenv('JUDGE_MODEL','gpt-4o-mini'), client=AsyncOpenAI())
        scorer = Faithfulness(llm=judge)
    rows = []
    for question, page, phrase in CASES:
        docs = engine.retrieve(question, args.rerank)
        hits = [i for i,d in enumerate(docs,1) if d.metadata['page']==page
                and phrase in ' '.join(d.page_content.lower().split())]
        row = dict(question=question, hit=bool(hits), reciprocal_rank=1/hits[0] if hits else 0)
        if args.ragas:
            result = list(engine.ask(question, [], (args.provider,*settings(args.provider)),
                                     semantic=False,rerank=args.rerank))[-1]['result']
            row['cited'] = bool(result['references'])
            if row['cited']:
                score = await scorer.ascore(user_input=question,response=result['answer'],
                          retrieved_contexts=[s['preview'] for s in result['sources']])
                row['faithfulness'] = float(score.value)
        rows.append(row)
    print(json.dumps(dict(hit_at_4=mean(r['hit'] for r in rows),
                          mrr_at_4=mean(r['reciprocal_rank'] for r in rows), rows=rows),
                     ensure_ascii=False, indent=2,allow_nan=False))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--rerank',action='store_true')
    parser.add_argument('--ragas',action='store_true',help='Send public test cases to generator and OpenAI judge')
    parser.add_argument('--provider', choices=list(SERVICES), default='Gemini')
    asyncio.run(evaluate(parser.parse_args()))
