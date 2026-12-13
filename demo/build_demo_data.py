"""Build the self-contained demo from the frozen experiment artifacts."""
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import torch
from models.interaction_graph import InteractionGraph
from models.lightgcn import LightGCN, LightGCNConfig
from webmining.evaluation import load_ranking_split

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def lines(path):
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]

dataset = ROOT / 'outputs/steam_history_reserve_handoff_20261209'
manifest = ROOT / 'outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json'
split = load_ranking_split(dataset, 'test', evaluation_manifest=manifest)
config = load(ROOT / 'configs/graph_models_reserve_benchmark.json')
saved = load(ROOT / 'outputs/deberta_snapshot2_exploratory/ranking/graph_models_per_user.json')
saved_users = saved['splits']['test']['lightgcn']['2026']
titles = {r['item_id']: r['item_title'] for r in lines(dataset / 'cohort_reviews.jsonl') if r.get('item_title')}
histories = defaultdict(list)
for row in split.history_rows:
    if row['positive_interaction'] and row['item_id'] in titles:
        histories[row['user_id']].append(row)

# Include a successful and an unsuccessful case; all rankings are actual model output.
choices = []
for low, high in [(1, 5), (6, 20), (21, 100)]:
    options = [r for r in saved_users if low <= next(iter(r['target_ranks'].values())) <= high
               and len({v['item_id'] for v in histories[r['user_id']]}) >= 4]
    choices.append(sorted(options, key=lambda r: r['user_id'])[0])

torch.set_num_threads(1)
model = LightGCN(InteractionGraph(split.positive_edges), LightGCNConfig(**{**config['lightgcn'], 'seed': 2026}))
model.fit(split.seen_items_by_user)
score = model.make_scorer()
cases = []
for i, row in enumerate(choices):
    user = row['user_id']
    ranked = sorted(split.candidates_by_user[user], key=lambda item: (-score(user, item), item))
    target, expected = next(iter(row['target_ranks'].items()))
    actual = ranked.index(target) + 1
    if actual != expected:
        raise RuntimeError(f'Reproduced target rank {actual} differs from saved rank {expected}')
    history = sorted(histories[user], key=lambda r: r['timestamp'], reverse=True)
    seen = []
    for review in history:
        title = titles[review['item_id']]
        if title not in seen:
            seen.append(title)
    cases.append({'label': f'Reviewer {chr(65+i)}', 'history': seen[:5],
                  'recommendations': [titles.get(x, f'Steam game {x}') for x in ranked[:10]],
                  'target': titles.get(target, f'Steam game {target}'), 'target_rank': actual,
                  'candidate_count': len(ranked)})

lexicon = load(ROOT / 'outputs/evaluation_v2_reserve_20261211/graph_models/opinion_exploratory/graph_metrics.json')
deberta = load(ROOT / 'outputs/deberta_snapshot2_exploratory/ranking/graph_metrics.json')
models = lexicon['splits']['test']['models']
metrics = {}
for name, source in [('LightGCN', models['lightgcn']), ('Rule-based opinions', models['lightgcn_opinion']),
                     ('DeBERTa opinions', deberta['splits']['test']['models']['lightgcn_opinion'])]:
    metrics[name] = {k: v['mean'] for k, v in source['summary'].items()}
for name in ('popularity', 'ppr'):
    metrics['Popularity' if name == 'popularity' else 'Personalized PageRank'] = models[name]['metrics']

data = {'cases': cases, 'metrics': metrics,
        'coverage': {'rule': lexicon['splits']['test']['opinion_coverage'],
                     'deberta': deberta['splits']['test']['opinion_coverage']},
        'extraction': load(ROOT / 'outputs/deberta_snapshot2_exploratory/extraction/summary.json')}
destination = ROOT / 'demo/data.js'
destination.write_text('window.DEMO_DATA = ' + json.dumps(data, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
print(f'Wrote {destination}; target ranks verified: {[c["target_rank"] for c in cases]}')
