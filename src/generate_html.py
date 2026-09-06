"""LLM API コスト HTML ダッシュボード生成スクリプト (data/slots.json -> dist/index.html)."""

import argparse
import datetime
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SLOTS_PATH = ROOT_DIR / "data" / "slots.json"
OUT_HTML = ROOT_DIR / "dist" / "index.html"

PROVIDER_COLORS = {
    "Anthropic": "#CC785C",
    "OpenAI": "#1F1F1F",
    "Google": "#33A853",
    "xAI": "#7068D3",
    "Moonshot AI": "#047AFE",
    "Alibaba": "#FF7019",
    "Meta": "#0088F4",
    "DeepSeek": "#2243E3",
    "Z.ai": "#2A82EF",
}

PROVIDER_ORDER = [
    "OpenAI",
    "Anthropic",
    "Google",
    "xAI",
    "Meta",
    "Moonshot AI",
    "Z.ai",
    "Alibaba",
    "DeepSeek",
]


def generate_html(slots_data: list, date_str: str) -> str:
    enriched = []
    for s in slots_data:
        inp = float(s.get("input_cost_per_1m", 0.0))
        cache_val = s.get("cache_read_cost_per_1m")
        cache = float(cache_val) if cache_val is not None else inp
        out = float(s.get("output_cost_per_1m", 0.0))
        tot = round(inp + out, 4)
        agent_cost = round(0.99 * cache + 0.01 * inp + 0.0035 * out, 4)
        enriched.append(
            {
                "provider": s.get("provider", ""),
                "slot": s.get("slot", ""),
                "model": s.get("model", ""),
                "input": inp,
                "cache": cache,
                "output": out,
                "total": tot,
                "agent_cost": agent_cost,
                "url": s.get("reference_url", ""),
                "note": s.get("note", ""),
                "color": PROVIDER_COLORS.get(s.get("provider", ""), "#64748B"),
            }
        )

    # エージェント実効コスト順で初期化
    enriched.sort(key=lambda x: (x["agent_cost"], x["model"]))
    for i, item in enumerate(enriched, 1):
        item["default_rank"] = i

    json_payload = json.dumps(enriched, ensure_ascii=False)
    providers_json = json.dumps(PROVIDER_ORDER, ensure_ascii=False)

    html_content = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>LLM API Cost Comparison ({date_str})</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    body {{
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
    }}
    .sort-icon::after {{
      content: ' ↕';
      font-size: 0.75rem;
      color: #94a3b8;
    }}
    .sort-asc::after {{
      content: ' ▲';
      font-size: 0.75rem;
      color: #3b82f6;
    }}
    .sort-desc::after {{
      content: ' ▼';
      font-size: 0.75rem;
      color: #3b82f6;
    }}
  </style>
</head>
<body class="bg-slate-50 text-slate-800 min-h-screen antialiased p-4 md:p-8">
  <div class="max-w-7xl mx-auto space-y-8">

    <!-- Header -->
    <header class="bg-white rounded-2xl p-6 md:p-8 shadow-sm border border-slate-200">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center gap-3">
            <h1 class="text-2xl md:text-3xl font-bold text-slate-900 tracking-tight">LLM API コスト比較ダッシュボード</h1>
            <span class="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 text-blue-800">
              {date_str}
            </span>
          </div>
          <p class="mt-2 text-slate-500 text-sm md:text-base">
            主要 9 社 22 スロットの API 単価 & コーディングエージェント想定実効コスト比較
          </p>
        </div>
        <div class="flex items-center gap-2">
          <a id="download-link" href="llm_cost_agent_by_price.png" download class="inline-flex items-center gap-2 px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium rounded-xl transition shadow-sm">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path></svg>
            グラフ画像を保存
          </a>
        </div>
      </div>
    </header>

    <!-- Graph Card -->
    <section class="bg-white rounded-2xl p-6 md:p-8 shadow-sm border border-slate-200">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
        <div>
          <h2 class="text-xl font-bold text-slate-900">コスト比較グラフ (全22スロット)</h2>
          <p id="graph-subtitle" class="text-sm text-slate-500">コーディングエージェント実効コスト順（キャッシュ99%・出力0.35%想定）</p>
        </div>
        <div class="inline-flex rounded-xl bg-slate-100 p-1 self-start sm:self-auto gap-1">
          <button id="btn-graph-agent" onclick="setGraphMode('agent')" class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-900 shadow-sm transition">
            エージェント実効順
          </button>
          <button id="btn-graph-price" onclick="setGraphMode('price')" class="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-slate-900 transition">
            標準価格順
          </button>
          <button id="btn-graph-provider" onclick="setGraphMode('provider')" class="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-slate-900 transition">
            プロバイダー順
          </button>
        </div>
      </div>
      <div class="rounded-xl overflow-hidden border border-slate-100 bg-slate-50 flex items-center justify-center p-2">
        <img id="graph-img" src="llm_cost_agent_by_price.png" alt="LLM API Cost Comparison" class="w-full max-w-5xl rounded-lg shadow-sm">
      </div>
    </section>

    <!-- Coding Agent Simulator Widget -->
    <section class="bg-gradient-to-br from-slate-900 to-slate-800 text-white rounded-2xl p-6 md:p-8 shadow-sm space-y-6">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div class="flex items-center gap-2">
            <span class="text-xs font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-blue-500/20 text-blue-300 border border-blue-400/30">Interactive Simulator</span>
            <h2 class="text-xl font-bold text-white">コーディングエージェント想定コスト・シミュレーター</h2>
          </div>
          <p class="text-xs md:text-sm text-slate-300 mt-1">
            入力トークン規模、キャッシュヒット率、出力量を動かして、リアルタイムにモデル別コストを試算・比較できます。
          </p>
        </div>
        <button onclick="resetSimulator()" class="self-start md:self-auto px-3 py-1.5 text-xs font-semibold bg-slate-700 hover:bg-slate-600 text-slate-200 rounded-lg transition">
          ↺ 既定値に戻す
        </button>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-6 pt-2">
        <!-- Control 1: Total Input Tokens -->
        <div class="bg-slate-800/80 p-4 rounded-xl border border-slate-700 space-y-2">
          <div class="flex justify-between items-center">
            <label class="text-xs font-semibold text-slate-300">総入力トークン (Total Input)</label>
            <span id="label-input-tokens" class="text-xs font-mono font-bold text-blue-400">1,000,000</span>
          </div>
          <input type="range" id="slider-input-tokens" min="100000" max="5000000" step="50000" value="1000000"
                 class="w-full accent-blue-500 cursor-pointer" oninput="onSimulatorChange()">
          <div class="flex justify-between text-[10px] text-slate-400">
            <span>100k</span>
            <span>1M (約15ターン)</span>
            <span>5M</span>
          </div>
        </div>

        <!-- Control 2: Cache Hit Rate -->
        <div class="bg-slate-800/80 p-4 rounded-xl border border-slate-700 space-y-2">
          <div class="flex justify-between items-center">
            <label class="text-xs font-semibold text-slate-300">キャッシュヒット率 (Hit Rate)</label>
            <span id="label-hit-rate" class="text-xs font-mono font-bold text-emerald-400">99.0 %</span>
          </div>
          <input type="range" id="slider-hit-rate" min="0" max="100" step="0.5" value="99.0"
                 class="w-full accent-emerald-500 cursor-pointer" oninput="onSimulatorChange()">
          <div class="flex justify-between text-[10px] text-slate-400">
            <span>0% (キャッシュ無効)</span>
            <span>80%</span>
            <span>99% (エージェント実測)</span>
          </div>
        </div>

        <!-- Control 3: Output Tokens -->
        <div class="bg-slate-800/80 p-4 rounded-xl border border-slate-700 space-y-2">
          <div class="flex justify-between items-center">
            <label class="text-xs font-semibold text-slate-300">出力トークン (Output Tokens)</label>
            <span id="label-output-tokens" class="text-xs font-mono font-bold text-purple-400">3,500</span>
          </div>
          <input type="range" id="slider-output-tokens" min="500" max="50000" step="500" value="3500"
                 class="w-full accent-purple-500 cursor-pointer" oninput="onSimulatorChange()">
          <div class="flex justify-between text-[10px] text-slate-400">
            <span>500</span>
            <span>3.5k (対入力0.35%)</span>
            <span>50k</span>
          </div>
        </div>
      </div>
    </section>

    <!-- Interactive Table Section -->
    <section class="bg-white rounded-2xl p-6 md:p-8 shadow-sm border border-slate-200 space-y-6">
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 class="text-xl font-bold text-slate-900">モデル価格一覧表</h2>
          <p class="text-sm text-slate-500">カラムヘッダーをクリックすると昇順・降順にソートできます</p>
        </div>
        <!-- Search Input -->
        <div class="w-full md:w-72">
          <div class="relative">
            <input type="text" id="searchInput" placeholder="モデル名・スロットを検索..."
                   class="w-full px-4 py-2 pl-10 text-sm bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-white transition">
            <svg class="w-4 h-4 text-slate-400 absolute left-3.5 top-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
          </div>
        </div>
      </div>

      <!-- Provider Filter Buttons -->
      <div class="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-100" id="filterContainer">
        <button class="filter-btn active px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white transition shadow-sm" data-provider="all">
          すべて (22)
        </button>
      </div>

      <!-- Table Container -->
      <div class="overflow-x-auto rounded-xl border border-slate-200">
        <table class="w-full text-left text-sm" id="costTable">
          <thead class="bg-slate-50 text-slate-600 text-xs font-semibold uppercase tracking-wider select-none">
            <tr>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition" data-col="rank">順位 <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition" data-col="provider">Provider <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition" data-col="slot">Slot <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition" data-col="model">Model <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition text-right" data-col="cache">1M Cache ($) <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition text-right" data-col="input">1M Input ($) <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition text-right" data-col="output">1M Output ($) <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition text-right bg-blue-50/60 text-blue-900" data-col="agent_cost">
                Agent Cost ($) <span class="sort-icon sort-asc"></span>
              </th>
              <th class="px-4 py-3.5 cursor-pointer hover:bg-slate-100 transition text-right" data-col="total">標準合計 ($) <span class="sort-icon"></span></th>
              <th class="px-4 py-3.5 text-center">公式Link</th>
              <th class="px-4 py-3.5">備考</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 bg-white" id="tableBody">
            <!-- Rendered by JS -->
          </tbody>
        </table>
      </div>
      <div class="text-xs text-slate-400 text-right" id="matchCount">22 件中 22 件表示</div>
    </section>

    <!-- Footer -->
    <footer class="text-center text-xs text-slate-400 py-4">
      LLM API Cost Management Tool • Data updated: {date_str}
    </footer>

  </div>

  <!-- Client-side script -->
  <script>
    const RAW_DATA = {json_payload};
    const PROVIDER_ORDER = {providers_json};

    let currentFilter = 'all';
    let searchQuery = '';
    let sortColumn = 'agent_cost';
    let sortAsc = true;

    // Simulator State
    let simInputTokens = 1000000;
    let simHitRate = 0.99;
    let simOutputTokens = 3500;

    function calcAgentCost(item, inTokens, hitRate, outTokens) {{
      const missTokens = inTokens * (1.0 - hitRate);
      const hitTokens = inTokens * hitRate;
      return (missTokens * item.input + hitTokens * item.cache + outTokens * item.output) / 1000000.0;
    }}

    function updateCalculatedCosts() {{
      RAW_DATA.forEach(item => {{
        item.current_agent_cost = calcAgentCost(item, simInputTokens, simHitRate, simOutputTokens);
      }});
    }}

    // Initial calculation
    updateCalculatedCosts();

    // Initialize Provider Filters
    const filterContainer = document.getElementById('filterContainer');
    PROVIDER_ORDER.forEach(prov => {{
      const count = RAW_DATA.filter(d => d.provider === prov).length;
      if (count > 0) {{
        const btn = document.createElement('button');
        btn.className = 'filter-btn px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 transition shadow-sm';
        btn.dataset.provider = prov;
        btn.textContent = `${{prov}} (${{count}})`;
        filterContainer.appendChild(btn);
      }}
    }});

    // Filter Buttons Event
    filterContainer.addEventListener('click', (e) => {{
      const btn = e.target.closest('.filter-btn');
      if (!btn) return;
      document.querySelectorAll('.filter-btn').forEach(b => {{
        b.className = 'filter-btn px-3 py-1.5 rounded-lg text-xs font-semibold bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 transition shadow-sm';
      }});
      btn.className = 'filter-btn active px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-900 text-white transition shadow-sm';
      currentFilter = btn.dataset.provider;
      render();
    }});

    // Search Input Event
    document.getElementById('searchInput').addEventListener('input', (e) => {{
      searchQuery = e.target.value.toLowerCase().trim();
      render();
    }});

    // Table Header Click for Sorting
    document.querySelectorAll('thead th[data-col]').forEach(th => {{
      th.addEventListener('click', () => {{
        const col = th.dataset.col;
        if (sortColumn === col) {{
          sortAsc = !sortAsc;
        }} else {{
          sortColumn = col;
          sortAsc = true;
        }}
        // Update header classes
        document.querySelectorAll('thead th[data-col] span').forEach(span => {{
          span.className = 'sort-icon';
        }});
        const activeSpan = th.querySelector('span');
        if (activeSpan) {{
          activeSpan.className = sortAsc ? 'sort-icon sort-asc' : 'sort-icon sort-desc';
        }}
        render();
      }});
    }});

    function formatUSD(val) {{
      if (val === undefined || val === null) return '-';
      if (val < 0.01) return '$' + val.toFixed(4);
      if (val < 1.0) return '$' + val.toFixed(3);
      return '$' + val.toFixed(2);
    }}

    function onSimulatorChange() {{
      const sliderIn = document.getElementById('slider-input-tokens');
      const sliderHit = document.getElementById('slider-hit-rate');
      const sliderOut = document.getElementById('slider-output-tokens');

      simInputTokens = parseInt(sliderIn.value, 10);
      simHitRate = parseFloat(sliderHit.value) / 100.0;
      simOutputTokens = parseInt(sliderOut.value, 10);

      document.getElementById('label-input-tokens').textContent = simInputTokens.toLocaleString();
      document.getElementById('label-hit-rate').textContent = (simHitRate * 100).toFixed(1) + ' %';
      document.getElementById('label-output-tokens').textContent = simOutputTokens.toLocaleString();

      updateCalculatedCosts();
      render();
    }}

    function resetSimulator() {{
      document.getElementById('slider-input-tokens').value = 1000000;
      document.getElementById('slider-hit-rate').value = 99.0;
      document.getElementById('slider-output-tokens').value = 3500;
      onSimulatorChange();
    }}

    function render() {{
      let filtered = RAW_DATA.filter(item => {{
        const matchProvider = (currentFilter === 'all' || item.provider === currentFilter);
        const matchSearch =
          !searchQuery ||
          item.model.toLowerCase().includes(searchQuery) ||
          item.slot.toLowerCase().includes(searchQuery) ||
          item.provider.toLowerCase().includes(searchQuery) ||
          item.note.toLowerCase().includes(searchQuery);
        return matchProvider && matchSearch;
      }});

      // Sort
      filtered.sort((a, b) => {{
        let res = 0;
        if (sortColumn === 'rank') {{
          res = a.default_rank - b.default_rank;
        }} else if (sortColumn === 'provider') {{
          res = PROVIDER_ORDER.indexOf(a.provider) - PROVIDER_ORDER.indexOf(b.provider);
          if (res === 0) res = a.current_agent_cost - b.current_agent_cost;
        }} else if (sortColumn === 'slot') {{
          res = a.slot.localeCompare(b.slot);
        }} else if (sortColumn === 'model') {{
          res = a.model.localeCompare(b.model);
        }} else if (sortColumn === 'input') {{
          res = a.input - b.input;
        }} else if (sortColumn === 'cache') {{
          res = a.cache - b.cache;
        }} else if (sortColumn === 'output') {{
          res = a.output - b.output;
        }} else if (sortColumn === 'agent_cost') {{
          res = a.current_agent_cost - b.current_agent_cost;
        }} else if (sortColumn === 'total') {{
          res = a.total - b.total;
        }}
        return sortAsc ? res : -res;
      }});

      const tbody = document.getElementById('tableBody');
      tbody.innerHTML = '';

      if (filtered.length === 0) {{
        tbody.innerHTML = '<tr><td colspan="11" class="text-center py-8 text-slate-400">該当するモデルが見つかりませんでした</td></tr>';
      }} else {{
        filtered.forEach((row, idx) => {{
          const tr = document.createElement('tr');
          tr.className = 'hover:bg-slate-50/80 transition-colors';
          tr.innerHTML = `
            <td class="px-4 py-3 font-mono text-slate-400 text-xs">${{idx + 1}}</td>
            <td class="px-4 py-3">
              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold text-white shadow-xs" style="background-color: ${{row.color}}">
                ${{row.provider}}
              </span>
            </td>
            <td class="px-4 py-3 font-medium text-slate-700 font-mono text-xs">${{row.slot}}</td>
            <td class="px-4 py-3 font-semibold text-slate-900">${{row.model}}</td>
            <td class="px-4 py-3 text-right font-mono text-slate-600">${{formatUSD(row.cache)}}</td>
            <td class="px-4 py-3 text-right font-mono text-slate-600">${{formatUSD(row.input)}}</td>
            <td class="px-4 py-3 text-right font-mono text-slate-600">${{formatUSD(row.output)}}</td>
            <td class="px-4 py-3 text-right font-mono font-bold text-blue-700 bg-blue-50/40">${{formatUSD(row.current_agent_cost)}}</td>
            <td class="px-4 py-3 text-right font-mono font-semibold text-slate-700">${{formatUSD(row.total)}}</td>
            <td class="px-4 py-3 text-center">
              ${{row.url ? `<a href="${{row.url}}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-2 py-1 bg-slate-100 hover:bg-blue-50 text-slate-600 hover:text-blue-600 rounded text-xs transition">公式 ↗</a>` : '-'}}
            </td>
            <td class="px-4 py-3 text-xs text-slate-500">${{row.note || '-'}}</td>
          `;
          tbody.appendChild(tr);
        }});

        document.getElementById('matchCount').textContent = `${{RAW_DATA.length}} 件中 ${{filtered.length}} 件表示`;
      }}
    }}

    function setGraphMode(mode) {{
      const img = document.getElementById('graph-img');
      const subtitle = document.getElementById('graph-subtitle');
      const btnAgent = document.getElementById('btn-graph-agent');
      const btnPrice = document.getElementById('btn-graph-price');
      const btnProv = document.getElementById('btn-graph-provider');
      const dlLink = document.getElementById('download-link');

      btnAgent.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-slate-900 transition';
      btnPrice.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-slate-900 transition';
      btnProv.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-600 hover:text-slate-900 transition';

      if (mode === 'agent') {{
        img.src = 'llm_cost_agent_by_price.png';
        subtitle.textContent = 'コーディングエージェント実効コスト順（キャッシュ99%・出力0.35%想定）';
        btnAgent.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-900 shadow-sm transition';
        if (dlLink) dlLink.href = 'llm_cost_agent_by_price.png';
      }} else if (mode === 'provider') {{
        img.src = 'llm_cost_by_provider.png';
        subtitle.textContent = 'Input (薄色) + Output (濃色) の積層バーグラフ（プロバイダー＆モデル順）';
        btnProv.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-900 shadow-sm transition';
        if (dlLink) dlLink.href = 'llm_cost_by_provider.png';
      }} else {{
        img.src = 'llm_cost_by_price.png';
        subtitle.textContent = 'Input (薄色) + Output (濃色) の積層バーグラフ（標準価格が安い順）';
        btnPrice.className = 'px-3 py-1.5 rounded-lg text-xs font-semibold bg-white text-slate-900 shadow-sm transition';
        if (dlLink) dlLink.href = 'llm_cost_by_price.png';
      }}
    }}

    // Initial render
    render();
  </script>
</body>
</html>
"""
    return html_content


def main():
    parser = argparse.ArgumentParser(description="Generate HTML dashboard from slots.json")
    parser.add_argument("--slots", default=str(SLOTS_PATH), help="Path to slots.json")
    parser.add_argument("--out", default=str(OUT_HTML), help="Path to output index.html")
    args = parser.parse_args()

    with open(args.slots, encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict) and "slots" in data and isinstance(data["slots"], list):
        slots_list = data["slots"]
    elif isinstance(data, list):
        slots_list = data
    else:
        slots_list = []

    date_str = datetime.date.today().isoformat()

    html_str = generate_html(slots_list, date_str)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_str, encoding="utf-8")
    print(f"saved HTML: {out_path}")


if __name__ == "__main__":
    main()
