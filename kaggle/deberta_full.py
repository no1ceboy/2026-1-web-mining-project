"""Kaggle entry point for the exploratory Snapshot 2 DeBERTa comparison.

Downloads the pinned public project commit; model inference runs on GPU when
available, while the shared ranking benchmark uses CPU and matched seeds.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

COMMIT = '751ae0f'
repository = Path('/tmp/steam_review_project')
output = Path('/kaggle/working/deberta_snapshot2')
subprocess.run(['git', 'clone', '--quiet', '--single-branch', '--branch',
                'codex/opinion-integration',
                'https://github.com/no1ceboy/2026-1-web-mining-project.git', str(repository)], check=True)
subprocess.run(['git', 'checkout', '--quiet', COMMIT], cwd=repository, check=True)
actual_commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repository, text=True).strip()
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'transformers==4.55.4', 'sentencepiece'], check=True)
os.chdir(repository)
dataset = Path('outputs/steam_history_reserve_handoff_20261209')
manifest = Path('outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json')
train_file = dataset / 'opinion_train_candidates.jsonl'
refit_file = dataset / 'opinion_refit_candidates.jsonl'

def records(path):
    with path.open(encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]

train = {str(r['review_id']): r for r in records(train_file)}
refit = {str(r['review_id']): r for r in records(refit_file)}
if not train.keys() <= refit.keys() or any(train[k]['text'] != refit[k]['text'] for k in train):
    raise ValueError('Training reviews must be an identical-text subset of refit reviews')
print(f'Validation reviews: {len(train)}; test reviews: {len(refit)}', flush=True)
extract = output / 'extraction'
subprocess.run([sys.executable, 'scripts/opinion_end2end.py', '--input', str(refit_file),
                '--all-reviews', '--max-reviews', '2000', '--output-dir', str(extract)], check=True)
refit_predictions = extract / 'mapped_predictions.jsonl'
train_predictions = extract / 'mapped_train_predictions.jsonl'
with refit_predictions.open(encoding='utf-8') as inp, train_predictions.open('w', encoding='utf-8', newline='\n') as out:
    for line in inp:
        if str(json.loads(line)['review_id']) in train:
            out.write(line.rstrip('\n') + '\n')

profiles = output / 'opinion_profiles'
for split, reviews, extraction in [('validation', train_file, train_predictions),
                                   ('test', refit_file, refit_predictions)]:
    subprocess.run([sys.executable, 'scripts/opinion_profiles.py', '--split', split,
                    '--dataset-dir', str(dataset), '--reviews', str(reviews),
                    '--extraction', str(extraction), '--out-dir', str(profiles)], check=True)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

handoff = {'evaluation_manifest_sha256': sha(manifest), 'human_validated': False,
           'status': 'exploratory_unvalidated_deberta', 'opinion_source_commit': actual_commit,
           'model': 'yangheng/deberta-v3-base-end2end-absa',
           'category_mapping': 'fixed exact project cue within detected aspect term; unmatched and ambiguous terms excluded',
           'score_files_sha256': {f'opinion_scores_{s}.csv': sha(profiles / f'opinion_scores_{s}.csv')
                                  for s in ('validation', 'test')}}
(profiles / 'opinion_handoff.json').write_text(json.dumps(handoff, indent=2)+'\n', encoding='utf-8')
subprocess.run([sys.executable, 'scripts/run_member3_benchmark.py', '--dataset-dir', str(dataset),
                '--evaluation-manifest', str(manifest), '--config', 'configs/graph_models_reserve_benchmark.json',
                '--opinion-dir', str(profiles), '--allow-unvalidated-opinions',
                '--output-dir', str(output/'ranking'), '--input-commit', actual_commit], check=True)
print('Finished exploratory DeBERTa comparison; output at', output, flush=True)
