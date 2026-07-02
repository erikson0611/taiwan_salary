#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate salary dashboard website from MOPS t100sb15 data (107-114年, 上市+上櫃)"""
import json
from statistics import median as stat_median, mean

def parse_num(s):
    if not s or str(s).strip() == '': return None
    s = str(s).replace(',','').strip()
    try: return float(s)
    except: return None

# ─── 1. Load consolidated MOPS salary data (107-114年, 上市+上櫃) ────────────
company_data = {}  # {code: {name, industry, type, years: {yr: {avg, median, count}}}}

with open('mops_salary_data.json', 'r', encoding='utf-8') as f:
    all_years_data = json.load(f)

for year_str, companies in all_years_data.items():
    yr = int(year_str)
    for c in companies:
        code   = c.get('code', '')
        avg    = c.get('avg')
        median = c.get('median')
        if not code or (not avg and not median): continue
        if code not in company_data:
            company_data[code] = {
                'name': c.get('name', ''),
                'industry': c.get('industry', ''),
                'type': c.get('type', 'sii'),
                'years': {}
            }
        d = company_data[code]
        cnt = c.get('count')
        if yr not in d['years']: d['years'][yr] = {}
        if avg    and avg    > 0: d['years'][yr]['avg']    = avg
        if median and median > 0: d['years'][yr]['median'] = median
        if cnt    and cnt    > 0: d['years'][yr]['count']  = int(cnt)

# ─── 2. Compute statistics ──────────────────────────────────────────────────
YEARS = [107, 108, 109, 110, 111, 112, 113, 114]

def wan(x):
    """Convert 仟元 to 萬元"""
    return round(x / 10, 2) if x is not None else None

yearly_stats = {}
for yr in YEARS:
    avgs = [d['years'][yr]['avg'] for d in company_data.values()
            if yr in d['years'] and 'avg' in d['years'][yr] and d['years'][yr]['avg'] > 0]
    meds = [d['years'][yr]['median'] for d in company_data.values()
            if yr in d['years'] and 'median' in d['years'][yr] and d['years'][yr]['median'] > 0]
    wpairs = [(d['years'][yr]['avg'], d['years'][yr]['count'])
              for d in company_data.values()
              if yr in d['years'] and d['years'][yr].get('avg', 0) > 0
              and d['years'][yr].get('count', 0) > 0]
    total_emp = sum(cnt for _, cnt in wpairs)
    avg_wt = wan(sum(a * cnt for a, cnt in wpairs) / total_emp) if total_emp > 0 else None
    yearly_stats[str(yr)] = {
        'count': len(avgs),
        'avg_mean': wan(mean(avgs)) if avgs else None,
        'avg_wt': avg_wt,
        'avg_median': wan(stat_median(avgs)) if avgs else None,
        'med_mean': wan(mean(meds)) if meds else None,
        'med_median': wan(stat_median(meds)) if meds else None,
    }

industry_stats = {}
for yr in YEARS:
    industries = {}
    for d in company_data.values():
        ind = d['industry']
        if yr in d['years'] and 'avg' in d['years'][yr] and d['years'][yr]['avg'] > 0:
            if ind not in industries: industries[ind] = []
            industries[ind].append({
                'avg': d['years'][yr]['avg'],
                'median': d['years'][yr].get('median')
            })
    industry_stats[str(yr)] = {}
    for ind, vals in industries.items():
        avgs = [v['avg'] for v in vals]
        meds = [v['median'] for v in vals if v['median'] is not None and v['median'] > 0]
        if len(avgs) < 2: continue
        industry_stats[str(yr)][ind] = {
            'count': len(avgs),
            'avg': wan(mean(avgs)),
            'median': wan(stat_median(meds)) if meds else None
        }

# Company list for table + historical chart
companies_list = []
for code, d in sorted(company_data.items()):
    entry = {
        'code': code, 'name': d['name'],
        'industry': d['industry'], 'type': d.get('type','sii'),
        'years': {}
    }
    for yr in YEARS:
        if yr in d['years']:
            ydata = {}
            if 'avg'    in d['years'][yr] and d['years'][yr]['avg']    > 0:
                ydata['avg']    = wan(d['years'][yr]['avg'])
            if 'median' in d['years'][yr] and d['years'][yr]['median'] > 0:
                ydata['median'] = wan(d['years'][yr]['median'])
            if 'count'  in d['years'][yr] and d['years'][yr]['count']  > 0:
                ydata['count']  = d['years'][yr]['count']
            if ydata:
                entry['years'][str(yr)] = ydata
    if entry['years']:
        companies_list.append(entry)

# Scatter data: per year, list of {x: count, yAvg, yMed, name, code, industry}
scatter_data = {}
for yr in YEARS:
    pts = []
    for d in company_data.values():
        if yr not in d['years']: continue
        yd = d['years'][yr]
        cnt = yd.get('count')
        avg_w = wan(yd.get('avg')) if yd.get('avg') and yd['avg'] > 0 else None
        med_w = wan(yd.get('median')) if yd.get('median') and yd['median'] > 0 else None
        if cnt and cnt > 0 and (avg_w or med_w):
            pts.append({
                'x': cnt,
                'avg': avg_w,
                'med': med_w,
                'name': d['name'],
                'code': list(company_data.keys())[list(company_data.values()).index(d)] if False else '',
                'industry': d['industry'],
            })
    # Attach code properly
    scatter_data[str(yr)] = pts

# Fix: rebuild with code
scatter_data = {}
for yr in YEARS:
    pts = []
    for code, d in company_data.items():
        if yr not in d['years']: continue
        yd = d['years'][yr]
        cnt   = yd.get('count')
        avg_w = wan(yd.get('avg'))    if yd.get('avg')    and yd['avg']    > 0 else None
        med_w = wan(yd.get('median')) if yd.get('median') and yd['median'] > 0 else None
        if cnt and cnt > 0 and (avg_w or med_w):
            pts.append({'x': cnt, 'avg': avg_w, 'med': med_w,
                        'name': d['name'], 'code': code, 'industry': d['industry']})
    scatter_data[str(yr)] = pts

# Distribution (in 萬元 buckets)
buckets_wan = list(range(0, 601, 20))  # 0-600萬, 20萬 buckets
dist = {}
for yr in YEARS:
    avgs_yr = [wan(d['years'][yr]['avg']) for d in company_data.values()
               if yr in d['years'] and 'avg' in d['years'][yr] and d['years'][yr]['avg'] > 0]
    counts = [0] * (len(buckets_wan) - 1)
    for v in avgs_yr:
        if v is None: continue
        for i in range(len(buckets_wan) - 1):
            if buckets_wan[i] <= v < buckets_wan[i+1]:
                counts[i] += 1
                break
    dist[str(yr)] = counts

industries_all = sorted(set(d['industry'] for d in company_data.values() if d['industry']))

print(f"Total companies: {len(companies_list)}")
for yr in YEARS:
    s = yearly_stats[str(yr)]
    print(f"{yr}年: {s['count']}家, avg={s['avg_mean']}萬, avg_wt={s['avg_wt']}萬, med_median={s['med_median']}萬")

# ─── 3. Generate HTML ────────────────────────────────────────────────────────
DATA_JS = f"""
const YEARLY_STATS = {json.dumps(yearly_stats, ensure_ascii=False)};
const INDUSTRY_STATS = {json.dumps(industry_stats, ensure_ascii=False)};
const COMPANIES = {json.dumps(companies_list, ensure_ascii=False)};
const DIST = {json.dumps(dist, ensure_ascii=False)};
const DIST_LABELS = {json.dumps([str(b) for b in buckets_wan[:-1]], ensure_ascii=False)};
const INDUSTRIES_ALL = {json.dumps(industries_all, ensure_ascii=False)};
const SCATTER = {json.dumps(scatter_data, ensure_ascii=False)};
const YEARS = [107,108,109,110,111,112,113,114];
const toAD = yr => yr + 1911;
const YEAR_LABELS = YEARS.map(y => toAD(y)+'年');
"""

HTML = '''<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>台灣薪資觀測站 by Eric Chang</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@400;600;700&family=Noto+Sans+TC:wght@300;400;500;700&family=IBM+Plex+Mono:wght@400;600&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
:root {
  --ground: #EDE8DF;
  --surface: #FDFAF5;
  --surface-2: #F5F0E7;
  --text: #1E1A12;
  --text-2: #8A7E72;
  --accent: #9B6734;
  --accent-light: #EEE0CC;
  --teal: #4E7A5C;
  --teal-light: #D5E8DC;
  --hero-bg: #6E6248;
  --border: #DDD5C5;
  --font-display: 'Noto Serif TC', Georgia, serif;
  --font-body: 'Noto Sans TC', sans-serif;
  --font-mono: 'IBM Plex Mono', monospace;
  --r: 20px;
  --shadow: 0 4px 32px rgba(30,26,18,.06);
}
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { font-size: 16px; scroll-behavior: smooth; }
body { font-family: var(--font-body); background: var(--ground); color: var(--text); line-height: 1.7; }

/* NAV */
nav {
  position: sticky; top: 0; z-index: 100;
  background: var(--hero-bg); padding: 0 3rem;
  display: flex; align-items: center; justify-content: space-between;
  height: 60px; border-bottom: 1px solid rgba(255,255,255,.05);
}
.nav-brand { font-family: var(--font-display); font-size: 1.25rem; font-weight: 700; color: #fff; letter-spacing: .04em; }
.nav-brand span { color: var(--accent); filter: brightness(1.7); }
.nav-links { display: flex; gap: 2rem; list-style: none; }
.nav-links a { color: rgba(255,255,255,.85); text-decoration: none; font-size: 1.05rem; transition: color .2s; letter-spacing: .02em; }
.nav-links a:hover { color: #fff; }

/* YEAR SELECTOR */
.year-bar {
  background: var(--hero-bg); border-top: 1px solid rgba(255,255,255,.12);
  padding: 1.1rem 3rem; display: flex; align-items: center; gap: 1.25rem; flex-wrap: wrap;
}
.year-bar label { color: rgba(255,255,255,.8); font-size: .95rem; letter-spacing: .12em; text-transform: uppercase; font-family: var(--font-mono); }
.author-badge {
  display: inline-flex; align-items: center; gap: .45rem;
  margin-left: auto; padding: .4rem 1rem; border-radius: 20px;
  background: #0A66C2; color: #fff; text-decoration: none;
  font-size: .85rem; font-weight: 600; letter-spacing: .01em;
  transition: filter .2s, transform .2s; flex-shrink: 0;
}
.author-badge:hover { filter: brightness(1.15); transform: translateY(-1px); }
.author-badge svg { flex-shrink: 0; }
.year-pills { display: flex; gap: .5rem; flex-wrap: wrap; }
.pill {
  background: transparent; border: 1px solid rgba(255,255,255,.35);
  color: rgba(255,255,255,.85); padding: .45rem 1.25rem; border-radius: 24px;
  cursor: pointer; font-family: var(--font-mono); font-size: 1rem;
  transition: all .2s;
}
.pill:hover { border-color: rgba(155,103,52,.95); color: #fff; }
.pill.active { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }
.pill.new-data { border-color: rgba(78,122,92,.45); }
.pill.new-data.active { background: var(--teal); border-color: var(--teal); }

/* HERO */
#hero {
  background: var(--hero-bg);
  padding: 4.5rem 3rem 5.5rem;
  position: relative; overflow: hidden;
}
#hero::before {
  content: '';
  position: absolute; top: -30%; right: -8%;
  width: 700px; height: 700px;
  background: radial-gradient(circle, rgba(155,103,52,.07) 0%, transparent 65%);
  pointer-events: none;
}
.hero-eyebrow {
  font-size: 1rem; letter-spacing: .14em; text-transform: uppercase;
  color: rgba(255,255,255,.8); font-family: var(--font-mono); margin-bottom: 1.75rem;
}
.hero-layout { display: grid; grid-template-columns: 1fr 1fr; gap: 3.5rem; align-items: end; max-width: 1200px; }
.hero-year-label {
  font-family: var(--font-mono); font-size: 1.05rem;
  color: rgba(255,255,255,.8); margin-bottom: .4rem; letter-spacing: .07em;
}
.hero-big-num {
  font-family: var(--font-display); font-size: clamp(3.5rem, 8vw, 7.5rem);
  font-weight: 700; color: #fff; line-height: 1;
  letter-spacing: -.01em;
}
.hero-big-num .unit { font-size: .27em; color: rgba(255,255,255,.8); font-weight: 400; margin-left: .35em; font-family: var(--font-body); letter-spacing: .02em; }
.hero-big-sub { color: rgba(255,255,255,.82); font-size: 1.15rem; margin-top: .85rem; line-height: 1.65; }
.hero-stats { display: flex; flex-direction: column; gap: 2rem; padding-bottom: .5rem; }
.hero-stat-card {
  background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.18);
  border-radius: var(--r); padding: 1.75rem 2rem;
}
.hsc-label { font-size: .95rem; color: rgba(255,255,255,.8); letter-spacing: .08em; text-transform: uppercase; margin-bottom: .45rem; font-family: var(--font-mono); }
.hsc-val { font-family: var(--font-mono); font-size: 2.6rem; font-weight: 600; color: #fff; }
.hsc-val.teal { color: var(--teal); filter: brightness(1.75); }
.hsc-val.gold { color: var(--accent); filter: brightness(1.55); }
.hsc-sub { font-size: 1rem; color: rgba(255,255,255,.8); margin-top: .35rem; line-height: 1.55; }

/* MAIN */
.main { max-width: 1440px; margin: 0 auto; padding: 4.5rem 3rem; display: flex; flex-direction: column; gap: 4.5rem; }

.section-head { display: flex; align-items: baseline; gap: 1rem; margin-bottom: 2rem; }
.section-title { font-family: var(--font-display); font-size: 1.4rem; font-weight: 600; color: var(--text); letter-spacing: .01em; }
.section-count { font-family: var(--font-mono); font-size: .75rem; color: var(--text-2); }

.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--r); box-shadow: var(--shadow); padding: 2.25rem 2.5rem;
}

.chart-wrap { position: relative; height: 400px; }

.industry-wrap { position: relative; height: 660px; }
.dist-wrap { position: relative; height: 380px; }

.legend { display: flex; align-items: center; gap: 1.75rem; margin-bottom: 1.5rem; flex-wrap: wrap; }
.legend-item { display: flex; align-items: center; gap: .5rem; font-size: .82rem; color: var(--text-2); }
.legend-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.outlier-toggle {
  display: inline-flex; align-items: center; gap: .4rem;
  font-size: .82rem; color: var(--text-2); cursor: pointer; margin-left: auto;
  user-select: none;
}
.outlier-toggle input { cursor: pointer; accent-color: var(--teal); width: 15px; height: 15px; }
.legend-dash { width: 18px; height: 2px; flex-shrink: 0; border-top: 2px dashed; }

/* COMPANY COMPARISON */
.co-chips {
  display: flex; flex-wrap: wrap; gap: .55rem;
  min-height: 2.5rem; align-items: center; padding: .6rem 0;
}
.co-chips-placeholder { font-size: .88rem; color: var(--text-2); }
.co-chip {
  display: inline-flex; align-items: center; gap: .35rem;
  padding: .3rem .6rem .3rem .85rem;
  border: 1.5px solid var(--accent); border-radius: 20px;
  font-size: .85rem; background: var(--accent-light); color: var(--text);
}
.co-chip-code { font-family: var(--font-mono); font-size: .72rem; color: var(--text-2); margin-right: .1rem; }
.co-chip-remove {
  background: none; border: none; cursor: pointer;
  color: var(--text-2); font-size: 1.1rem; line-height: 1;
  padding: 0 .15rem; transition: color .15s;
}
.co-chip-remove:hover { color: var(--text); }
.history-chart-wrap { position: relative; height: 360px; margin-top: 1rem; }
.modal-table { width: 100%; border-collapse: collapse; font-size: .85rem; margin-top: 1.5rem; }
.history-table { min-width: 500px; }
.modal-table th { background: var(--surface-2); padding: .7rem 1rem; text-align: left;
  font-weight: 500; color: var(--text-2); font-size: .72rem; letter-spacing: .06em;
  text-transform: uppercase; border-bottom: 1px solid var(--border); }
.modal-table td { padding: .7rem 1rem; border-bottom: 1px solid var(--border); font-family: var(--font-mono); font-size: .82rem; }
.modal-table tr:last-child td { border-bottom: none; }

/* COMPANY SEARCH */
#companySearchBar {
  display: flex; gap: .75rem; margin-bottom: 1rem; align-items: center; flex-wrap: wrap;
}
.company-search-input {
  flex: 1; min-width: 240px; padding: .8rem 1.25rem;
  border: 1.5px solid var(--border); border-radius: 12px;
  font-family: var(--font-body); font-size: .95rem; color: var(--text);
  background: var(--surface); outline: none; transition: border-color .2s;
}
.company-search-input:focus { border-color: var(--accent); }
.search-btn {
  padding: .8rem 1.4rem; background: var(--accent); color: #fff;
  border: none; border-radius: 12px; cursor: pointer; font-size: .9rem;
  font-family: var(--font-body); font-weight: 500; transition: opacity .15s;
}
.search-btn:hover { opacity: .85; }
.search-suggestions {
  background: var(--surface); border: 1.5px solid var(--border);
  border-radius: 14px; box-shadow: var(--shadow); position: absolute;
  z-index: 50; width: 100%; max-height: 260px; overflow-y: auto;
  display: none;
}
.search-suggestions.open { display: block; }
.suggestion-item {
  padding: .7rem 1.25rem; cursor: pointer; display: flex;
  align-items: center; gap: .75rem; border-bottom: 1px solid var(--border);
  transition: background .1s;
}
.suggestion-item:hover { background: var(--surface-2); }
.suggestion-item:last-child { border-bottom: none; }
.sug-code { font-family: var(--font-mono); font-size: .75rem; color: var(--text-2); min-width: 40px; }
.sug-name { font-weight: 500; font-size: .9rem; }
.sug-industry { font-size: .75rem; color: var(--text-2); margin-left: auto; }
.search-wrap { position: relative; flex: 1; }

/* TABLE */
.table-controls { display: flex; gap: .75rem; flex-wrap: wrap; margin-bottom: 1.25rem; align-items: center; }
.search-input {
  flex: 1; min-width: 200px; padding: .6rem 1rem;
  border: 1.5px solid var(--border); border-radius: 10px;
  font-family: var(--font-body); font-size: .9rem; color: var(--text);
  background: var(--surface-2); outline: none; transition: border-color .15s;
}
.search-input:focus { border-color: var(--teal); }
.select-filter {
  padding: .6rem 1rem; border: 1.5px solid var(--border); border-radius: 10px;
  font-family: var(--font-body); font-size: .85rem; color: var(--text);
  background: var(--surface-2); outline: none; cursor: pointer; min-width: 140px;
}
.year-select-table {
  padding: .6rem 1rem; border: 1.5px solid var(--border); border-radius: 10px;
  font-family: var(--font-mono); font-size: .85rem; color: var(--text);
  background: var(--surface-2); outline: none; cursor: pointer;
}
.type-select {
  padding: .6rem 1rem; border: 1.5px solid var(--border); border-radius: 10px;
  font-family: var(--font-body); font-size: .85rem; color: var(--text);
  background: var(--surface-2); outline: none; cursor: pointer;
}
.result-count { font-family: var(--font-mono); font-size: .78rem; color: var(--text-2); white-space: nowrap; }
.table-outer { overflow-x: auto; border-radius: 12px; border: 1px solid var(--border); }
table { width: 100%; border-collapse: collapse; font-size: .87rem; }
th {
  background: var(--surface-2); padding: .9rem .85rem; text-align: left;
  font-weight: 500; color: var(--text-2); font-size: .73rem; letter-spacing: .06em;
  text-transform: uppercase; border-bottom: 1px solid var(--border);
  white-space: nowrap; cursor: pointer; user-select: none;
}
th:hover { color: var(--text); }
th .sort-icon { opacity: .3; margin-left: .3rem; }
th.sort-asc .sort-icon, th.sort-desc .sort-icon { opacity: 1; color: var(--teal); }
td { padding: .85rem .85rem; border-bottom: 1px solid #EAE3D8; vertical-align: middle; white-space: nowrap; }
tr:last-child td { border-bottom: none; }
tr:hover td { background: #F7F3EC; }
.td-code { font-family: var(--font-mono); font-size: .78rem; color: var(--text-2); }
.td-name { font-weight: 500; }
.td-link { cursor: pointer; color: var(--text); text-decoration: none; }
.td-link:hover { color: var(--teal); text-decoration: underline; }
.industry-badge {
  display: inline-block; padding: .18rem .55rem; border-radius: 5px;
  background: var(--surface-2); color: var(--text-2); font-size: .73rem;
  white-space: nowrap;
}
.type-badge-sii { background: #EBF0F8; color: #4A68B0; }
.type-badge-otc { background: #E8EFE9; color: #4E7A5C; }
.td-num { font-family: var(--font-mono); text-align: right; white-space: nowrap; }
.td-num.high { color: var(--accent); font-weight: 600; }
.td-num.na { color: var(--border); }
.pagination { display: flex; align-items: center; justify-content: space-between; margin-top: 1.5rem; flex-wrap: wrap; gap: .5rem; }
.page-info { font-family: var(--font-mono); font-size: .78rem; color: var(--text-2); }
.page-btns { display: flex; gap: .4rem; }
.page-btn {
  background: var(--surface); border: 1.5px solid var(--border); color: var(--text);
  padding: .4rem .9rem; border-radius: 8px; cursor: pointer; font-size: .82rem;
  transition: all .15s;
}
.page-btn:hover:not(:disabled) { background: var(--teal); border-color: var(--teal); color: #fff; }
.page-btn:disabled { opacity: .3; cursor: not-allowed; }

/* NOTE */
.data-note {
  background: var(--accent-light); border-left: 3px solid var(--accent);
  border-radius: 0 var(--r) var(--r) 0; padding: .9rem 1.25rem;
  font-size: .82rem; color: #6A4018; margin-bottom: 1.5rem;
}
.hint-note {
  background: var(--teal-light); border-left: 3px solid var(--teal);
  border-radius: 0 var(--r) var(--r) 0; padding: .9rem 1.25rem;
  font-size: .82rem; color: #2E4A38; margin-bottom: 1.25rem;
}

/* SCATTER */
.scatter-controls {
  display: flex; flex-wrap: wrap; align-items: center; gap: .75rem;
  margin-bottom: 1.5rem; padding-bottom: 1.5rem;
  border-bottom: 1px solid var(--border);
}
.scatter-ctrl-label { font-size: .72rem; color: var(--text-2); letter-spacing: .07em; text-transform: uppercase; font-family: var(--font-mono); white-space: nowrap; }
.scatter-pills { display: flex; gap: .4rem; flex-wrap: wrap; }
.sc-pill {
  background: transparent; border: 1.5px solid var(--border);
  color: var(--text-2); padding: .28rem .8rem; border-radius: 20px;
  cursor: pointer; font-size: .78rem; font-family: var(--font-mono);
  transition: all .15s;
}
.sc-pill:hover { border-color: var(--teal); color: var(--teal); }
.sc-pill.active { background: var(--teal); border-color: var(--teal); color: #fff; }
.scatter-range-wrap { display: flex; align-items: center; gap: .5rem; margin-left: auto; }
.sc-range-input {
  width: 88px; padding: .32rem .65rem; border: 1.5px solid var(--border);
  border-radius: 8px; font-family: var(--font-mono); font-size: .8rem;
  color: var(--text); background: var(--surface-2); outline: none;
}
.sc-range-input:focus { border-color: var(--teal); }
.scatter-row { display: grid; grid-template-columns: 1fr 1fr; gap: 2.5rem; }
.scatter-row > div { min-width: 0; }
.scatter-chart-title { font-size: .72rem; font-weight: 500; color: var(--text-2); margin-bottom: .75rem; font-family: var(--font-mono); letter-spacing: .07em; text-transform: uppercase; }
.scatter-wrap { position: relative; height: 440px; max-width: 100%; }
.chart-wrap, .industry-wrap, .dist-wrap, .history-chart-wrap { max-width: 100%; }
@media (max-width: 768px) { .scatter-row { grid-template-columns: 1fr; } }

footer {
  background: var(--hero-bg); color: rgba(255,255,255,.75);
  text-align: center; padding: 3rem 3rem; font-size: 1rem; margin-top: 3rem;
  line-height: 1.9;
}

/* ─── MOBILE ─────────────────────────────────────────────────────────── */
@media (max-width: 768px) {
  .hero-layout { grid-template-columns: 1fr; }
  .hero-big-num { font-size: 3.5rem; }
  .main { padding: 2.5rem 1.25rem; gap: 3rem; }
  #hero { padding: 2.5rem 1.25rem 3rem; }
  .year-bar { padding: .9rem 1.25rem; }

  /* nav: keep links reachable via horizontal swipe instead of hiding them */
  nav { padding: 0 1.25rem; }
  nav .nav-links {
    gap: 1.4rem; overflow-x: auto; max-width: 56vw;
    -webkit-overflow-scrolling: touch; scrollbar-width: none;
  }
  nav .nav-links::-webkit-scrollbar { display: none; }
  nav .nav-links li { flex-shrink: 0; }
  .author-badge { margin-left: 0; width: 100%; justify-content: center; }

  /* reclaim horizontal space spent on padding */
  .card { padding: 1.5rem 1.25rem; }
  .hero-stat-card { padding: 1.25rem 1.5rem; }
  .hero-stats { gap: 1.25rem; }
  footer { padding: 2.5rem 1.25rem; }

  /* charts: shrink the simpler ones, keep the 35-bar industry ranking tall for legibility */
  .chart-wrap { height: 300px; }
  .dist-wrap { height: 300px; }
  .scatter-wrap { height: 320px; }
  .history-chart-wrap { height: 300px; }
  .legend { gap: .7rem 1.1rem; }
  .legend-item { font-size: .78rem; }

  /* form controls: stack full-width instead of wrapping into uneven rows */
  .table-controls, .scatter-controls { flex-direction: column; align-items: stretch; }
  .table-controls .search-input, .table-controls .select-filter,
  .table-controls .year-select-table, .table-controls .type-select { width: 100%; }
  .table-controls .result-count { text-align: right; }
  .scatter-range-wrap { margin-left: 0; width: 100%; flex-wrap: wrap; }
  .sc-range-input { flex: 1 1 80px; width: auto; min-width: 0; }
  #scatterPointCount { flex-basis: 100%; }
  .outlier-toggle { margin-left: 0; }
  #companySearchBar { flex-direction: column; align-items: stretch; }

  /* data table: trim padding so more columns fit before the scroll kicks in */
  th, td { padding: .65rem .6rem; font-size: .8rem; }
  .history-table { min-width: 420px; }
}

@media (max-width: 420px) {
  .hero-big-num { font-size: 2.9rem; }
  .hsc-val { font-size: 2.1rem; }
  .pill { padding: .4rem .95rem; font-size: .88rem; }
}
</style>
</head>
<body>

<nav>
  <div class="nav-brand">薪資<span>觀測站</span></div>
  <ul class="nav-links">
    <li><a href="#hero">總覽</a></li>
    <li><a href="#trends">趨勢</a></li>
    <li><a href="#industry">產業</a></li>
    <li><a href="#scatter">人數薪資分布</a></li>
    <li><a href="#companies">完整列表</a></li>
    <li><a href="#company-history">個股查詢</a></li>
  </ul>
</nav>

<div class="year-bar">
  <label>切換年度</label>
  <div class="year-pills">
    <button class="pill" data-yr="107" onclick="setYear(107)">2018年</button>
    <button class="pill new-data" data-yr="108" onclick="setYear(108)">2019年</button>
    <button class="pill new-data" data-yr="109" onclick="setYear(109)">2020年</button>
    <button class="pill new-data" data-yr="110" onclick="setYear(110)">2021年</button>
    <button class="pill new-data" data-yr="111" onclick="setYear(111)">2022年</button>
    <button class="pill new-data" data-yr="112" onclick="setYear(112)">2023年</button>
    <button class="pill new-data" data-yr="113" onclick="setYear(113)">2024年</button>
    <button class="pill new-data active" data-yr="114" onclick="setYear(114)">2025年</button>
  </div>
  <span style="font-size:.95rem;color:rgba(255,255,255,.8)">2018年: 上市 ｜ 2019–2025年: 上市+上櫃</span>
  <a href="https://www.linkedin.com/in/eric-chang-data/" target="_blank" rel="noopener" class="author-badge">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20.45 20.45h-3.55v-5.57c0-1.33-.02-3.03-1.85-3.03-1.85 0-2.14 1.45-2.14 2.94v5.66H9.36V9h3.41v1.56h.05c.47-.9 1.63-1.85 3.36-1.85 3.6 0 4.27 2.37 4.27 5.45v6.29zM5.34 7.43a2.06 2.06 0 1 1 0-4.12 2.06 2.06 0 0 1 0 4.12zM7.12 20.45H3.56V9h3.56v11.45z"/></svg>
    <span>作者：Eric Chang</span>
  </a>
</div>

<section id="hero">
  <div style="max-width:1200px">
    <div class="hero-eyebrow">台灣上市上櫃公司 · 非擔任主管職務全時員工薪資 · 2018–2025年</div>
    <div class="hero-layout">
      <div class="hero-main">
        <div class="hero-year-label" id="hero-year-label">2025年度</div>
        <div class="hero-big-num">
          <span id="hero-num-val">93.3</span><span class="unit">萬元／人</span>
        </div>
        <div class="hero-big-sub">整體加權平均薪資（依員工人數加權）｜ <span id="hero-co-count">1767</span> 家公司</div>
      </div>
      <div class="hero-stats">
        <div class="hero-stat-card">
          <div class="hsc-label">各公司平均薪資的中位數</div>
          <div class="hsc-val gold" id="hero-avg-median">82.2</div>
          <div class="hsc-sub">萬元／人（消除極端值後的中央值）</div>
        </div>
        <div class="hero-stat-card">
          <div class="hsc-label">各公司薪資中位數的平均</div>
          <div class="hsc-val teal" id="hero-med-mean">81.1</div>
          <div class="hsc-sub">萬元／人（2019年起有中位數資料）</div>
        </div>
      </div>
    </div>
  </div>
</section>

<div class="main">

  <section id="trends">
    <div class="section-head">
      <div class="section-title">歷年薪資趨勢</div>
      <div class="section-count">2018–2025年</div>
    </div>
    <div class="card">
      <div class="legend">
        <div class="legend-item"><div class="legend-dot" style="background:var(--accent)"></div>整體加權平均薪資（依員工人數加權）</div>
        <div class="legend-item"><div class="legend-dot" style="background:var(--teal)"></div>中位數均值（各公司薪資中位數的均值）</div>
        <div class="legend-item">
          <div style="width:18px;height:0;border-top:2px dashed #8B7BAA;flex-shrink:0"></div>
          <span>平均薪資中位數（各公司平均薪資的中位數）</span>
        </div>
        <label class="outlier-toggle"><input type="checkbox" id="trendOutlierToggle" onchange="toggleTrendOutliers()">排除極端值</label>
      </div>
      <div class="chart-wrap"><canvas id="trendChart"></canvas></div>
    </div>
  </section>

  <section id="industry">
    <div class="section-head">
      <div class="section-title">各產業平均薪資排名</div>
      <div class="section-count" id="industry-year-label">2025年</div>
    </div>
    <div class="card">
      <div class="legend" style="font-size:.78rem">
        <div class="legend-item"><div class="legend-dot" style="background:var(--accent)"></div>平均薪資（顏色深淺表示高低）</div>
        <div class="legend-item"><div class="legend-dash" style="border-color:#8B7BAA"></div>薪資中位數</div>
        <label class="outlier-toggle"><input type="checkbox" id="industryOutlierToggle" onchange="toggleIndustryOutliers()">排除極端值</label>
      </div>
      <div class="industry-wrap"><canvas id="industryChart"></canvas></div>
    </div>
  </section>

  <section id="dist">
    <div class="section-head">
      <div class="section-title">薪資分布</div>
      <div class="section-count" id="dist-year-label">2025年</div>
    </div>
    <div class="card">
      <div class="legend" style="font-size:.78rem">
        <div class="legend-item"><div class="legend-dot" style="background:var(--teal)"></div>公司家數（萬元/人 區間）</div>
        <label class="outlier-toggle"><input type="checkbox" id="distOutlierToggle" onchange="toggleDistOutliers()">排除極端值</label>
      </div>
      <div class="dist-wrap"><canvas id="distChart"></canvas></div>
    </div>
  </section>

  <!-- ─── SCATTER ──────────────────────────────────────────────────────── -->
  <section id="scatter">
    <div class="section-head">
      <div class="section-title">員工人數 vs 薪資分布</div>
      <div class="section-count" id="scatter-year-label">2025年</div>
    </div>
    <div class="card">
      <div class="scatter-controls">
        <span class="scatter-ctrl-label">員工人數篩選</span>
        <div class="scatter-pills">
          <button class="sc-pill active" data-min="0"    data-max="999999" onclick="setScatterFilter(this,0,999999)">全部</button>
          <button class="sc-pill"        data-min="0"    data-max="99"     onclick="setScatterFilter(this,0,99)">＜ 100 人</button>
          <button class="sc-pill"        data-min="100"  data-max="499"    onclick="setScatterFilter(this,100,499)">100–499 人</button>
          <button class="sc-pill"        data-min="500"  data-max="1999"   onclick="setScatterFilter(this,500,1999)">500–1,999 人</button>
          <button class="sc-pill"        data-min="2000" data-max="9999"   onclick="setScatterFilter(this,2000,9999)">2,000–9,999 人</button>
          <button class="sc-pill"        data-min="10000" data-max="999999" onclick="setScatterFilter(this,10000,999999)">≥ 10,000 人</button>
        </div>
        <div class="scatter-range-wrap">
          <label class="scatter-ctrl-label">自訂人數範圍</label>
          <input type="number" id="scMinCount" placeholder="最少" min="0" class="sc-range-input" oninput="applyCustomRange()">
          <span style="color:var(--text-2)">—</span>
          <input type="number" id="scMaxCount" placeholder="最多" min="0" class="sc-range-input" oninput="applyCustomRange()">
          <span style="font-size:.8rem;color:var(--text-2)" id="scatterPointCount"></span>
        </div>
        <label class="outlier-toggle"><input type="checkbox" id="scatterOutlierToggle" onchange="toggleScatterOutliers()">排除極端值</label>
      </div>
      <div class="scatter-row">
        <div>
          <div class="scatter-chart-title">平均薪資 vs 員工人數</div>
          <div class="scatter-wrap"><canvas id="scatterAvg"></canvas></div>
        </div>
        <div>
          <div class="scatter-chart-title">薪資中位數 vs 員工人數</div>
          <div class="scatter-wrap"><canvas id="scatterMed"></canvas></div>
        </div>
      </div>
    </div>
  </section>

  <section id="companies">
    <div class="section-head">
      <div class="section-title">完整公司薪資列表</div>
      <div class="section-count" id="table-company-count"></div>
    </div>
    <div class="data-note">
      📌 2018年資料：MOPS 上市公司；2019–2025年：上市與上櫃公司。薪資單位：萬元新台幣／人／年。
    </div>
    <div class="card" style="margin-top:1rem">
      <div class="table-controls">
        <input type="text" class="search-input" id="searchInput" placeholder="搜尋公司名稱或代號…" oninput="filterTable()">
        <select class="select-filter" id="industryFilter" onchange="filterTable()">
          <option value="">所有產業</option>
        </select>
        <select class="year-select-table" id="tableYear" onchange="filterTable()">
          <option value="114">2025年</option>
          <option value="113">2024年</option>
          <option value="112">2023年</option>
          <option value="111">2022年</option>
          <option value="110">2021年</option>
          <option value="109">2020年</option>
          <option value="108">2019年</option>
          <option value="107">2018年</option>
        </select>
        <select class="type-select" id="typeFilter" onchange="filterTable()">
          <option value="">上市+上櫃</option>
          <option value="sii">上市</option>
          <option value="otc">上櫃</option>
        </select>
        <div class="result-count" id="resultCount"></div>
      </div>
      <div class="hint-note">💡 點選公司名稱可加入下方「個股歷史薪資走勢」，查看該公司歷年薪資變化趨勢，並可同時加入多達 8 家公司進行跨公司比較。</div>
      <div class="table-outer">
        <table id="companyTable">
          <thead>
            <tr>
              <th onclick="sortTable(\'code\',this)">代號<span class="sort-icon">↕</span></th>
              <th onclick="sortTable(\'name\',this)">公司名稱<span class="sort-icon">↕</span></th>
              <th onclick="sortTable(\'avg\',this)" style="text-align:right">平均數<span class="sort-icon">↕</span></th>
              <th onclick="sortTable(\'median\',this)" style="text-align:right">中位數<span class="sort-icon">↕</span></th>
              <th onclick="sortTable(\'count\',this)" style="text-align:right">員工人數<span class="sort-icon">↕</span></th>
              <th onclick="sortTable(\'industry\',this)">產業<span class="sort-icon">↕</span></th>
              <th>類別</th>
            </tr>
          </thead>
          <tbody id="tableBody"></tbody>
        </table>
      </div>
      <div class="pagination">
        <div class="page-info" id="pageInfo"></div>
        <div class="page-btns">
          <button class="page-btn" id="prevBtn" onclick="changePage(-1)">← 上頁</button>
          <button class="page-btn" id="nextBtn" onclick="changePage(1)">下頁 →</button>
        </div>
      </div>
    </div>
  </section>

  <section id="company-history">
    <div class="section-head">
      <div class="section-title">個股歷史薪資走勢</div>
      <div class="section-count">可同時比較多家公司</div>
    </div>
    <div class="card">
      <div id="companySearchBar">
        <div class="search-wrap">
          <input type="text" class="company-search-input" id="coSearchInput"
            placeholder="輸入公司名稱或股票代號，例如：台積電、2330…"
            oninput="onCoSearch()" autocomplete="off">
          <div class="search-suggestions" id="searchSuggestions"></div>
        </div>
      </div>
      <div id="coChips" class="co-chips">
        <span class="co-chips-placeholder">輸入後點選公司名稱加入比較（最多 8 家）。</span>
      </div>
      <div id="coHistoryPanel" style="display:none">
        <div class="history-chart-wrap"><canvas id="historyChartInline"></canvas></div>
        <div class="history-chart-title" style="margin-top:1.5rem;margin-bottom:.25rem;font-size:.8rem;font-weight:500;color:var(--text-2);letter-spacing:.04em;text-transform:uppercase">員工人數走勢</div>
        <div class="history-chart-wrap" style="height:200px"><canvas id="historyCountInline"></canvas></div>
        <div style="overflow-x:auto;border:1px solid var(--border);border-radius:8px;margin-top:1.5rem">
          <table class="modal-table history-table">
            <thead id="historyTableHead"></thead>
            <tbody id="historyTableBodyInline"></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

</div>

<footer>
  <p>資料來源：公開資訊觀測站（MOPS）「非擔任主管職務之全時員工薪資資訊彙總表」，2018–2025年</p>
  <p style="margin-top:.35rem">薪資單位：萬元新台幣／人／年 ｜ 2018年：上市公司 ｜ 2019–2025年：上市+上櫃公司 ｜ 僅供參考，不作任何投資建議</p>
</footer>

<script>
''' + DATA_JS + '''

// ─── State ────────────────────────────────────────────────────────────────
let currentYear = 114;
let trendChart, industryChart, distChart, histChart;
let tableData = [], filteredData = [], sortKey = 'avg', sortDir = -1, page = 1;
const PAGE_SIZE = 20;
const ACCENT = '#9B6734', TEAL = '#4E7A5C', PURPLE = '#8B7BAA';
const GRID = 'rgba(200,190,175,.38)';

Chart.defaults.font.family = "'Noto Sans TC', sans-serif";
Chart.defaults.color = '#5A6485';

// ─── Outlier exclusion helpers (IQR method, 1.5x fences) ───────────────────
let trendExcludeOutliers = false, industryExcludeOutliers = false,
    distExcludeOutliers = false, scatterExcludeOutliers = false;

function percentile(sortedArr, p) {
  const idx = (sortedArr.length - 1) * p;
  const lo = Math.floor(idx), hi = Math.ceil(idx);
  return lo === hi ? sortedArr[lo] : sortedArr[lo] + (sortedArr[hi] - sortedArr[lo]) * (idx - lo);
}
function iqrBounds(values) {
  if (values.length < 4) return [-Infinity, Infinity];
  const s = [...values].sort((a,b) => a-b);
  const q1 = percentile(s, .25), q3 = percentile(s, .75), iqr = q3 - q1;
  return [q1 - 1.5*iqr, q3 + 1.5*iqr];
}
function excludeOutliers(values) {
  const [lo, hi] = iqrBounds(values);
  return values.filter(v => v >= lo && v <= hi);
}
function jsMean(arr) { return arr.length ? arr.reduce((a,b)=>a+b,0)/arr.length : null; }
function jsMedian(arr) {
  if (!arr.length) return null;
  const s = [...arr].sort((a,b)=>a-b), mid = Math.floor(s.length/2);
  return s.length % 2 ? s[mid] : (s[mid-1]+s[mid])/2;
}

// ─── Trend Chart ──────────────────────────────────────────────────────────
function computeTrendStats(yr, exclude) {
  const avgs = [], meds = [], wpairs = [];
  COMPANIES.forEach(c => {
    const y = c.years[yr];
    if (!y) return;
    if (y.avg != null) avgs.push(y.avg);
    if (y.median != null) meds.push(y.median);
    if (y.avg != null && y.count) wpairs.push([y.avg, y.count]);
  });
  const avgsF = exclude ? excludeOutliers(avgs) : avgs;
  const medsF = exclude ? excludeOutliers(meds) : meds;
  let wpairsF = wpairs;
  if (exclude) {
    const [lo, hi] = iqrBounds(wpairs.map(p => p[0]));
    wpairsF = wpairs.filter(p => p[0] >= lo && p[0] <= hi);
  }
  const totalEmp = wpairsF.reduce((s,p) => s+p[1], 0);
  const avgWt = totalEmp > 0 ? wpairsF.reduce((s,p) => s+p[0]*p[1], 0)/totalEmp : null;
  return {
    avg_wt: avgWt, avg_mean: jsMean(avgsF), avg_median: jsMedian(avgsF),
    med_mean: jsMean(medsF), med_median: jsMedian(medsF)
  };
}
function trendStat(yr, key) {
  if (trendExcludeOutliers) return computeTrendStats(yr, true)[key];
  return YEARLY_STATS[yr]?.[key];
}
function toggleTrendOutliers() {
  trendExcludeOutliers = document.getElementById('trendOutlierToggle').checked;
  trendChart.data.datasets[0].data = YEARS.map(y => trendStat(y,'avg_wt') ?? trendStat(y,'avg_mean'));
  trendChart.data.datasets[1].data = YEARS.map(y => trendStat(y,'med_mean'));
  trendChart.data.datasets[2].data = YEARS.map(y => trendStat(y,'avg_median'));
  trendChart.update();
}
function initTrendChart() {
  const ctx = document.getElementById('trendChart').getContext('2d');
  trendChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: YEAR_LABELS,
      datasets: [
        { label: '整體加權平均薪資', data: YEARS.map(y => YEARLY_STATS[y]?.avg_wt ?? YEARLY_STATS[y]?.avg_mean),
          borderColor: ACCENT, backgroundColor: ACCENT+'20', borderWidth: 2.5,
          pointRadius: 5, pointHoverRadius: 7, fill: false, tension: .3, spanGaps: true },
        { label: '中位數均值', data: YEARS.map(y => YEARLY_STATS[y]?.med_mean),
          borderColor: TEAL, backgroundColor: TEAL+'20', borderWidth: 2.5,
          pointRadius: 5, pointHoverRadius: 7, fill: false, tension: .3, spanGaps: true },
        { label: '平均薪資中位數', data: YEARS.map(y => YEARLY_STATS[y]?.avg_median),
          borderColor: PURPLE, borderWidth: 2, pointRadius: 4, pointHoverRadius: 6,
          fill: false, tension: .3, spanGaps: true, borderDash: [5,3] }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: {
          label: c => ` ${c.dataset.label}: ${c.parsed.y !== null ? c.parsed.y.toFixed(1)+' 萬元' : '無資料'}`
        }}
      },
      scales: {
        x: { grid: { color: GRID }, offset: true, ticks: { autoSkip: false, font: { size: 10 },
          callback: function(val, idx) {
            const n = this.chart.data.labels.length;
            const step = this.chart.width < 360 ? 2 : 1;
            return (idx === n - 1 || idx % step === 0) ? this.getLabelForValue(val) : '';
          } } },
        y: { grid: { color: GRID },
          ticks: { callback: v => v+' 萬' },
          title: { display: true, text: '萬元／人', font: { size: 11 } } }
      }
    }
  });
}

// ─── Industry Chart ───────────────────────────────────────────────────────
function initIndustryChart() {
  const ctx = document.getElementById('industryChart').getContext('2d');
  industryChart = new Chart(ctx, {
    type: 'bar',
    data: { labels: [], datasets: [] },
    options: {
      indexAxis: 'y', responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: { callbacks: {
          label: c => ` ${c.dataset.label}: ${c.parsed.x?.toFixed(1)} 萬元（${c.dataset.counts?.[c.dataIndex]}家）`
        }}
      },
      scales: {
        x: { grid: { color: GRID }, ticks: { callback: v => v+' 萬' },
          title: { display: true, text: '萬元／人', font: { size: 11 } } },
        y: { grid: { display: false }, ticks: { font: { size: 11 } } }
      }
    }
  });
  updateIndustryChart();
}

function computeIndustryStatsJS(yr, exclude) {
  const byInd = {};
  COMPANIES.forEach(c => {
    const y = c.years[yr];
    if (!y || y.avg == null) return;
    (byInd[c.industry] || (byInd[c.industry] = [])).push({ avg: y.avg, median: y.median });
  });
  const out = {};
  Object.entries(byInd).forEach(([ind, vals]) => {
    let avgs = vals.map(v => v.avg);
    let meds = vals.filter(v => v.median != null).map(v => v.median);
    if (exclude) { avgs = excludeOutliers(avgs); meds = excludeOutliers(meds); }
    if (avgs.length < 2) return;
    out[ind] = { count: avgs.length, avg: jsMean(avgs), median: meds.length ? jsMedian(meds) : null };
  });
  return out;
}
function toggleIndustryOutliers() {
  industryExcludeOutliers = document.getElementById('industryOutlierToggle').checked;
  updateIndustryChart();
}
function updateIndustryChart() {
  const data = industryExcludeOutliers ? computeIndustryStatsJS(currentYear, true) : INDUSTRY_STATS[currentYear];
  const sorted = Object.entries(data)
    .filter(([,v]) => v.count >= 2 && v.avg > 0)
    .sort((a,b) => a[1].avg - b[1].avg);
  const maxVal = Math.max(...sorted.map(([,v]) => v.avg));
  industryChart.data.labels = sorted.map(([k]) => k);
  industryChart.data.datasets = [{
    label: '平均薪資', data: sorted.map(([,v]) => v.avg),
    backgroundColor: sorted.map(([,v]) => {
      const t = v.avg/maxVal;
      return t > .85 ? ACCENT : t > .65 ? '#C8A855' : TEAL+'BB';
    }),
    borderRadius: 4, counts: sorted.map(([,v]) => v.count)
  }];
  const meds = sorted.map(([,v]) => v.median);
  if (meds.some(m => m)) {
    industryChart.data.datasets.push({
      label: '薪資中位數', data: meds, backgroundColor: 'transparent',
      borderColor: PURPLE, borderWidth: 1.5, borderRadius: 4,
      counts: sorted.map(([,v]) => v.count)
    });
  }
  industryChart.update();
  document.getElementById('industry-year-label').textContent = toAD(currentYear)+'年';
}

// ─── Dist Chart ───────────────────────────────────────────────────────────
function initDistChart() {
  const ctx = document.getElementById('distChart').getContext('2d');
  distChart = new Chart(ctx, {
    type: 'bar',
    data: { labels: DIST_LABELS.map(l => l+'萬'), datasets: [] },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { callbacks: {
        title: c => c[0].label+' 元/年',
        label: c => ` ${c.parsed.y} 家公司`
      }}},
      scales: {
        x: { grid: { display: false }, ticks: { font: { size: 9 }, maxRotation: 45,
          callback: function(v, i) {
            const labels = this.chart.data.labels;
            const step = Math.max(1, Math.ceil(labels.length / 8));
            return i % step === 0 ? labels[i] : '';
          } } },
        y: { grid: { color: GRID }, title: { display: true, text: '公司家數', font: { size: 11 } } }
      }
    }
  });
  updateDistChart();
}

function computeDistJS(yr, exclude) {
  let avgs = [];
  COMPANIES.forEach(c => { const y = c.years[yr]; if (y && y.avg != null) avgs.push(y.avg); });
  if (exclude) avgs = excludeOutliers(avgs);
  const maxVal = avgs.length ? Math.max(...avgs) : 20;
  const bucketCount = Math.max(1, Math.ceil(maxVal / 20));
  const counts = new Array(bucketCount).fill(0);
  avgs.forEach(v => {
    let idx = Math.floor(v / 20);
    if (idx >= bucketCount) idx = bucketCount - 1;
    if (idx < 0) idx = 0;
    counts[idx]++;
  });
  const labels = counts.map((_, i) => (i*20)+'萬');
  return { counts, labels };
}
function toggleDistOutliers() {
  distExcludeOutliers = document.getElementById('distOutlierToggle').checked;
  updateDistChart();
}
function updateDistChart() {
  let counts, labels;
  if (distExcludeOutliers) {
    const r = computeDistJS(currentYear, true);
    counts = r.counts; labels = r.labels;
  } else {
    counts = DIST[currentYear]; labels = DIST_LABELS.map(l => l+'萬');
  }
  const maxC = Math.max(...counts, 1);
  distChart.data.labels = labels;
  distChart.data.datasets = [{
    data: counts,
    backgroundColor: counts.map(c => `rgba(12,144,133,${.2+c/maxC*.65})`),
    borderRadius: 3, barPercentage: .9
  }];
  distChart.update();
  document.getElementById('dist-year-label').textContent = toAD(currentYear)+'年';
}

// ─── Hero ─────────────────────────────────────────────────────────────────
function updateHero() {
  const s = YEARLY_STATS[currentYear];
  document.getElementById('hero-year-label').textContent = toAD(currentYear)+'年度';
  const prevEl = document.getElementById('hero-num-val');
  const displayVal = (s.avg_wt != null) ? s.avg_wt : s.avg_mean;
  animateNum(prevEl, parseFloat(prevEl.textContent)||0, displayVal, 1);
  document.getElementById('hero-co-count').textContent = s.count;
  document.getElementById('hero-avg-median').textContent = s.avg_median !== null ? s.avg_median.toFixed(1) : '—';
  document.getElementById('hero-med-mean').textContent = s.med_mean !== null ? s.med_mean.toFixed(1) : '—';
}

function animateNum(el, from, to, dec) {
  if (to === null || to === undefined) { el.textContent = '—'; return; }
  const start = performance.now(), dur = 600;
  function step(now) {
    const p = Math.min((now-start)/dur, 1);
    const ease = 1-Math.pow(1-p,3);
    el.textContent = (from+(to-from)*ease).toFixed(dec);
    if (p < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

// ─── Year Switch ──────────────────────────────────────────────────────────
function setYear(yr) {
  currentYear = yr;
  document.querySelectorAll('.pill').forEach(p => {
    p.classList.toggle('active', parseInt(p.dataset.yr) === yr);
  });
  updateHero();
  updateIndustryChart();
  updateDistChart();
  // highlight trend
  if (trendChart) {
    const idx = YEARS.indexOf(yr);
    trendChart.data.datasets.forEach(ds => {
      ds.pointBackgroundColor = ds.data.map((_,i) => i===idx ? '#fff' : undefined);
      ds.pointBorderWidth = ds.data.map((_,i) => i===idx ? 3 : 1);
    });
    trendChart.update('none');
  }
}

// ─── Company History (multi-company comparison) ───────────────────────────
const HISTORY_COLORS = ['#9B6734','#4E7A5C','#8B7BAA','#C06080','#5B9E7A','#4A7FAA','#B87840','#7A9A40'];
let histChartObj = null, histCountChartObj = null;
let selectedCompanies = [];

function addToComparison(company) {
  if (!company) return;
  if (selectedCompanies.find(c => c.code === company.code)) return;
  if (selectedCompanies.length >= 8) return;
  selectedCompanies.push(company);
  renderComparisonChips();
  renderHistoryChart();
  renderHistoryCountChart();
  renderHistoryTable();
  document.getElementById('company-history').scrollIntoView({behavior:'smooth', block:'nearest'});
}

function removeFromComparison(code) {
  selectedCompanies = selectedCompanies.filter(c => c.code !== code);
  renderComparisonChips();
  renderHistoryChart();
  renderHistoryCountChart();
  renderHistoryTable();
}

function renderComparisonChips() {
  const el = document.getElementById('coChips');
  const panel = document.getElementById('coHistoryPanel');
  if (!selectedCompanies.length) {
    el.innerHTML = '<span class="co-chips-placeholder">輸入後點選公司名稱加入比較（最多 8 家）。</span>';
    panel.style.display = 'none';
    return;
  }
  el.innerHTML = selectedCompanies.map((c, i) => {
    const color = HISTORY_COLORS[i % HISTORY_COLORS.length];
    return `<span class="co-chip" style="border-color:${color}">` +
      `<span class="co-chip-code">${c.code}</span>${c.name}` +
      `<button class="co-chip-remove" onclick="removeFromComparison('${c.code}')" aria-label="移除">×</button>` +
      `</span>`;
  }).join('');
  panel.style.display = 'block';
}

function renderHistoryChart() {
  if (!selectedCompanies.length) {
    if (histChartObj) { histChartObj.destroy(); histChartObj = null; }
    return;
  }
  const datasets = [];
  selectedCompanies.forEach((co, i) => {
    const color = HISTORY_COLORS[i % HISTORY_COLORS.length];
    const avgs = YEARS.map(y => co.years[y]?.avg ?? null);
    const meds = YEARS.map(y => co.years[y]?.median ?? null);
    datasets.push({
      label: co.name + ' 平均',
      data: avgs, borderColor: color, backgroundColor: color+'22',
      borderWidth: 2.5, pointRadius: 5, pointHoverRadius: 7,
      fill: false, tension: .3, spanGaps: true
    });
    datasets.push({
      label: co.name + ' 中位數',
      data: meds, borderColor: color, backgroundColor: color+'22',
      borderWidth: 2, borderDash: [5,3], pointRadius: 4, pointHoverRadius: 6,
      fill: false, tension: .3, spanGaps: true
    });
  });
  if (histChartObj) histChartObj.destroy();
  histChartObj = new Chart(document.getElementById('historyChartInline').getContext('2d'), {
    type: 'line',
    data: { labels: YEAR_LABELS, datasets },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: true, position: 'top',
          labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } },
        tooltip: { callbacks: {
          label: c => ` ${c.dataset.label}: ${c.parsed.y !== null ? c.parsed.y.toFixed(1)+' 萬元' : '無資料'}`
        }}
      },
      scales: {
        x: { grid: { color: GRID }, offset: true, ticks: { autoSkip: false, font: { size: 10 },
          callback: function(val, idx) {
            const n = this.chart.data.labels.length;
            const step = this.chart.width < 360 ? 2 : 1;
            return (idx === n - 1 || idx % step === 0) ? this.getLabelForValue(val) : '';
          } } },
        y: { grid: { color: GRID }, ticks: { callback: v => v+' 萬' },
          title: { display: true, text: '萬元／人', font: { size: 11 } } }
      }
    }
  });
}

function renderHistoryCountChart() {
  if (!selectedCompanies.length) {
    if (histCountChartObj) { histCountChartObj.destroy(); histCountChartObj = null; }
    return;
  }
  const datasets = selectedCompanies.map((co, i) => {
    const color = HISTORY_COLORS[i % HISTORY_COLORS.length];
    const counts = YEARS.map(y => co.years[y]?.count ?? null);
    return {
      label: co.name,
      data: counts, borderColor: color, backgroundColor: color+'22',
      borderWidth: 2.5, pointRadius: 5, pointHoverRadius: 7,
      fill: false, tension: .3, spanGaps: false
    };
  });
  if (histCountChartObj) histCountChartObj.destroy();
  histCountChartObj = new Chart(document.getElementById('historyCountInline').getContext('2d'), {
    type: 'line',
    data: { labels: YEAR_LABELS, datasets },
    options: {
      responsive: true, maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: true, position: 'top',
          labels: { usePointStyle: true, boxWidth: 8, font: { size: 11 } } },
        tooltip: { callbacks: {
          label: c => c.parsed.y !== null
            ? ` ${c.dataset.label}: ${c.parsed.y.toLocaleString()} 人`
            : ` ${c.dataset.label}: 無資料`
        }}
      },
      scales: {
        x: { grid: { color: GRID }, offset: true, ticks: { autoSkip: false, font: { size: 10 },
          callback: function(val, idx) {
            const n = this.chart.data.labels.length;
            const step = this.chart.width < 360 ? 2 : 1;
            return (idx === n - 1 || idx % step === 0) ? this.getLabelForValue(val) : '';
          } } },
        y: { grid: { color: GRID },
          ticks: { callback: v => v >= 10000 ? (v/10000).toFixed(1)+'萬' : v >= 1000 ? (v/1000).toFixed(0)+'千' : v },
          title: { display: true, text: '員工人數（人）', font: { size: 11 } }
        }
      }
    }
  });
}

function renderHistoryTable() {
  const thead = document.getElementById('historyTableHead');
  const tbody = document.getElementById('historyTableBodyInline');
  if (!selectedCompanies.length) {
    thead.innerHTML = ''; tbody.innerHTML = ''; return;
  }
  const headerCells = selectedCompanies.map((co, i) => {
    const color = HISTORY_COLORS[i % HISTORY_COLORS.length];
    return `<th colspan="3" style="text-align:center;color:${color}">${co.name}（${co.code}）</th>`;
  }).join('');
  const subCells = selectedCompanies.map(() =>
    '<th style="text-align:right">平均（萬）</th><th style="text-align:right">中位數（萬）</th><th style="text-align:right">員工人數</th>'
  ).join('');
  thead.innerHTML = `<tr><th>年度</th>${headerCells}</tr><tr><th></th>${subCells}</tr>`;
  tbody.innerHTML = YEARS.map(y => {
    const hasAny = selectedCompanies.some(co => co.years[y]);
    if (!hasAny) return '';
    const cells = selectedCompanies.map(co => {
      const d = co.years[y];
      if (!d) return '<td class="td-num">—</td><td class="td-num">—</td><td class="td-num">—</td>';
      const cntStr = d.count ? d.count.toLocaleString() : '—';
      return `<td class="td-num" style="color:var(--accent)">${d.avg ? d.avg.toFixed(1) : '—'}</td>` +
             `<td class="td-num" style="color:var(--teal)">${d.median ? d.median.toFixed(1) : '—'}</td>` +
             `<td class="td-num">${cntStr}</td>`;
    }).join('');
    return `<tr><td>${toAD(y)}年</td>${cells}</tr>`;
  }).join('');
}

// ─── Company Search (for history) ─────────────────────────────────────────
function onCoSearch() {
  const q = document.getElementById('coSearchInput').value.trim().toLowerCase();
  const sug = document.getElementById('searchSuggestions');
  if (!q || q.length < 1) { sug.classList.remove('open'); return; }
  const matches = COMPANIES.filter(c =>
    c.name.toLowerCase().includes(q) || c.code.includes(q)
  ).slice(0, 12);
  if (!matches.length) { sug.classList.remove('open'); return; }
  sug.innerHTML = matches.map(c => `
    <div class="suggestion-item" onclick="selectCompany('${c.code}')">
      <span class="sug-code">${c.code}</span>
      <span class="sug-name">${c.name}</span>
      <span class="sug-industry">${c.industry}</span>
    </div>`).join('');
  sug.classList.add('open');
}

function selectCompany(code) {
  const co = COMPANIES.find(c => c.code === code);
  if (!co) return;
  document.getElementById('searchSuggestions').classList.remove('open');
  document.getElementById('coSearchInput').value = '';
  addToComparison(co);
}

document.addEventListener('click', e => {
  if (!e.target.closest('#companySearchBar')) {
    document.getElementById('searchSuggestions').classList.remove('open');
  }
});

// ─── Table ────────────────────────────────────────────────────────────────
function buildIndustryFilter() {
  const sel = document.getElementById('industryFilter');
  INDUSTRIES_ALL.forEach(ind => {
    const o = document.createElement('option');
    o.value = ind; o.textContent = ind; sel.appendChild(o);
  });
}

function filterTable() {
  const q = document.getElementById('searchInput').value.trim().toLowerCase();
  const ind = document.getElementById('industryFilter').value;
  const yr = document.getElementById('tableYear').value;
  const typ = document.getElementById('typeFilter').value;

  filteredData = COMPANIES.filter(c => {
    if (!c.years[yr] || !c.years[yr].avg) return false;
    if (ind && c.industry !== ind) return false;
    if (typ && c.type !== typ) return false;
    if (q && !c.name.toLowerCase().includes(q) && !c.code.includes(q)) return false;
    return true;
  }).map(c => ({ ...c, _avg: c.years[yr]?.avg, _median: c.years[yr]?.median, _count: c.years[yr]?.count, _yr: yr }));

  sortFilteredData(); page = 1; renderTable();
}

function sortTable(key, th) {
  if (sortKey === key) sortDir *= -1;
  else { sortKey = key; sortDir = (key === 'avg' || key === 'median') ? -1 : 1; }
  document.querySelectorAll('th').forEach(t => t.className = '');
  if (th) th.className = sortDir === -1 ? 'sort-desc' : 'sort-asc';
  sortFilteredData(); page = 1; renderTable();
}

function sortFilteredData() {
  filteredData.sort((a, b) => {
    let av = sortKey === 'avg' ? a._avg : sortKey === 'median' ? a._median : sortKey === 'count' ? a._count : a[sortKey];
    let bv = sortKey === 'avg' ? b._avg : sortKey === 'median' ? b._median : sortKey === 'count' ? b._count : b[sortKey];
    if (av == null) av = sortDir === -1 ? -Infinity : Infinity;
    if (bv == null) bv = sortDir === -1 ? -Infinity : Infinity;
    if (typeof av === 'string') return av.localeCompare(bv)*sortDir;
    return (av-bv)*sortDir;
  });
}

function renderTable() {
  const tbody = document.getElementById('tableBody');
  const start = (page-1)*PAGE_SIZE;
  const slice = filteredData.slice(start, start+PAGE_SIZE);

  tbody.innerHTML = slice.map(c => {
    const typeLabel = c.type === 'sii' ? '上市' : c.type === 'otc' ? '上櫃' : '';
    const typeCls = c.type === 'sii' ? 'type-badge-sii' : 'type-badge-otc';
    const cntStr = c._count ? c._count.toLocaleString() : '<span class="na">—</span>';
    return `<tr>
      <td class="td-code">${c.code}</td>
      <td class="td-name"><a class="td-link" onclick="addToComparison(COMPANIES.find(x=>x.code==='${c.code}'))">${c.name}</a></td>
      <td class="td-num${c._avg > 150 ? ' high' : ''}">${c._avg ? c._avg.toFixed(1) : '<span class="na">—</span>'}</td>
      <td class="td-num" style="color:var(--teal)">${c._median ? c._median.toFixed(1) : '<span class="na">—</span>'}</td>
      <td class="td-num">${cntStr}</td>
      <td><span class="industry-badge">${c.industry}</span></td>
      <td><span class="industry-badge ${typeCls}">${typeLabel}</span></td>
    </tr>`;
  }).join('');

  document.getElementById('resultCount').textContent = '共 '+filteredData.length+' 筆';
  document.getElementById('table-company-count').textContent = filteredData.length+' 筆資料';
  document.getElementById('pageInfo').textContent = `第 ${page} / ${Math.max(1,Math.ceil(filteredData.length/PAGE_SIZE))} 頁`;
  document.getElementById('prevBtn').disabled = page <= 1;
  document.getElementById('nextBtn').disabled = page >= Math.ceil(filteredData.length/PAGE_SIZE);
}

function changePage(d) { page += d; renderTable(); }

// ─── Scatter Charts ───────────────────────────────────────────────────────
let scatterAvgChart = null, scatterMedChart = null;
let scFilterMin = 0, scFilterMax = 999999;

const IND_COLORS = {};
const IND_COLOR_LIST = [
  '#9B6734','#4E7A5C','#8B7BAA','#C06080','#5B9E7A','#4A7FAA','#B87840',
  '#A3E635','#E879F9','#22D3EE','#F87171','#818CF8','#4ADE80','#FACC15',
  '#C084FC','#38BDF8','#FCA5A5','#86EFAC','#FCD34D','#A5B4FC','#6EE7B7',
  '#7DD3FC','#BAF3DB','#E9D5FF','#FDE68A','#BFDBFE','#D9F99D','#FECDD3',
];
function indColor(ind) {
  if (!IND_COLORS[ind]) {
    IND_COLORS[ind] = IND_COLOR_LIST[Object.keys(IND_COLORS).length % IND_COLOR_LIST.length];
  }
  return IND_COLORS[ind];
}

function buildScatterData(minC, maxC) {
  const allPts = SCATTER[currentYear] || [];
  let avgBounds = [-Infinity, Infinity], medBounds = [-Infinity, Infinity];
  if (scatterExcludeOutliers) {
    avgBounds = iqrBounds(allPts.filter(p => p.avg != null).map(p => p.avg));
    medBounds = iqrBounds(allPts.filter(p => p.med != null).map(p => p.med));
  }
  const pts = allPts.filter(p => p.x >= minC && p.x <= maxC);
  return {
    avgPts: pts.filter(p => p.avg != null && p.avg >= avgBounds[0] && p.avg <= avgBounds[1]).map(p => ({
      x: p.x, y: p.avg, name: p.name, code: p.code, industry: p.industry,
      bg: indColor(p.industry)+'CC'
    })),
    medPts: pts.filter(p => p.med != null && p.med >= medBounds[0] && p.med <= medBounds[1]).map(p => ({
      x: p.x, y: p.med, name: p.name, code: p.code, industry: p.industry,
      bg: indColor(p.industry)+'CC'
    }))
  };
}
function toggleScatterOutliers() {
  scatterExcludeOutliers = document.getElementById('scatterOutlierToggle').checked;
  initScatterCharts();
}

function scatterOptions(yLabel) {
  return {
    responsive: true, maintainAspectRatio: false,
    interaction: { mode: 'nearest', intersect: true },
    plugins: {
      legend: { display: false },
      tooltip: { callbacks: {
        label: ctx => {
          const d = ctx.raw;
          return [`${d.name}（${d.code}）`, `${yLabel}: ${d.y.toFixed(1)} 萬元`, `員工人數: ${d.x.toLocaleString()} 人`, `產業: ${d.industry}`];
        },
        title: () => ''
      }}
    },
    scales: {
      x: {
        type: 'logarithmic',
        grid: { color: GRID },
        title: { display: true, text: '員工人數（人，對數軸）', font: { size: 11 } },
        ticks: { callback: v => v >= 10000 ? (v/10000)+'萬' : v >= 1000 ? (v/1000)+'千' : v }
      },
      y: {
        grid: { color: GRID },
        ticks: { callback: v => v+' 萬' },
        title: { display: true, text: yLabel+' (萬元)', font: { size: 11 } }
      }
    }
  };
}

function initScatterCharts() {
  const { avgPts, medPts } = buildScatterData(scFilterMin, scFilterMax);

  if (scatterAvgChart) scatterAvgChart.destroy();
  scatterAvgChart = new Chart(document.getElementById('scatterAvg').getContext('2d'), {
    type: 'scatter',
    data: { datasets: [{ data: avgPts, backgroundColor: avgPts.map(p=>p.bg), pointRadius: 4, pointHoverRadius: 7 }] },
    options: scatterOptions('平均薪資')
  });

  if (scatterMedChart) scatterMedChart.destroy();
  scatterMedChart = new Chart(document.getElementById('scatterMed').getContext('2d'), {
    type: 'scatter',
    data: { datasets: [{ data: medPts, backgroundColor: medPts.map(p=>p.bg), pointRadius: 4, pointHoverRadius: 7 }] },
    options: scatterOptions('薪資中位數')
  });

  document.getElementById('scatterPointCount').textContent =
    `平均薪資 ${avgPts.length} 點 ／ 中位數 ${medPts.length} 點`;
  document.getElementById('scatter-year-label').textContent = toAD(currentYear)+'年';
}

function setScatterFilter(btn, minC, maxC) {
  scFilterMin = minC; scFilterMax = maxC;
  document.querySelectorAll('.sc-pill').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('scMinCount').value = '';
  document.getElementById('scMaxCount').value = '';
  initScatterCharts();
}

function applyCustomRange() {
  const minV = parseInt(document.getElementById('scMinCount').value) || 0;
  const maxV = parseInt(document.getElementById('scMaxCount').value) || 999999;
  scFilterMin = minV; scFilterMax = maxV;
  document.querySelectorAll('.sc-pill').forEach(p => p.classList.remove('active'));
  initScatterCharts();
}

// Hook scatter update into year change
const _origSetYear = setYear;
window.setYear = function(yr) {
  _origSetYear(yr);
  if (scatterAvgChart) initScatterCharts();
};

// ─── Init ─────────────────────────────────────────────────────────────────
buildIndustryFilter();
filterTable();
initTrendChart();
initIndustryChart();
initDistChart();
initScatterCharts();
setYear(114);

// Some mobile browsers report a stale/zero container width to Chart.js on first
// paint (before web fonts / layout settle), which can leave a chart's internal
// size stuck too large for its box. Force every chart to re-measure shortly
// after load and on any viewport change (resize, rotation).
function resizeAllCharts() {
  [trendChart, industryChart, distChart, scatterAvgChart, scatterMedChart, histChartObj, histCountChartObj]
    .forEach(c => { if (c) c.resize(); });
}
window.addEventListener('load', () => setTimeout(resizeAllCharts, 200));
window.addEventListener('resize', resizeAllCharts);
window.addEventListener('orientationchange', () => setTimeout(resizeAllCharts, 200));
</script>
</body>
</html>'''

with open('index.html', 'w', encoding='utf-8') as f:
    f.write(HTML)

print('Done! index.html generated.')
