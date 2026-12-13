(() => {
  'use strict';
  const data = window.DEMO_DATA;
  if (!data) return;
  const byId = id => document.getElementById(id);
  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const select = byId('reviewer');
  data.cases.forEach((reviewer, index) => {
    const option = element('option', '', reviewer.label);
    option.value = String(index);
    select.append(option);
  });
  function showReviewer() {
    const reviewer = data.cases[Number(select.value)];
    byId('reviewer-name').textContent = reviewer.label;
    const history = byId('history');
    history.replaceChildren(...reviewer.history.map(title => element('div', 'history-item', title)));
    const recommendations = byId('recommendations');
    recommendations.replaceChildren();
    reviewer.recommendations.forEach((title, index) => {
      const card = element('article', 'game-card');
      const art = element('div', 'game-art');
      const rank = element('span', 'game-rank', `#${String(index + 1).padStart(2, '0')}`);
      const monogram = title.replace(/[^\p{L}\p{N} ]/gu, '').split(/\s+/).filter(Boolean).slice(0, 3).map(word => word[0]).join('').toUpperCase();
      art.append(rank, element('span', 'game-monogram', monogram || '✳'));
      card.append(art, element('p', 'game-title', title));
      if (title === reviewer.target) card.append(element('span', 'target-label', 'HELD-OUT GAME'));
      recommendations.append(card);
    });
    const note = byId('evaluation-note');
    note.replaceChildren(element('strong', '', 'Evaluation check. '));
    note.append(document.createTextNode(`This reviewer later reviewed ${reviewer.target} positively. It ranked #${reviewer.target_rank} among ${reviewer.candidate_count} candidate games.`));
  }
  select.addEventListener('change', showReviewer);
  showReviewer();

  // Quotes and predictions are taken from the saved refit extraction artifacts.
  const reviews = [
    {game:'The Forest', quote:'one of my fave games up there besides the bugs. i wouldnt replay it though because of how extensive it was. i love it when horror games have depth<333', rule:[['Performance & stability','neutral']], deberta:[['Performance & stability','negative']]},
    {game:"No Man’s Sky", quote:'This game is amazing! theres endless hours of content, ive played for 15 hours already and theres still more content to give! Should give the game a chance u wont go back.', rule:[['Modes & content','neutral']], deberta:[['Modes & content','positive']]},
    {game:'American Truck Simulator', quote:'im not a trucker, but this game is rlly relaxing. driving around parts of america at various times of day with the ambient sounds of the truck n the world is nice asf', rule:[['Audio & visuals','positive']], deberta:[['Audio & visuals','positive']]}
  ];
  let reviewIndex = 0;
  function showTags(id, items) {
    byId(id).replaceChildren(...items.map(([aspect, sentiment]) => element('span', `tag ${sentiment}`, `${aspect} · ${sentiment}`)));
  }
  function showReview() {
    const review = reviews[reviewIndex];
    byId('review-game').textContent = review.game;
    byId('review-text').textContent = `“${review.quote}”`;
    byId('review-count').textContent = `${String(reviewIndex + 1).padStart(2, '0')} / ${String(reviews.length).padStart(2, '0')}`;
    showTags('rule-output', review.rule);
    showTags('deberta-output', review.deberta);
  }
  byId('prev-review').addEventListener('click', () => { reviewIndex = (reviewIndex + reviews.length - 1) % reviews.length; showReview(); });
  byId('next-review').addEventListener('click', () => { reviewIndex = (reviewIndex + 1) % reviews.length; showReview(); });
  showReview();

  const metricInfo = {
    recall_at_10: 'How often the held-out game appears among the first 10 recommendations.',
    ndcg_at_20: 'Measures whether the held-out game appears near the top 20, giving higher ranks more credit.'
  };
  function showMetric(metric) {
    byId('metric-description').textContent = metricInfo[metric];
    const chart = byId('chart');
    chart.replaceChildren();
    const names = ['Popularity', 'Personalized PageRank', 'LightGCN', 'Rule-based opinions', 'DeBERTa opinions'];
    const scale = Math.max(...names.map(name => data.metrics[name][metric])) * 1.12;
    names.forEach(name => {
      const value = data.metrics[name][metric];
      const row = element('div', 'chart-row');
      row.append(element('span', '', name === 'Rule-based opinions' ? 'LightGCN + rule-based' : name === 'DeBERTa opinions' ? 'LightGCN + DeBERTa' : name));
      const track = element('div', 'bar-track');
      const fill = element('div', `bar ${name === 'Rule-based opinions' ? 'featured' : name === 'DeBERTa opinions' ? 'deberta' : ''}`);
      fill.style.width = `${value / scale * 100}%`;
      track.append(fill);
      row.append(track, element('strong', '', value.toFixed(4)));
      chart.append(row);
    });
    document.querySelectorAll('[data-metric]').forEach(button => {
      const selected = button.dataset.metric === metric;
      button.classList.toggle('active', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
  }
  document.querySelectorAll('[data-metric]').forEach(button => button.addEventListener('click', () => showMetric(button.dataset.metric)));
  showMetric('recall_at_10');
})();
