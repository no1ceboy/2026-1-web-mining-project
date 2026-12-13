"""Run DeBERTa end-to-end ABSA on a bounded development sample.

The model detects terms without our cue list. Mapping terms to project categories
is a separate exact-cue step; unmatched and ambiguous terms remain visible.
This is development analysis, not a validated extractor or evaluation result.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import time
from pathlib import Path

from opinion_common import ROOT, clauses, load_lexicon, read_jsonl, term_pattern

MODEL = "yangheng/deberta-v3-base-end2end-absa"
REVISION = "23e6d43431a5f96d8a7b7b9721d59bbda30cc63d"


def categories(term, lexicon):
    """Map by a cue wholly contained in the predicted term; keep all matches."""
    return sorted({name for name, spec in lexicon['aspects'].items()
                   if any(term_pattern(cue).search(term) for cue in spec['terms'])})


def chunks(text, tokenizer, max_tokens=240):
    """Cover all review text by clause and token windows, retaining offsets."""
    for start, end in clauses(text):
        clause = text[start:end]
        offsets = tokenizer(clause, add_special_tokens=False, return_offsets_mapping=True)['offset_mapping']
        for index in range(0, len(offsets), max_tokens):
            group = offsets[index:index + max_tokens]
            if not group:
                continue
            a, b = start + group[0][0], start + group[-1][1]
            if b > a:
                yield a, b, text[a:b]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'outputs/steam_pilot.jsonl')
    parser.add_argument('--review-ids', type=Path, default=ROOT/'outputs/annotation_batch_v0.csv')
    parser.add_argument('--all-reviews', action='store_true', help='Process every input review, subject to --max-reviews')
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--max-reviews', type=int, default=50)
    parser.add_argument('--device', choices=['auto', 'cpu', 'cuda'], default='auto')
    args = parser.parse_args()
    import torch
    from transformers import AutoTokenizer, AutoModelForTokenClassification, pipeline
    rows = read_jsonl(args.input)
    if args.all_reviews:
        source = rows
        ids = {str(r['review_id']) for r in rows}
    else:
        with args.review_ids.open(encoding='utf-8-sig', newline='') as f:
            ids = {row['review_id'] for row in csv.DictReader(f)}
        source = [r for r in rows if str(r['review_id']) in ids]
    if len(source) != len(ids) or len(source) > args.max_reviews:
        raise SystemExit('Review IDs missing/duplicated or sample exceeds --max-reviews')
    if args.device == 'cuda' and not torch.cuda.is_available():
        raise SystemExit('CUDA requested but unavailable')
    device = 0 if args.device != 'cpu' and torch.cuda.is_available() else -1
    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION, use_fast=True)
    model = AutoModelForTokenClassification.from_pretrained(MODEL, revision=REVISION)
    ner = pipeline('token-classification', model=model, tokenizer=tokenizer,
                   aggregation_strategy='simple', device=device)
    lexicon = load_lexicon()
    raw, mapped, total_chunks = [], [], 0
    started = time.perf_counter()
    for number, review in enumerate(source, 1):
        text = review.get('text') or ''
        for start, end, chunk in chunks(text, tokenizer):
            total_chunks += 1
            for prediction in ner(chunk):
                label = prediction['entity_group']
                sentiment = label.rsplit('-', 1)[-1].lower()
                if sentiment not in {'positive', 'negative', 'neutral'}:
                    continue
                a, b = start + int(prediction['start']), start + int(prediction['end'])
                term = text[a:b]
                matched = categories(term, lexicon)
                record = {'review_id': str(review['review_id']), 'term': term,
                          'sentiment': sentiment, 'start': a, 'end': b,
                          'confidence': float(prediction['score']), 'categories': matched,
                          'mapping_status': 'mapped' if len(matched) == 1 else ('unmapped' if not matched else 'ambiguous')}
                raw.append(record)
                if len(matched) == 1:
                    mapped.append({'review_id': str(review['review_id']), 'aspect': matched[0],
                                   'user_id': review['user_id'], 'item_id': str(review['item_id']),
                                   'sentiment': sentiment, 'evidence': text[start:end],
                                   'evidence_start': start, 'evidence_end': end,
                                   'aspect_term': term, 'model': MODEL,
                                   'model_version': getattr(model.config, '_commit_hash', None),
                                   'run_id': 'end2end_development_v1'})
        print(f'{number}/{len(source)} reviews', flush=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, records in [('raw_predictions.jsonl', raw), ('mapped_predictions.jsonl', mapped)]:
        with (args.output_dir/name).open('w', encoding='utf-8', newline='\n') as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False)+'\n')
    summary = {'model': MODEL, 'model_revision': getattr(model.config, '_commit_hash', None),
               'reviews': len(source), 'chunks': total_chunks, 'raw_terms': len(raw),
               'mapped_terms': len(mapped), 'unmapped_terms': sum(x['mapping_status']=='unmapped' for x in raw),
               'ambiguous_terms': sum(x['mapping_status']=='ambiguous' for x in raw),
               'elapsed_seconds': round(time.perf_counter()-started, 2), 'device': str(device),
               'torch': torch.__version__, 'input_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest(),
               'review_ids_sha256': None if args.all_reviews else hashlib.sha256(args.review_ids.read_bytes()).hexdigest(),
               'note': 'Term mapping via existing cues; not human-validated.'}
    (args.output_dir/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))

if __name__ == '__main__':
    main()
