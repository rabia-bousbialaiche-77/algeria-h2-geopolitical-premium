"""Build the Supplementary Material from the model outputs.

Run after src/run_model.py for both calibrations:
    python scripts/make_supplementary.py            # docs/Supplementary_Material.md + build/supplementary_content.json
    node scripts/render_supplementary.js build/supplementary_content.json docs/Supplementary_Material.docx
    soffice --headless --convert-to pdf --outdir docs docs/Supplementary_Material.docx

Numbers that also appear in the article are read from results_full.json (full
precision), so that they are rounded once and match the article. Version 2.0.x-2.1.0
rounded them twice (3-decimal CSV, then 2 decimals) and gave two columns of
Table S9 the same label, which shifted Chilean values into the Algerian panel.
The remaining tables come from the CSV and YAML files.
"""
import json
from pathlib import Path
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'build' / 'supplementary_content.json'
MD = REPO / 'docs' / 'Supplementary_Material.md'
RELEASE = '2.1.1'
O = REPO / 'outputs/calibration_2023'; O30 = REPO / 'outputs/calibration_2030'
RF = json.load(open(O / 'results_full.json'))['variants']
RF30 = json.load(open(O30 / 'results_full.json'))['variants']
BASE = 'baseline (spread-proportional beta, Duqm)'
B = RF[BASE]; B30 = list(RF30.values())[0]
ZENODO = 'https://doi.org/10.5281/zenodo.24182547'

blocks = []
def H(t): blocks.append({'type': 'h1', 'text': t})
def P(t, **k): blocks.append({'type': 'p', 'text': t, **k})
def T(caption, header, rows, landscape=False, note=None, widths=None, groups=None, font=None):
    blocks.append({'type': 'table', 'caption': caption, 'header': header, 'rows': rows,
                   'landscape': landscape, 'note': note, 'widths': widths, 'groups': groups, 'font': font})

def f(x, d=2):
    if x is None: return '–'
    try:
        if pd.isna(x): return '–'
    except Exception: pass
    s = f'{float(x):.{d}f}'
    if s.startswith('-'):
        s = '−' + s[1:]
        if float(s[1:]) == 0: s = s[1:]
    return s
def pct(x, d=0): return f(None if x is None else 100 * x, d)

SCEN = ['S0', 'S1', 'S1a', 'S2', 'S3', 'H26']
COMP = ['Morocco', 'Egypt', 'Oman', 'Australia', 'Chile']
MODE = {'pipeline': 'Pipeline', 'ship': 'Ammonia (ship)'}

# ---------------------------------------------------------------- front matter
blocks.append({'type': 'title', 'text': 'Supplementary Material'})
blocks.append({'type': 'subtitle', 'text': 'Pricing geopolitical risk into delivered green hydrogen costs: a route-explicit scenario framework for Algeria–EU supply tested on the 2026 Strait of Hormuz closure'})
blocks.append({'type': 'authors', 'text': 'Rabia Bousbia Laiche, Fethi Letaim, Erdem Cuce'})
P('This Supplementary Material accompanies the article and reports the full parameter set, the route inputs, the complete scenario and competitor results, the sensitivity analysis and its convergence, the model variants, the 2030 calibration, the observed 2026 data, and the econometric specifications that were proposed in an earlier version of the work but not estimated. Equation, table and figure numbers without the prefix “S” refer to the article. Every table is produced by the replication code (model version 2.1.0, release ' + RELEASE + '), archived at Zenodo (' + ZENODO + ').')
blocks.append({'type': 'contents', 'items': [
    ['S1', 'Reproducibility', '3.7'],
    ['S2', 'Parameters, sites and routes (Tables S1–S2)', '3.2–3.4; Table 2'],
    ['S3', 'Algerian results, full distributions (Table S3)', '4.1; Table 4'],
    ['S4', 'Competitor results, gap decomposition and break-even (Tables S4–S6)', '4.2–4.3; Table 5'],
    ['S5', 'Sobol indices and Monte Carlo convergence (Tables S7–S8, Fig. S1)', '4.4; Table 6'],
    ['S6', 'Model variants (Table S9)', '4.4'],
    ['S7', '2030 calibration (Tables S10–S11)', '3.7, 4.4'],
    ['S8', 'Observed 2026 data (Table S12)', '3.5, 4.5; Table 7'],
    ['S9', 'Changes in model version 2.1.0 and release 2.1.1', '–'],
    ['S10', 'Specifications proposed but not estimated', '5'],
    ['S11', 'Code and data availability', 'Data availability'],
]})

# ---------------------------------------------------------------- S1
log = json.load(open(O / 'run_log.json'))
H('S1. Reproducibility')
P(f'All results were produced with model version {log["model_version"]}, Python {log["python"]} and numpy {log["numpy"]}, with {log["n_draws"]:,} Monte Carlo draws and seed {log["seed"]}. Sobol indices use SALib 1.6.0 (Herman and Usher, 2017) and sea distances the searoute package 1.6.0 (Halili, 2024). The SHA-256 hash of the parameter files of the 2023 calibration begins {log["parameter_files_sha256"][:16]} (full value in outputs/calibration_2023/run_log.json). The results are reproduced with the following commands:')
blocks.append({'type': 'code', 'lines': ['pip install -r requirements.txt', 'python src/run_model.py --calibration 2023', 'python src/run_model.py --calibration 2030', 'pytest tests']})
P('A full 2023 run, including the Sobol design (30,720 model evaluations) and the figures, takes less than one minute on a laptop. The Geopolitical Risk (GPR) index workbook (Caldara and Iacoviello, 2022) is read from data/raw/gpr_export.xls; it is not redistributed with the code and must be downloaded from its authors. The test tests/test_manuscript_numbers.py checks that the numbers quoted in the article are those written by the model.')

# ---------------------------------------------------------------- S2
H('S2. Parameters, sites and routes')
prod = yaml.safe_load(open(REPO / 'params/production.yaml'))
NAMES = {
 'pv_capex_usd_per_kw': 'PV capital cost', 'pv_fixed_om_usd_per_kw_yr': 'PV fixed O&M', 'pv_yield_factor': 'PV yield factor (one draw for all sites)',
 'pv_lifetime_yr': 'PV lifetime', 'el_capex_usd_per_kw': 'Electrolyser capital cost', 'el_fixed_om_share': 'Electrolyser fixed O&M',
 'el_lifetime_yr': 'Electrolyser lifetime', 'el_sec_kwh_per_kg': 'Electrolyser specific electricity consumption', 'el_to_pv_ratio': 'Electrolyser-to-PV sizing ratio',
 'clipping_loss': 'Clipping loss', 'water_m3_per_kg': 'Water use', 'desal_cost_usd_per_m3': 'Desalination cost',
 'pipeline_transport_eur_per_mwh': 'Pipeline transport tariff', 'nh3_chain_10k_usd_per_kg': 'Ammonia chain cost at 10,000 km', 'ship_speed_kn': 'Ship speed',
 'ship_port_days_per_call': 'Port time', 'ship_operating_days_yr': 'Ship operating days', 'ship_life_yr': 'Ship lifetime', 'ship_wacc': 'Ship WACC',
 'ship_om_share': 'Ship O&M', 'ship_fuel_share_per_5000km': 'Fuel and boil-off', 'canal_tariff_usd_per_kg': 'Canal toll (Suez, Panama)',
 'listed_transits_per_roundtrip': 'Premium-bearing transits per round trip', 'eur_usd': 'Exchange rate', 'lhv_kwh_per_kg': 'Lower heating value of H2',
 'hull_value_usd': 'Carrier hull value', 'cargo_m3': 'Carrier cargo capacity', 'nh3_density_t_per_m3': 'Liquid ammonia density', 'cargo_fill': 'Cargo fill',
 'h2_mass_fraction_nh3': 'Hydrogen mass fraction of NH3', 'embedded_emissions_kgco2_per_kg': 'Embedded emissions', 'ets_price_eur_per_t': 'EU ETS price',
 'midstream_capital_share': 'Midstream capital share (variant only)', 'midstream_life_yr': 'Midstream capital lifetime (variant only)', 'fuel_value_adder_usd_per_kg': 'Fuel value adder (variant only)'}
SRC = {'IRENA_2024': 'IRENA (2024)', 'IEA_2023': 'IEA (2023)', 'GSA_2026': 'Solargis and World Bank (2026)', 'PtXHub_2024': 'PtX Hub (2024)',
       'Timmerberg_2019': 'Timmerberg and Kaltschmitt (2019)', 'IRENA_2022b': 'IRENA (2022)', 'DNV_2024': 'DNV (2024)', 'AUTHOR': 'Assumption', 'physical constant': 'Physical constant'}
def num(x):
    x = float(x)
    if x >= 1e6: return f'{x/1e6:g} million'
    if x >= 1000: return f'{x:,.0f}'
    return f'{x:g}'
rows = []
for k, v in prod.items():
    if not isinstance(v, dict) or 'dist' not in v: continue
    if v['dist'] == 'triangular': val = f"Tri({num(v['low'])}, {num(v['mode'])}, {num(v['high'])})"
    elif v['dist'] == 'fixed': val = num(v['value'])
    else: val = v['dist']
    rows.append([NAMES.get(k, k), k, val, v.get('unit', ''), SRC.get(v.get('source', ''), v.get('source', ''))])
T('Table S1. Techno-economic parameters of the 2023 calibration (params/production.yaml).', ['Parameter', 'Code name', 'Value', 'Unit', 'Source'], rows,
  note='Tri(a, b, c): triangular distribution with minimum a, mode b and maximum c; other values are fixed. “Assumption”: authors’ assumption. The reference WACC is Tri(2.57%, 3.57%, 4.57%) and the scenario shocks are listed in Table 3 of the article. The 2030 calibration (params/production_2030.yaml) differs only in the electrolyser capital cost, Tri(950, 1,250, 1,450) USD/kW (IEA, 2024; see Section S7). The three “variant only” parameters are used only in the variants of Table S9.',
  widths=[24, 24, 17, 22, 13], font=7.5)

cty = yaml.safe_load(open(REPO / 'params/countries.yaml'))['countries']
ri = pd.read_csv(O / 'table_route_inputs.csv')
rows = []
for _, r in ri.iterrows():
    c = cty[r.country]
    rows.append([r.country, r.site, f'{int(r.pvout_kwh_kwp):,}', f(100 * c['default_spread']), f(100 * c['crp']), f(r.wacc_pct_p50), f(r.beta), r.port, r.route,
                 f'{int(r.distance_nm):,}', f(r.roundtrip_days_at_15kn, 1), {'none': '–'}.get(r.canal, r.canal.capitalize()), {'none': '–', 'red_sea': 'Red Sea'}.get(r.listed_areas, r.listed_areas)])
T('Table S2. Exporter sites, financing terms and routes to Rotterdam.', ['Exporter', 'Site', 'PVOUT (kWh/kWp)', 'Default spread (%)', 'CRP (%)', 'WACC p50 (%)', 'Beta', 'Port', 'Route', 'Distance (nm)', 'Round trip at 15 kn (days)', 'Canal', 'Listed area'], rows, landscape=True,
  note='PVOUT: Global Solar Atlas long-term yield (ESMAP, 2020; Solargis and World Bank, 2026). Default spreads and country risk premiums (CRP): Damodaran (2026). Beta: ratio of the exporter’s default spread to Algeria’s (Eq. 7). Distances: searoute 1.6.0 (scripts/route_distances.py); 1 nm = 1.852 km. Oman’s Duqm site lies outside the Strait of Hormuz and the Gulf of Oman. Exporters with two routes choose the cheaper one in each draw (Eq. 5).',
  widths=[7, 17, 6, 6, 5, 6, 5, 11, 12, 6, 6, 5, 6], font=7.5)

# ---------------------------------------------------------------- S3
H('S3. Algerian results')
rows = []
for m in ['pipeline', 'ship']:
    for s in SCEN:
        c = B['costs'][f'Algeria|{m}|{s}']['total']; g = B['grp'][f'Algeria|{m}|{s}']; gg = g['grp']
        rows.append([MODE[m], s, f(c['mean']), f(c['p05']), f(c['p50']), f(c['p95']), f(c['ES95']), f(gg['mean']), f(gg['p05']), f(gg['p50']), f(gg['p95']), f(gg['ES95']),
                     f(100 * g['pct_of_S0_mean'], 1), f(g['financing']), f(g['insurance'])])
T('Table S3. Algerian delivered cost and geopolitical risk premium (GRP) by scenario and mode, 2023 calibration (USD/kg H2).',
  ['Mode', 'Scenario', 'Mean', 'p05', 'p50', 'p95', 'ES95', 'Mean', 'p05', 'p50', 'p95', 'ES95', '% of S0 mean', 'Financing', 'Insurance and rerouting'], rows, landscape=True,
  groups=[['', 2], ['Delivered cost', 5], ['GRP (Eq. 8)', 6], ['Shapley split of GRP mean (Eq. 9)', 2]],
  note='Empirical statistics of 10,000 draws. p05, p50, p95: percentiles; ES95: expected shortfall at 95% (mean of the worst 5% of draws). GRP % of S0 mean: mean GRP as a share of the mean S0 delivered cost. Table 4 of the article reports the medians and 90% intervals of this table.',
  widths=[11, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 7, 8, 8], font=8)

# ---------------------------------------------------------------- S4
H('S4. Competitor results')
rows = []
for cn in COMP:
    for s in SCEN:
        c = B['costs'][f'{cn}|ship|{s}']
        shares = '; '.join(f'{k}: {v:.2f}' for k, v in c['route_share'].items()) if len(c['route_share']) > 1 else 'single route'
        gp = B['gaps'][f'{cn}|pipeline'][s]; ga = B['gaps'][f'{cn}|ship'][s]
        rows.append([cn, s, f(c['total']['p50']), shares, f(gp['gap']['p50']), f"{f(gp['gap']['p05'])} to {f(gp['gap']['p95'])}", pct(gp['share_algeria_cheaper']),
                     f(gp['financing']), f(gp['insurance_rerouting']), f(gp['security_premium_ES95']), f(ga['gap']['p50']), f(ga['security_premium_ES95'])])
T('Table S4. Competitor delivered cost, route choice, cost gap with Algeria and security premium (USD/kg H2).',
  ['Competitor', 'Scenario', 'Cost p50', 'Route shares', 'Gap p50', '90% interval', 'DZ cheaper (% draws)', 'Δgap: financing', 'Δgap: insurance and rerouting', 'Security premium (ES95)', 'Gap p50', 'Security premium (ES95)'], rows, landscape=True,
  groups=[['', 4], ['Against Algerian pipeline supply', 6], ['Against Algerian ammonia', 2]],
  note='Gap (Eq. 10): competitor delivered cost minus Algerian delivered cost; positive values mean that Algeria is cheaper. Δgap: change of the mean gap relative to S0, split between the financing channel and the insurance-and-rerouting channel by the Shapley rule (Eq. 9). Security premium: ES95 of the competitor’s cost change relative to S0 minus ES95 of Algeria’s. Route shares: share of draws using each route (Oman: Red Sea–Suez or Cape of Good Hope; Australia: Red Sea–Suez or Cape; Chile: Panama Canal or Strait of Magellan). Morocco and Egypt have a single route. Table 5 of the article is a subset of this table.',
  widths=[8, 5, 5, 22, 5, 9, 6, 7, 8, 7, 6, 7], font=7.5)

g = pd.read_csv(O / 'table_baseline_gap_components.csv')
rows = [[r.competitor, MODE[r.algeria_mode] if r.algeria_mode in MODE else r.algeria_mode, f(r.resource), f(r.cost_of_capital), f(r.transport), f(r.insurance), f(r.total_gap_mean)] for _, r in g.iterrows()]
T('Table S5. Decomposition of the baseline (S0) mean cost gap between each competitor and Algeria (USD/kg H2).', ['Competitor', 'Algerian mode', 'Resource', 'Cost of capital', 'Transport', 'Insurance', 'Total gap (mean)'], rows,
  note='Positive values: Algeria cheaper. Resource: difference in production cost at Algeria’s WACC due to the PV yield. Cost of capital: remaining difference in production cost due to the WACC. Components may not add up to the total because of rounding. The total is a mean and differs slightly from the medians of Table S4.',
  widths=[16, 18, 13, 14, 13, 12, 14], font=8.5)

rows = []
for cn in COMP:
    for m in ['pipeline', 'ship']:
        b = B['breakeven'][f'{cn}|{m}']
        lost = '–' if b['median_if_lost'] is None else f"{100*b['median_if_lost']:.0f} ({100*b['p05_if_lost']:.0f}–{100*b['p95_if_lost']:.0f})"
        rows.append([cn, MODE[m], pct(b['already_cheaper_share'], 1), pct(b['cross_within_S3_share'], 1), pct(b['lose_within_S3_share'], 1), lost])
T('Table S6. Break-even analysis along the Hormuz escalation path S0–S1–S2–S3.', ['Competitor', 'Algerian mode', 'Algeria cheaper at S0 (% draws)', 'Algeria becomes cheaper within S0–S3 (% draws)', 'Algeria loses its advantage within S0–S3 (% draws)', 'Break-even GPR, % above the 1985–2019 mean: median (5th–95th)'], rows,
  note='Grid step of 0.02 on the GPR level; scenario shocks are interpolated linearly between S0, S1, S2 and S3. The break-even level is reported conditionally on a change of rank within the path.',
  widths=[14, 16, 15, 18, 18, 19], font=8.5)

# ---------------------------------------------------------------- S5
H('S5. Sensitivity analysis and convergence')
s = pd.read_csv(O / 'table_sobol.csv')
rows = [[r.output, r.input, f(r.S1, 3), f(r.S1_conf95, 3), f(r.ST, 3), f(r.ST_conf95, 3), r.status] for _, r in s.iterrows()]
T('Table S7. Sobol first-order (S1) and total-order (ST) indices for three outputs, with 95% confidence half-widths.', ['Output', 'Input', 'S1', '±95%', 'ST', '±95%', 'Status'], rows,
  note='Saltelli design with 2,048 base samples and D = 13 inputs (30,720 model evaluations), Jansen estimator (Sobol′, 2001; Saltelli et al., 2010). u_w: quantile of the scenario WACC uplift; u_a: quantile of the war-risk premium (one quantile for both listed areas). Status: active; structurally inactive (the input does not enter the equations of the output, or cancels exactly in it); no effect on the sampled support (the input enters the equations but never changes the output over the sampled range). Small negative estimates of S1 are sampling noise around zero. Table 6 of the article reports the total-order indices of the active inputs.',
  widths=[33, 26, 7, 7, 7, 7, 13], font=8)
blocks.append({'type': 'image', 'path': str(O / 'figS_sobol.png'), 'width_cm': 16,
               'caption': 'Figure S1. Total-order Sobol indices for the three outputs of Table S7.'})
cv = pd.read_csv(O / 'convergence.csv')
cv = cv[cv.n.isin([1000, 2000, 5000, 7500, 10000]) | (cv.n % 2500 == 0)].drop_duplicates('n')
rows = [[f'{int(r.iloc[0]):,}'] + [f(x, 3) for x in r.iloc[1:]] for _, r in cv.iterrows()]
T('Table S8. Convergence of the mean and ES95 of Algeria’s pipeline GRP in S3 (USD/kg H2).', ['Draws', 'Running mean', 'MCSE of mean', 'Running ES95', 'MCSE of ES95'], rows,
  note='MCSE: Monte Carlo standard error; for ES95 it is computed by batch means.', widths=[16, 21, 21, 21, 21], font=9)

# ---------------------------------------------------------------- S6 (Table S9)
H('S6. Model variants')
LAB = {BASE: 'Baseline (spread-proportional betas, Oman exports from Duqm)', 'author betas (earlier version)': 'Competitor betas of the first model version',
       'Algeria beta = 0.5': 'Algerian beta halved (0.5)', 'Oman exports from Sohar': 'Oman exports from Sohar', 'independent scenario shocks': 'Independent scenario shocks',
       'midstream capital exposed to exporter WACC (upper bound)': 'Midstream capital exposed to exporter WACC (upper bound)',
       'fuel valued at production cost + 1 USD/kg': 'Fuel valued at production cost + 1 USD/kg', 'independent PV yield factor per site': 'Independent PV yield factor per site'}
ra, rb = [], []
for name, V in RF.items():
    gp = V['grp']['Algeria|pipeline|S3']; gh = V['grp']['Algeria|pipeline|H26']; ga = V['grp']['Algeria|ship|S3']
    ra.append([LAB.get(name, name), f(V['costs']['Algeria|pipeline|S0']['total']['p50']), f(gp['grp']['p50']), f"{f(gp['grp']['p05'])}–{f(gp['grp']['p95'])}",
               f(100 * gp['pct_of_S0_mean'], 1), f(gh['grp']['p50']), f(V['costs']['Algeria|ship|S0']['total']['p50']), f(ga['grp']['p50']), f(100 * ga['pct_of_S0_mean'], 1)])
    om = V['gaps']['Oman|ship']['S3']; ob = V['breakeven']['Oman|ship']; au = V['gaps']['Australia|ship']['S3']; ch = V['gaps']['Chile|pipeline']['S3']
    rb.append([LAB.get(name, name), f(om['gap']['p50']), pct(ob['cross_within_S3_share']), '–' if ob['median_if_crossed'] is None else f"{100*ob['median_if_crossed']:.0f}",
               f(au['gap']['p50']), f(ch['gap']['p50']), f"{f(ch['gap']['p05'])} to {f(ch['gap']['p95'])}", pct(ch['share_algeria_cheaper'], 1),
               f(V['costs']['Oman|ship|S3']['total']['p50']), f(V['costs']['Egypt|ship|S3']['total']['p50'])])
T('Table S9. Model variants, each changing one assumption at a time and rerun with the same seed (USD/kg H2 unless stated; discussed in Section 4.4 of the article).',
  ['Variant', 'Cost S0, p50', 'GRP S3, p50', 'GRP S3, 90% interval', 'GRP S3, % of S0 mean', 'GRP H26, p50', 'Cost S0, p50', 'GRP S3, p50', 'GRP S3, % of S0 mean'], ra, landscape=True,
  groups=[['Panel A. Algerian results', 0], ['', 1], ['Algerian pipeline supply', 5], ['Algerian ammonia supply', 3]],
  widths=[30, 9, 9, 10, 9, 9, 9, 9, 8], font=7.5)
T(None,
  ['Variant', 'Oman − DZ ammonia gap S3, p50', 'DZ ammonia becomes cheaper than Oman within S0–S3 (% draws)', 'Conditional median break-even GPR (% above mean)', 'Australia − DZ ammonia gap S3, p50', 'Chile − DZ pipeline gap S3, p50', 'Chile − DZ pipeline gap S3, 90% interval', 'DZ pipeline cheaper than Chile, S3 (% draws)', 'Oman cost S3, p50', 'Egypt cost S3, p50'], rb, landscape=True,
  groups=[['Panel B. Competitive position', 0]],
  note='Gaps: competitor cost minus Algerian cost (positive: Algeria cheaper). Competitor betas of the first model version: Morocco 0.8, Egypt 1.1, Oman 1.2, Australia 0.3, Chile 0.3. Sohar: Oman exports from Sohar, inside the Gulf of Oman area (routes through Hormuz and the Red Sea, or Hormuz and the Cape). Midstream variant: 70% of the pipeline tariff and of the distance-independent ammonia cost F is treated as capital recovery over 30 years and moves with the exporter’s WACC; it is an upper bound, because import-side cracking and the European pipeline sections are financed outside the exporting country. Fuel variant: the cargo used as fuel and lost as boil-off is valued at the production cost plus 1 USD/kg. Independent yield variant: one PV yield factor per site, drawn from a separate random stream, in place of one common factor. The three bounding parameters are authors’ assumptions (params/production.yaml).',
  widths=[26, 8, 10, 9, 8, 8, 10, 9, 7, 7], font=7.5)

# ---------------------------------------------------------------- S7
H('S7. 2030 calibration')
P('The 2030 calibration replaces the electrolyser capital cost Tri(750, 1,300, 2,000) USD/kW with Tri(950, 1,250, 1,450) USD/kW (IEA, 2024) and keeps every other input. This distribution is a deliberately cautious sensitivity: its mode is below the 2023 mode but its range is narrower, so the lower bound is an assumption that should be replaced if a source supports a lower 2030 floor.')
rows = []
for m in ['pipeline', 'ship']:
    for s_ in SCEN:
        c = B30['costs'][f'Algeria|{m}|{s_}']['total']; g_ = B30['grp'][f'Algeria|{m}|{s_}']
        rows.append([MODE[m], s_, f(c['p50']), f"{f(c['p05'])}–{f(c['p95'])}", f(g_['grp']['p50']), f"{f(g_['grp']['p05'])}–{f(g_['grp']['p95'])}", f(100 * g_['pct_of_S0_mean'], 1)])
T('Table S10. Algerian delivered cost and GRP with the 2030 electrolyser cost (USD/kg H2).', ['Mode', 'Scenario', 'Cost p50', 'Cost 90% interval', 'GRP p50', 'GRP 90% interval', 'GRP % of S0 mean'], rows,
  widths=[18, 11, 12, 18, 12, 16, 13], font=9)
rows = []
for cn in COMP:
    for s_ in ['S0', 'S3', 'H26']:
        gp = B30['gaps'][f'{cn}|pipeline'][s_]; ga = B30['gaps'][f'{cn}|ship'][s_]
        rows.append([cn, s_, f(B30['costs'][f'{cn}|ship|{s_}']['total']['p50']), f(gp['gap']['p50']), pct(gp['share_algeria_cheaper']), f(ga['gap']['p50'])])
T('Table S11. Competitors in the 2030 calibration (USD/kg H2).', ['Competitor', 'Scenario', 'Cost p50', 'Gap vs DZ pipeline, p50', 'DZ pipeline cheaper (% draws)', 'Gap vs DZ ammonia, p50'], rows,
  note='Gap: competitor cost minus Algerian cost (positive: Algeria cheaper). The rankings of the 2023 calibration are unchanged.', widths=[18, 13, 14, 19, 19, 17], font=9)

# ---------------------------------------------------------------- S8
H('S8. Observed 2026 data')
ob = pd.read_csv(REPO / 'data/raw/observed_2026.csv')
VAR = {'war_risk_ap': 'War-risk premium', 'embi_spread_change': 'Sovereign spread change', 'urea_price_change': 'Urea price change'}
rows = [[r.date, VAR.get(r.variable, r.variable), r.area, f'{r.value_low:g}', f'{r.value_high:g}', r.unit, r.source] for _, r in ob.iterrows()]
T('Table S12. Observed 2026 values used to calibrate scenario H26 and to test the ex-ante scenarios.', ['Date', 'Variable', 'Area', 'Low', 'High', 'Unit', 'Source'], rows, landscape=True,
  note='Source file: data/raw/observed_2026.csv, which also gives the URL of each source. War-risk premiums are additional premiums in % of hull value per transit. Quotes from brokers and the trade press are indicative, not transaction data. The monthly GPR values quoted in the article (Table 7) come from the index release of its authors and are not redistributed.',
  widths=[9, 14, 17, 5, 5, 20, 30], font=8)

# ---------------------------------------------------------------- S9–S11 prose
c = B['central']
H('S9. Changes in model version 2.1.0 and release 2.1.1')
P(f"Version 2.1.0 corrects two accounting conventions of version 2.0.0 and adds three bounding variants. (1) The annual cost of the PV plant is divided by the electricity that reaches the electrolyser, (1 − λ)Y, and no longer by the gross yield Y; the electrolyser full-load hours already used the clipped yield. At central parameters and a WACC of 8% the Algerian production cost is {c['wacc_8pct']['total']:.2f} USD/kg (electrolyser {c['wacc_8pct']['electrolyser']:.2f}, electricity {c['wacc_8pct']['electricity']:.2f}, water {c['wacc_8pct']['water']:.3f}); version 2.0.0 gave 5.67 USD/kg. (2) The 10,000 km reference voyage that is subtracted from the IRENA ammonia chain cost (Eq. 4) is valued at the exporter’s baseline (S0) production cost, so the distance-independent conversion cost no longer moves with the scenario WACC. In version 2.0.0 this produced an Algerian ammonia premium slightly below the pipeline premium; it is now slightly above it, because the fuel burnt on the voyage is valued at the scenario production cost. (3) Three variants were added: midstream capital exposed to the exporter’s WACC, a higher value of the cargo used as fuel, and independent PV yield factors (Table S9). (4) The Sobol table reports whether an input is active, structurally inactive or without effect on the sampled support (Table S7). (5) The observed data add dated war-risk quotes for the Red Sea and the Strait of Hormuz (30 March, 10–13 April, 18 June and 21–23 July 2026); scenario H26 is unchanged.")
P('Release 2.1.1 changes only this Supplementary Material and the script that writes it; the model code, parameters and outputs are those of version 2.1.0. Numbers that also appear in the article are now read at full precision and rounded once, so that they match the article (for example, Egypt’s S3 cost is 12.50 USD/kg, not 12.49, and the S3 premium is 17.3% of the baseline cost, not 17.4%). Table S9 was rebuilt: in release 2.1.0 two of its columns had the same label and Chilean values were shown in the Algerian panel. The Supplementary Material is also provided as a Word and a PDF file.')
P('Equation numbers follow the article: (1) delivered cost, (2) production cost, (3) voyage cost, (4) ammonia transport, (5) route choice, (6) insurance, (7) WACC, (8) GRP, (9) Shapley split, (10) cost gap and security premium.')

H('S10. Specifications proposed but not estimated')
P('The first version of this work proposed three econometric models: a DCC-MIDAS-X model of the long-run correlation between the GPR index and hydrogen cost drivers, a TVP-VAR frequency-connectedness model, and a mediation model splitting the effect of GPR between financing, insurance, buyer-preference and fossil-input channels. None of them was estimated, and the article does not use them. They could not be estimated credibly on the available data, for four reasons: (1) Algeria has no traded external sovereign bond, so no market series exists for its financing channel; (2) war-risk premiums are available only as irregular broker quotes; (3) the monthly sample of the hydrogen-specific variables is short; and (4) a synthetic cost index built from the same drivers would make the dependent variable a function of its own regressors. The code of these specifications is kept in the extensions/ folder of the repository for transparency only.')
P('The estimation that would most improve the framework is the elasticity of project financing costs to geopolitical shocks. A feasible design uses local projections of daily or weekly sovereign spreads (JPMorgan EMBI constituents) and of project-finance pricing on standardised GPR shocks, in the spirit of Kharroubi (2026), with the 2024 Red Sea episode and the 2026 Hormuz closure as event windows. The estimated elasticities would replace the scenario uplifts and the default-spread betas of Eq. (7). A second step would estimate per-transit war-risk premiums as a function of incidents and of the GPR index from a panel of broker quotes, if such a panel can be obtained.')

H('S11. Code and data availability')
P(f'The code, parameter files, observed 2026 data, this Supplementary Material and all outputs (release {RELEASE}) are archived at Zenodo ({ZENODO}) and mirrored at GitHub (https://github.com/rabia-bousbialaiche-77/algeria-h2-geopolitical-premium). Licences: MIT for the code; CC BY 4.0 for the documentation and outputs. The GPR index is available from its authors (https://www.matteoiacoviello.com/gpr.htm).')

refs = [
 'Caldara D, Iacoviello M. Measuring geopolitical risk. Am Econ Rev 2022;112:1194–225. https://doi.org/10.1257/aer.20191823.',
 'Damodaran A. Country default spreads and risk premiums, January 2026 update [dataset]. New York University Stern School of Business; 2026. https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html.',
 'DNV. Investing in future ammonia markets [expert story]. Høvik: DNV; 2024. https://www.dnv.com/expert-story/maritime-impact/investing-in-future-ammonia-markets/ [accessed 14 November 2026].',
 'ESMAP. Global photovoltaic power potential by country. Washington, DC: World Bank; 2020.',
 'Halili G. searoute: a Python package for computing shortest sea routes (version 1.6.0) [software]. https://github.com/genthalili/searoute-py.',
 'Herman J, Usher W. SALib: an open-source Python library for sensitivity analysis. J Open Source Softw 2017;2:97. https://doi.org/10.21105/joss.00097.',
 'International Energy Agency. Global hydrogen review 2023. Paris: IEA; 2023. https://www.iea.org/reports/global-hydrogen-review-2023.',
 'International Energy Agency. Global hydrogen review 2024. Paris: IEA; 2024. https://www.iea.org/reports/global-hydrogen-review-2024.',
 'International Renewable Energy Agency. Global hydrogen trade to meet the 1.5°C climate goal: Part II – technology review of hydrogen carriers. Abu Dhabi: IRENA; 2022.',
 'International Renewable Energy Agency. Renewable power generation costs in 2023. Abu Dhabi: IRENA; 2024.',
 'Kharroubi E. Maritime chokepoints and the global economy: evidence from the Strait of Hormuz. BIS Working Papers No. 1378. Basel: Bank for International Settlements; 2026.',
 'PtX Hub. A first look at water demand for green hydrogen and concerns and opportunities with desalination. 2 February 2024. https://ptx-hub.org/a-first-look-at-water-demand-for-green-hydrogen-and-concerns-and-opportunities-with-desalination/ [accessed 14 November 2026].',
 'Saltelli A, Annoni P, Azzini I, Campolongo F, Ratto M, Tarantola S. Variance based sensitivity analysis of model output. Design and estimator for the total sensitivity index. Comput Phys Commun 2010;181:259–70. https://doi.org/10.1016/j.cpc.2009.09.018.',
 'Sobol′ IM. Global sensitivity indices for nonlinear mathematical models and their Monte Carlo estimates. Math Comput Simul 2001;55:271–80. https://doi.org/10.1016/S0378-4754(00)00270-6.',
 'Solargis, World Bank (ESMAP). Global Solar Atlas 2.x, long-term PVOUT (data version 2.2.68) [dataset; accessed 14 November 2026]. https://globalsolaratlas.info.',
 'Timmerberg S, Kaltschmitt M. Hydrogen from renewables: supply from North Africa to Central Europe as blend in existing pipelines – potentials and costs. Appl Energy 2019;237:795–809. https://doi.org/10.1016/j.apenergy.2019.01.030.',
]
blocks.append({'type': 'refs', 'items': refs})
for b in blocks:  # store image paths relative to the repository
    if b['type'] == 'image': b['path'] = str(Path(b['path']).relative_to(REPO))
OUT.parent.mkdir(exist_ok=True)
json.dump(blocks, open(OUT, 'w'), ensure_ascii=False, indent=1)

L = []
cell = lambda x: str(x).replace('|', '/')
for b in blocks:
    t = b['type']
    if t == 'title': L += [f"**{b['text']}**", '']
    elif t in ('subtitle',): L += [f"**{b['text']}**", '']
    elif t == 'authors': L += [b['text'], '']
    elif t == 'h1': L += [f"# {b['text']}", '']
    elif t == 'p': L += [b['text'], '']
    elif t == 'code': L += ['`' + '`; `'.join(b['lines']) + '`', '']
    elif t == 'contents':
        L += ['| Section | Content | Related part of the article |', '|---|---|---|'] + [f'| {a} | {c} | {r} |' for a, c, r in b['items']] + ['']
    elif t == 'image': L += [f"![](../{b['path']}){{width=16cm}}", '', b['caption'], '']
    elif t == 'table':
        if b['caption']: L += [b['caption'], '']
        if b.get('groups') and b['groups'][0][1] == 0: L += [f"**{b['groups'][0][0]}**", '']
        L += ['| ' + ' | '.join(map(cell, b['header'])) + ' |', '|' + '---|' * len(b['header'])]
        L += ['| ' + ' | '.join(map(cell, r)) + ' |' for r in b['rows']] + ['']
        if b.get('note'): L += ['Note. ' + b['note'], '']
    elif t == 'refs': L += ['# References', ''] + sum([[r, ''] for r in b['items']], [])
MD.write_text('\n'.join(L), encoding='utf-8')
print(f'wrote {MD.relative_to(REPO)} and {OUT.relative_to(REPO)} ({len(blocks)} blocks)')
