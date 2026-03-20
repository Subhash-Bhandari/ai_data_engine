const API_BASE = (window.API_BASE_URL || window.location.origin || '').replace(/\/$/, '');

function routeForTask(task) {
  switch (task) {
    case 'news': return `${API_BASE}/api/news/summarize`;
    case 'sentiment': return `${API_BASE}/api/sentiment/analyze`;
    case 'jobs': return `${API_BASE}/api/jobs/aggregate`;
    case 'prices': return `${API_BASE}/api/prices/track`;
    default: return `${API_BASE}/api/health`;
  }
}

function payloadForTask(task, query) {
  // Keep payload shape simple initially; backend schemas can evolve.
  if (task === 'news') return { query, limit: 5, language: 'en' };
  if (task === 'sentiment') return { query, limit: 10 };
  if (task === 'jobs') return { query, location: 'remote', limit: 10 };
  if (task === 'prices') return { topic: query, time_range: '7d', limit: 10 };
  return { query };
}

function formatResponse(data) {
  if (!data) return 'No response';
  const task = data.task;
  const insights = data.insights || {};
  const items = data.items || [];

  if (task === 'news') {
    const summary = insights.summary || '';
    const lines = ['News Summary', summary, '', 'Sources:'];
    for (const it of items) {
      const title = it.title || 'Untitled';
      const url = it.url ? ` (${it.url})` : '';
      lines.push(`- ${title}${url}`);
    }
    return lines.join('\n');
  }

  if (task === 'sentiment') {
    const sentiment = insights.sentiment || 'unknown';
    const counts = insights.counts || {};
    const lines = [
      'Sentiment Analyzer',
      `Overall: ${sentiment}`,
      `Counts: ${JSON.stringify(counts)}`,
      '',
      'Documents:',
    ];
    for (const it of items) {
      const title = it.title || 'Untitled';
      const url = it.url ? ` (${it.url})` : '';
      const tag = it.tags && it.tags.length ? ` [${it.tags.join(', ')}]` : '';
      lines.push(`- ${title}${tag}${url}`);
    }
    return lines.join('\n');
  }

  if (task === 'jobs') {
    const matchSummary = insights.match_summary || '';
    const lines = ['Job Aggregator', matchSummary, '', 'Matches:'];
    for (const it of items) {
      const title = it.title || 'Untitled';
      const score = typeof it.score === 'number' ? ` score=${it.score.toFixed(3)}` : '';
      const url = it.url ? ` (${it.url})` : '';
      lines.push(`- ${title}${score}${url}`);
    }
    return lines.join('\n');
  }

  if (task === 'prices') {
    const trend = insights.trend || {};
    const trendSummary = insights.trend_summary || '';
    const dir = trend.direction ? ` ${trend.direction}` : '';
    const pct = typeof trend.percent_change === 'number' ? ` ${trend.percent_change.toFixed(2)}%` : '';
    const lines = ['Price Tracker', trendSummary || `${dir}${pct}`, '', 'Recent points:'];
    for (const it of items) {
      const ts = it.timestamp ? ` @ ${it.timestamp}` : '';
      const text = it.text || it.title || 'price';
      const url = it.url ? ` (${it.url})` : '';
      lines.push(`- ${text}${ts}${url}`);
    }
    return lines.join('\n');
  }

  return JSON.stringify(data, null, 2);
}

async function send() {
  const task = document.getElementById('task').value;
  const query = document.getElementById('query').value.trim();
  const output = document.getElementById('output');

  output.textContent = 'Loading...';

  const url = routeForTask(task);
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payloadForTask(task, query)),
  });

  const data = await res.json().catch(() => ({}));
  output.textContent = formatResponse(data);
}

document.getElementById('send').addEventListener('click', send);

document.getElementById('query').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') send();
});
