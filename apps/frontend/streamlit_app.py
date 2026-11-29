"""AgriShield's API-only Streamlit interface."""
import base64
import csv
import html
import importlib
import io
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="AgriShield | Agricultural intelligence", page_icon="🌿", layout="wide", initial_sidebar_state="expanded")


def _reload_stale_shared_modules() -> None:
    """Reload local ``shared.*`` modules after an in-place git pull (e.g. Streamlit Cloud).

    Streamlit Community Cloud pulls repository updates without restarting the Python
    interpreter when requirements are unchanged, leaving previously imported ``shared.*``
    modules pinned in ``sys.modules`` to stale code and causing ``ImportError`` when new
    helpers are imported. Checking each module's recorded mtime reloads only when the
    source on disk changed.
    """
    def _needs_reload(mod) -> bool:
        mod_file = getattr(mod, "__file__", None)
        if not mod_file:
            return False
        try:
            mtime = Path(mod_file).stat().st_mtime_ns
        except OSError:
            return False
        return getattr(mod, "_LOADED_MTIME_NS", None) != mtime

    reloaded_any = False
    map_chain_dirty = False
    for name in ("shared.scales", "shared.map_data", "shared.county_map"):
        mod = sys.modules.get(name)
        if mod is None:
            continue
        if map_chain_dirty or _needs_reload(mod):
            try:
                importlib.reload(mod)
            except Exception:
                sys.modules.pop(name, None)
            map_chain_dirty = True
            reloaded_any = True

    api_mod = sys.modules.get("shared.api_client")
    if api_mod is not None and _needs_reload(api_mod):
        try:
            importlib.reload(api_mod)
        except Exception:
            sys.modules.pop("shared.api_client", None)
        reloaded_any = True

    if reloaded_any:
        st.cache_data.clear()


_reload_stale_shared_modules()

from shared.api_client import APIError, ConfigurationError, get_client  # noqa: E402
from shared.county_map import county_map, legend_scores, map_caption  # noqa: E402
from shared.map_data import county_centroids, normalize_county_name  # noqa: E402
from shared.scales import BAND_COLORS, BAND_ORDER  # noqa: E402

ASSETS = Path(__file__).resolve().parent / "assets"
try:
    client = get_client()
except ConfigurationError as exc:  # fail visibly, not on the first click
    st.error(f"Dashboard configuration error: {exc}")
    st.stop()


@st.cache_data(show_spinner=False)
def _hero_image_base64() -> str:
    return base64.b64encode((ASSETS / "agrishield-landscape.jpg").read_bytes()).decode()


def inject_style():
    image = _hero_image_base64()
    st.markdown(f'''<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=DM+Serif+Display&display=swap');
    .stApp {{background:#f6f8f3;color:#203b2a;font-family:'DM Sans',sans-serif;}}
    [data-testid="stSidebar"] {{background:#173e2c;}}
    [data-testid="stSidebar"] *, [data-testid="stSidebar"] p {{color:#eef5e9 !important;}}
    [data-testid="stSidebar"] [data-testid="stRadio"] label {{padding:8px 0;}}
    .block-container {{padding-top:2rem;padding-bottom:4rem;max-width:1400px;}}
    h1,h2,h3 {{color:#173e2c;letter-spacing:-.035em;}}
    h1,h2 {{font-family:'DM Serif Display',serif;}}
    .hero {{min-height:278px;border-radius:18px;padding:38px 42px;display:flex;flex-direction:column;justify-content:center;color:white;background:linear-gradient(90deg,rgba(14,48,29,.92),rgba(20,55,32,.57) 54%,rgba(20,55,32,.08)),url("data:image/jpeg;base64,{image}") center 54%/cover;}}
    .hero h1 {{color:white;font-size:2.9rem;line-height:1.04;margin:10px 0 14px;max-width:590px;}}
    .hero p {{color:#edf5e8;max-width:560px;font-size:1rem;line-height:1.6;margin:0;}}
    .eyebrow {{color:#a8d79d;font-weight:700;font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;}}
    .section-label {{color:#628168;font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:.72rem;margin-top:1.5rem;}}
    .intro {{color:#6a7d6d;line-height:1.6;margin-top:-.4rem;}}
    .map-legend {{display:flex;flex-wrap:wrap;align-items:center;gap:4px 18px;margin:-6px 0 8px;font-size:.82rem;color:#33493a;}}
    .map-legend span {{display:inline-flex;align-items:center;gap:6px;}}
    .map-legend i {{width:11px;height:11px;border-radius:50%;border:1px solid rgba(32,54,42,.45);display:inline-block;}}
    .map-legend .muted {{color:#6b7d6f;font-size:.76rem;}}
    .feature-card {{background:white;border:1px solid #e4ebe0;border-radius:14px;padding:20px;min-height:145px;box-shadow:0 3px 14px rgba(30,65,40,.025);}}
    .feature-card .icon {{font-size:1.25rem;background:#edf4e8;border-radius:10px;padding:8px;display:inline-block;margin-bottom:12px;}}
    .feature-card strong {{display:block;font-size:1rem;color:#203d2a;margin-bottom:5px;}}
    .feature-card span {{font-size:.83rem;color:#6d8070;line-height:1.45;}}
    .soft-note {{background:#edf4e9;border:1px solid #d9e9d4;border-radius:12px;padding:15px 18px;color:#45664d;font-size:.85rem;line-height:1.5;}}
    [data-testid="stMetric"] {{background:#fff;border:1px solid #e3ebdf;border-radius:12px;padding:16px;}}
    [data-testid="stMetricValue"] {{color:#1d4b30;}}
    [data-testid="stForm"] {{background:white;border:1px solid #e1eadd;border-radius:16px;padding:24px;}}
    .stButton > button[kind="primary"], .stFormSubmitButton > button {{background:#2b6842;border:0;border-radius:9px;color:#fff;font-weight:700;}}
    .stButton > button, .stDownloadButton > button {{border-radius:9px;}}
    div[data-testid="stExpander"] {{background:white;border:1px solid #e1eadd;border-radius:12px;}}
    @media(max-width:640px) {{.hero {{padding:27px;min-height:250px}} .hero h1 {{font-size:2.1rem}}}}
    </style>''', unsafe_allow_html=True)


def _map_row(record, centroids):
    """Attach the county centroid to a result row, or drop it if it cannot be placed."""
    county = normalize_county_name(record.get('county'))
    point = centroids.get(county)
    if point is None:
        return None
    return {**record, 'county': county, **point}


def api(call, *args, **kwargs):
    try:
        return call(*args, **kwargs)
    except APIError as exc:
        st.error(str(exc))
        return None


def page_heading(kicker, title, description):
    st.markdown(f'<div class="section-label">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="intro">{description}</p>', unsafe_allow_html=True)


_BAND_PLAIN_MEANING = {
    'Lower': 'Healthy green growth (0–24)',
    'Moderate': 'Mild dryness — watch closely (25–49)',
    'Elevated': 'Noticeable crop & pasture stress (50–74)',
    'High': 'Severe dryness / heavy stress (75–100)',
}

_BAND_SHORT_MEANING = {
    'Lower': 'Healthy green growth',
    'Moderate': 'Mild dryness',
    'Elevated': 'Noticeable stress',
    'High': 'Severe dryness',
}

_FEATURE_GUIDE = {
    'ndvi_lag1': (
        'Plant greenness last month (NDVI)',
        lambda v: f'{v:.2f} (0–1 scale)',
        'Satellite score of how green crops and pasture were last month (0 = bare dry ground, 1 = lush green cover). Lower numbers mean drier plants.',
    ),
    'ndvi_lag3': (
        'Plant greenness 3 months ago (NDVI)',
        lambda v: f'{v:.2f} (0–1 scale)',
        'How green crops and pasture looked three months earlier. Comparing this with last month shows whether plants are recovering or drying out.',
    ),
    'ndvi_roll3_mean': (
        '3-month average plant greenness',
        lambda v: f'{v:.2f} (0–1 scale)',
        'Average plant greenness over the past three months, smoothing out brief blips to show the wider growing trend.',
    ),
    'ndvi_roll3_std': (
        '3-month greenness swings',
        lambda v: f'{v:.3f}',
        'How sharply plant greenness rose or fell over the past three months. Big swings often happen when rains arrive late or stop suddenly.',
    ),
    'ndvi_anomaly': (
        'Greenness compared with normal',
        lambda v: f'{v:+.2f} vs. normal',
        'Whether plants were greener (+) or browner (−) than this county’s usual average. Negative values mean weaker vegetation than normal.',
    ),
    'temp_mean_c': (
        'Average air temperature',
        lambda v: f'{v:.1f} °C',
        'Average monthly temperature in °C. Higher heat dries soil faster and adds stress to crops and livestock.',
    ),
    'rainfall_mm': (
        'Monthly rainfall',
        lambda v: f'{v:.1f} mm',
        'Total rain that fell during this month (in millimetres). Less rain means less water reaching plant roots and pasture.',
    ),
    'soil_moisture': (
        'Topsoil moisture',
        lambda v: f'{v:.2f} (0 = dry, 0.45+ = wet)',
        'Amount of water stored in the top layer of soil (water fraction by volume). Low moisture means roots have little water to draw on.',
    ),
    'rainfall_anomaly': (
        'Rainfall compared with normal',
        lambda v: f'{v:+.1f} mm vs. normal',
        'How much wetter (+) or drier (−) this month was compared with this county’s typical rainfall for the same time of year.',
    ),
    'rain_3m_sum': (
        'Total rainfall over 3 months',
        lambda v: f'{v:.1f} mm',
        'Combined rain across this month and the two months before it. Shows whether soils and water pans were refilled recently.',
    ),
    'forage_dryness_index': (
        'Combined heat & pasture dryness',
        lambda v: f'{v:.2f}',
        'Combines drops in plant greenness, dry topsoil, and heat into one dryness measure. Higher numbers mean tougher conditions for grazing and crops.',
    ),
    'farming_ratio': (
        'Households that farm',
        lambda v: f'{v * 100:.0f}%',
        'Share of households in the county involved in farming (census baseline), showing how widely dry spells affect local livelihoods.',
    ),
    'livestock_share': (
        'Livestock focus (vs. crops)',
        lambda v: f'{v * 100:.0f}% livestock',
        'Share of agricultural households keeping livestock rather than growing crops only (census baseline). Pastoral areas respond differently to dry spells.',
    ),
    'irrigation_ratio': (
        'Farms using irrigation',
        lambda v: f'{v * 100:.0f}%',
        'Share of farming households using irrigation (census baseline). More irrigation helps cushion crops when rains fail.',
    ),
    'month_sin': (
        'Seasonal calendar timing (wet/dry cycle)',
        lambda v: f'{v:+.2f}',
        'Helps the model recognize Kenya’s normal rainy and dry seasons smoothly across the year.',
    ),
    'month_cos': (
        'Time of year (seasonal position)',
        lambda v: f'{v:+.2f}',
        'Works alongside the seasonal cycle so the model knows whether this month is normally a rainy season or a dry spell.',
    ),
}


def _feature_plain_info(feature_key: str, fallback_label: str | None = None):
    if feature_key in _FEATURE_GUIDE:
        return _FEATURE_GUIDE[feature_key]
    label = fallback_label or feature_key.replace('_', ' ').capitalize()
    return (label, lambda v: f'{v:.3f}' if isinstance(v, float) else str(v), 'Input measurement used by the model.')


def disclaimer():
    st.markdown(
        '<div class="soft-note"><strong>Good to know:</strong> AgriShield scores (0–100) estimate how dry or stressed '
        'crops and pasture appear from weather and satellite greenness data — <strong>0 is healthy and green</strong>, '
        '<strong>100 is heavily stressed</strong>. These scores are a decision-support guide, not official government alerts '
        'or confirmed crop losses. Always confirm with local extension officers before taking major action.</div>',
        unsafe_allow_html=True,
    )


def show_shap(explanation, key):
    if not explanation:
        st.info('A breakdown of what drove this score is not available right now.')
        return
    rows = explanation['values'][:10]
    meaningful = [x for x in rows if x.get('feature') not in ('month_sin', 'month_cos')]
    pushed_up = [x for x in meaningful if float(x.get('contribution', 0)) > 0.02][:2]
    pushed_down = [x for x in meaningful if float(x.get('contribution', 0)) < -0.02][:2]

    summary_parts = []
    if pushed_up:
        up_names = ', '.join(f"**{_feature_plain_info(x.get('feature', ''), x.get('label'))[0]}**" for x in pushed_up)
        summary_parts.append(f'🔺 **Pushed stress UP:** {up_names}')
    if pushed_down:
        down_names = ', '.join(f"**{_feature_plain_info(x.get('feature', ''), x.get('label'))[0]}**" for x in pushed_down)
        summary_parts.append(f'🟢 **Helped keep stress DOWN:** {down_names}')
    if summary_parts:
        st.markdown('  \n'.join(summary_parts))

    st.caption(
        'Each bar shows how much a factor pushed the stress score up (red = drier / more stress) or down '
        '(green = wetter / healthier) compared with a typical month. Longer bars had a bigger effect.'
    )
    frame = pd.DataFrame([
        {
            'Factor': _feature_plain_info(x.get('feature', ''), x.get('label'))[0],
            'Effect': x['contribution'],
            'Direction': 'Pushed stress up' if x['contribution'] >= 0 else 'Kept stress down (healthier)',
        }
        for x in rows
    ])
    frame = frame.iloc[::-1]
    fig = px.bar(
        frame,
        x='Effect',
        y='Factor',
        color='Direction',
        orientation='h',
        color_discrete_map={'Pushed stress up': '#b46041', 'Kept stress down (healthier)': '#438059'},
        labels={'Effect': 'Impact on stress score (← healthier  |  more stress →)', 'Factor': ''},
    )
    fig.update_layout(
        height=max(320, len(rows) * 36 + 95),
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        legend_title_text='',
    )
    st.plotly_chart(fig, width='stretch', key=key)


def show_analysis(analysis):
    is_ai = analysis.get('mode') == 'ai'
    reason = analysis.get('fallback_reason')
    if is_ai:
        st.markdown('#### 🤖 Gria’s explanation')
    elif reason == 'ai_unavailable':
        st.markdown('#### 🌱 Gria’s summary (temporary fallback)')
        st.info('Live Gria AI was temporarily busy or rate-limited by the upstream provider, so this local backend summary is shown instead. Click analyze again in a moment to retry live AI.')
    else:
        st.markdown('#### 🌱 Gria’s summary (offline-ready)')
    st.markdown(analysis['text'])
    st.caption('AI-generated text can contain mistakes; verify decisions with a local expert.' if is_ai else 'Generated locally from your score + SHAP — no external AI call needed. Verify with a local expert.')


def assessment_payload(result, schema):
    return {
        'county_name': result['county_name'],
        'period': result['period'],
        'accept_extrapolation': bool(result.get('extrapolated')),
        **{item['key']: result['features'][item['key']] for item in schema['features']},
    }


def remember_assessment(result):
    st.session_state.previous_assessment = st.session_state.get('last_successful_assessment')
    st.session_state.last_successful_assessment = result
    st.session_state.assessment = result
    st.session_state.report_key = None
    st.session_state.manual_analysis = None
    st.session_state.saved_history_notice = None


def _ensure_history_key():
    """Return the active private history key, creating one automatically on first save."""
    existing = (st.session_state.get('history_key') or '').strip()
    if existing:
        return existing, False
    created = api(client.new_history_key)
    if not created or not created.get('key'):
        return None, False
    st.session_state.history_key = created['key']
    st.session_state.history_key_created = True
    return created['key'], True


def _pdf_filename(prefix: str, county: str, period: str) -> str:
    slug = ''.join(ch if ch.isalnum() else '-' for ch in (county or 'county').lower()).strip('-') or 'county'
    return f"agrishield-{prefix}-{slug}-{period}.pdf"


def show_result(result):
    st.markdown('### Your assessment')
    a, b, c = st.columns(3)
    a.metric('Vegetation-stress score', f"{result['score']} / 100")
    b.metric('Score band', result['band'])
    c.metric('Observation period', result['period'])
    st.caption(f"{result['county_name']} County · Model: {result['model_used']} · Calculated by the backend from the inputs below")
    disclaimer()
    if result.get('extrapolated'):
        st.error(
            'Extrapolation: ' + ', '.join(item['label'] for item in result['training_range_warnings'])
            + ' lie outside the model training range. This score is an extrapolation and should not be used for decisions.'
        )
    elif result.get('training_range_warnings'):
        st.warning('Some inputs are outside the range seen in training: ' + ', '.join(item['label'] for item in result['training_range_warnings']) + '. The model may be less reliable for these values.')
    elif result.get('training_range_check') != 'checked':
        st.info('Training-range checks are unavailable for this model.')
    else:
        st.caption('Inputs are within the individual ranges observed in training; this does not guarantee their combination is familiar or that the score is accurate.')
    if result.get('measurements'):
        with st.expander('See the original measurements'):
            st.dataframe(pd.DataFrame([{'Measurement': k, 'Value': v} for k, v in result['measurements'].items()]), hide_index=True, width='stretch')
    with st.expander('What influenced this score? (SHAP)', expanded=True):
        show_shap(result.get('explanation'), 'assessment_shap')
    st.caption('If you ask Gria to analyze this assessment or include its analysis in a report, the model inputs and score may be sent to the configured AI provider. Do not include sensitive information.')
    if st.button('Ask Gria to analyze this assessment', key='analyze_assessment'):
        schema = api(client.schema)
        if schema:
            with st.spinner('Analyzing the model evidence…'):
                response = api(client.analyze_assessment, assessment_payload(result, schema), result)
            if response:
                st.session_state.manual_analysis = {'key': (result['county_name'], result['period'], result['model_probability']), 'analysis': response['analysis']}
    stored_analysis = st.session_state.get('manual_analysis')
    if stored_analysis and stored_analysis['key'] == (result['county_name'], result['period'], result['model_probability']):
        show_analysis(stored_analysis['analysis'])
    with st.expander('See the exact model inputs'):
        st.dataframe(pd.DataFrame([{'Input': k, 'Value': v} for k, v in result['features'].items()]), hide_index=True, width='stretch')

    st.markdown('#### Save to private history')
    include_gria_history = st.checkbox(
        'Include Gria analysis when saving to history',
        value=False,
        key='include_gria_history',
        help='Saves a Gria explanation alongside the score and SHAP inputs so it also appears in History and History PDFs.',
    )
    if st.button('Save assessment to history', key='save_assessment_history'):
        history_key, created_now = _ensure_history_key()
        if history_key:
            schema = api(client.schema)
            if schema:
                spinner_msg = 'Generating Gria analysis and saving to history…' if include_gria_history else 'Saving assessment to private history…'
                with st.spinner(spinner_msg):
                    saved_resp = api(
                        client.save_history,
                        history_key,
                        assessment_payload(result, schema),
                        result,
                        include_gria=include_gria_history,
                    )
                if saved_resp:
                    st.session_state.saved_history_notice = {
                        'key': (result['county_name'], result['period'], result['model_probability']),
                        'id': saved_resp['id'],
                        'created_now': created_now,
                        'history_key': history_key,
                        'has_analysis': bool(saved_resp.get('has_analysis')),
                    }
    notice = st.session_state.get('saved_history_notice')
    if notice and notice['key'] == (result['county_name'], result['period'], result['model_probability']):
        extra = ' (including Gria analysis)' if notice.get('has_analysis') else ''
        st.success(f"Assessment saved to your private history{extra} for up to 90 days. Open **History** in the sidebar to view or download it anytime.")
        if notice.get('created_now'):
            st.caption('A new private history key was created automatically — copy or download it so you can reopen your history later:')
            st.code(notice['history_key'])
            st.download_button(
                'Download my private history key',
                notice['history_key'],
                file_name='agrishield-private-history-key.txt',
                mime='text/plain',
                key='download_inline_history_key',
            )
    with st.expander('Use an existing private history key'):
        with st.form('inline_history_key_form'):
            inline_key = st.text_input('Existing private history key', type='password', key='inline_history_key_input')
            use_inline = st.form_submit_button('Unlock existing history key')
        if use_inline:
            cleaned_inline = (inline_key or '').strip()
            if not cleaned_inline:
                st.error('Enter your private history key.')
            elif api(client.history, cleaned_inline) is not None:
                st.session_state.history_key = cleaned_inline
                st.session_state.history_key_created = False
                st.success('Private history key unlocked — new saves will go into this history.')

    st.markdown('#### Download PDF report')
    st.caption('Reports expire after 7 days and require a private access token. Expired records are cleaned up when a new report is saved. Do not include sensitive personal information.')
    include_gria = st.checkbox('Include a Gria analysis in the PDF (may send inputs to the AI provider)', key='include_gria_report')
    if include_gria:
        st.caption('Includes a concise Gria explanation alongside the score card, weather/vegetation signals, SHAP breakdown, and provenance.')
    if st.button('Prepare PDF report', key='prepare_report'):
        schema = api(client.schema)
        if schema:
            payload = assessment_payload(result, schema)
            spinner_label = 'Generating Gria analysis and building PDF report…' if include_gria else 'Building PDF report…'
            with st.spinner(spinner_label):
                report = api(client.report, payload, result, include_gria)
            if report:
                st.session_state.report_pdf, st.session_state.report_snapshot = report
                st.session_state.setdefault('saved_reports', []).append({**st.session_state.report_snapshot, 'county': result['county_name'], 'period': result['period']})
                st.session_state.report_key = (result['county_name'], result['period'], result['model_sha256'], result['model_probability'])
    if st.session_state.get('report_key') == (result['county_name'], result['period'], result['model_sha256'], result['model_probability']):
        st.success('PDF report is ready to download.')
        st.download_button(
            'Download your report',
            st.session_state.report_pdf,
            file_name=_pdf_filename('assessment', result['county_name'], result['period']),
            mime='application/pdf',
        )
        if st.button('Delete saved report'):
            if api(client.delete_report, st.session_state.report_snapshot):
                st.session_state.report_key = None
                deleted_id = st.session_state.report_snapshot['id']
                st.session_state.saved_reports = [item for item in st.session_state.get('saved_reports', []) if item['id'] != deleted_id]
                st.success('Saved report deleted. Any PDF you already downloaded remains on your device.')
    previous = st.session_state.get('previous_assessment')
    if previous and (previous['county_name'], previous['period']) == (result['county_name'], result['period']):
        with st.expander('Compare with your previous assessment'):
            st.caption('A what-if comparison of two sets of inputs, recalculated using the current model. This is not a forecast or a causal estimate.')
            if st.button('Compare assessments'):
                schema = api(client.schema)
                if schema:
                    comparison = api(
                        client.compare_inputs,
                        assessment_payload(previous, schema),
                        assessment_payload(result, schema),
                    )
                    if comparison:
                        st.metric('Change in proxy score', f"{comparison['alternative']['score']} / 100", delta=f"{comparison['score_delta']:+d} points")
                        st.caption(comparison['meaning'])


inject_style()
with st.sidebar:
    st.markdown('### 🌿 AgriShield')
    st.caption('AGRICULTURAL INTELLIGENCE')
    st.divider()
    page = st.radio('WORKSPACE', ['Overview', 'Live conditions', 'Reported maize yields', 'New assessment', 'Historical explorer', 'History', 'Ask Gria'], label_visibility='collapsed')
    st.divider()
    st.markdown('**Built for better decisions**')
    st.caption('Explore agricultural signals with clarity, context and care.')
    health = api(client.health)
    if health:
        if health.get('model_loaded'):
            gria_note = " · Gria ready"
            if health.get('gria_available') is False:
                gria_note = " · Gria ready (local)"
            st.success(f"Backend connected · model ready{gria_note}")
        else:
            st.warning('Backend connected · model unavailable')
            if health.get('problems'):
                st.caption(" · ".join(health['problems'][:2]))
    saved_reports = st.session_state.get('saved_reports', [])
    if saved_reports:
        st.divider()
        st.markdown('**Saved in this session**')
        for saved in list(saved_reports):
            st.caption(f"{saved['county']} · {saved['period']}")
            if st.button('Delete saved report', key='delete_' + saved['id']):
                if api(client.delete_report, saved):
                    st.session_state.saved_reports = [item for item in saved_reports if item['id'] != saved['id']]
                    if st.session_state.get('report_snapshot', {}).get('id') == saved['id']:
                        st.session_state.report_key = None
                    if st.session_state.get('historical_snapshot', {}).get('id') == saved['id']:
                        st.session_state.historical_pdf_key = None
                    st.rerun()
    if st.session_state.get('history_key'):
        st.caption('🔑 Private history unlocked')
    st.caption('Research prototype · Kenya')

if page == 'Overview':
    st.markdown('''<div class="hero"><span class="eyebrow">🌱 &nbsp; AGRICULTURAL INTELLIGENCE FOR KENYA</span><h1>Better insight.<br>Stronger communities.</h1><p>Turn agricultural observations into a clearer picture of vegetation stress, and explore historical patterns across Kenya.</p></div>''', unsafe_allow_html=True)
    st.markdown('<div class="section-label">YOUR WORKSPACE</div>', unsafe_allow_html=True)
    st.subheader('A clearer view of the land')
    st.markdown('<p class="intro">Explore the tools designed to help you understand the signals behind changing conditions.</p>', unsafe_allow_html=True)
    cards = st.columns(3)
    for col, icon, title, desc in zip(cards, ['🌾', '🗺️', '✦'], ['Assess your observations', 'Explore historical patterns', 'Ask Gria'], ['Enter your own measurements and receive a model score.', 'Compare the project’s historical county data for a selected month.', 'Chat freely on Kenyan agriculture, crops & livestock, or attach optional county evidence.'], strict=False):
        with col:
            st.markdown(f'<div class="feature-card"><div class="icon">{icon}</div><strong>{title}</strong><span>{desc}</span></div>', unsafe_allow_html=True)
    st.write('')
    disclaimer()
    st.markdown('#### How to get started')
    st.write('Choose **New assessment** in the sidebar, select a county and month, and enter the requested measurements. Every value sent to the model is shown with your result.')

elif page == 'Live conditions':
    page_heading('LIVE WEATHER', 'Current conditions across Kenya', 'Current weather at one representative point in each county, updated by Open-Meteo.')
    st.warning('Weather is modelled for a point, not a county average. This is not a live crop or forage risk map, field measurement, forecast of losses, or official warning.')
    @st.fragment(run_every=600)
    def live_map():
        data = api(client.live_weather)
        if not data:
            st.info('Live conditions are unavailable. The app will not substitute historical data. Try again later.')
            return
        df = pd.DataFrame(data['observations'])
        st.caption(f"Source: Open-Meteo · Last retrieved: {data['retrieved_at']} · Model times: {df['time_utc'].min()} to {df['time_utc'].max()} · Updates every 10 minutes")
        st.caption('Open-Meteo current conditions come from weather models; the free API is intended for non-commercial use. See https://open-meteo.com/ for attribution and terms.')
        st.metric('County locations available', f"{len(df)} / 47")
        options = {'Temperature (°C)': 'temperature_c', 'Relative humidity (%)': 'humidity_percent', 'Precipitation (mm per model interval)': 'precipitation_mm', 'Wind speed (km/h)': 'wind_kmh'}
        selected = st.selectbox('Weather indicator', list(options))
        column = options[selected]
        fig = county_map(
            df.to_dict('records'),
            band_key=None,
            value_key=column,
            value_label=selected,
            hover_lines=lambda row: (
                f"{row['temperature_c']} °C · {row['humidity_percent']}% humidity<br>"
                f"{row['precipitation_mm']} mm per interval · {row['wind_kmh']} km/h<br>"
                f"Model time {row['time_utc']}"
            ),
            height=580,
        )
        if fig is None:
            st.warning('The county map asset could not be loaded, so the map is unavailable.')
            st.dataframe(df, hide_index=True, width='stretch')
            return
        st.plotly_chart(fig, width='stretch')
        st.caption(map_caption(fig))
        st.dataframe(df.rename(columns={'county': 'County', 'temperature_c': 'Temperature °C', 'humidity_percent': 'Humidity %', 'precipitation_mm': 'Precipitation mm / interval', 'wind_kmh': 'Wind km/h', 'time_utc': 'Model time UTC', 'interval_seconds': 'Interval seconds'}), hide_index=True, width='stretch')
        st.caption('Coordinates are representative points from the project, not field stations. Precipitation is the amount over the provider’s stated model interval.')
    live_map()

elif page == 'Reported maize yields':
    page_heading('REPORTED CROP OUTCOMES', 'Maize production by county', 'Explore reported historical maize yields, separate from the vegetation proxy.')
    st.warning('These are historical reported annual maize yields, not a live risk map or a model prediction. The third-party workbook is attributed to Kilimodata/KNBS but its primary source has not been independently verified.')
    years = api(client.maize_years)
    if years:
        year = st.selectbox('Harvest year', years)
        data = api(client.maize_outcomes, year)
        if data:
            frame = pd.DataFrame(data['observations'])
            valid = frame[frame['quality_flag'] == 'ok']
            st.metric('Counties with usable records', f'{len(valid)} / 47')
            if len(valid) < 47:
                st.info('Some reported values are inconsistent or lack harvested area and are not shown as yields. See the table for flags.')
            centroids = county_centroids()
            plotted = [_map_row(record, centroids) for record in valid.to_dict('records')]
            plotted = [row for row in plotted if row is not None]
            fig = county_map(
                plotted,
                band_key=None,
                value_key='yield_tonnes_per_ha',
                value_label='Reported yield (t/ha)',
                hover_lines=lambda row: f"Reported yield: {row['yield_tonnes_per_ha']:.2f} t/ha",
                height=560,
            ) if plotted else None
            if fig is None:
                st.warning('No reported yields can be placed on the map.')
                st.dataframe(frame, hide_index=True, width='stretch')
            else:
                st.plotly_chart(fig, width='stretch')
                st.caption(map_caption(fig) + ' Dot colour is the reported yield, not a risk band.')
                st.caption('Dot indicators represent reported county yields (tonnes/ha), not crop failure or risk scores. Yields depend on crop type, planting, area, weather and other factors.')
            st.dataframe(frame.rename(columns={'county': 'County', 'yield_tonnes_per_ha': 'Yield (tonnes/ha)', 'harvested_area_ha': 'Harvested area (ha)', 'production_tonnes': 'Production (tonnes)', 'quality_flag': 'Quality flag'}), hide_index=True, width='stretch')
            st.markdown(f"Sources: [KNBS catalogue]({data['source_page']}) · [workbook mirror]({data['mirror']}). 2019 is not present in this workbook.")

elif page == 'New assessment':
    page_heading('01 / YOUR OBSERVATIONS', 'Create an assessment', 'Bring your own observations. All fields are required so the model never fills gaps with invented values.')
    disclaimer()
    schema = api(client.schema)
    counties = api(client.counties)
    if schema is not None and counties is not None:
        manual, raw_tab, csv_tab = st.tabs(['✎  Enter model inputs', '🌱  Calculate from measurements', '↑  Upload a CSV'])
        with manual:
            st.caption('A fraction is a value from 0 to 1: for example, 0.25 means 25%. Use measurements and definitions consistent with the model training data.')
            with st.form('assessment_form'):
                left, right = st.columns(2)
                county = left.selectbox('County', counties, index=None, placeholder='Choose a county')
                date = right.date_input('Observation month', value=None, help='Choose any day in the month your measurements describe.')
                values = {}
                for group in ['Weather & soil', 'Vegetation', 'County livelihoods']:
                    st.markdown(f'#### {group}')
                    fields = [f for f in schema['features'] if f['group'] == group]
                    for i in range(0, len(fields), 2):
                        cols = st.columns(2)
                        for col, field in zip(cols, fields[i:i+2], strict=False):
                            values[field['key']] = col.number_input(f"{field['label']} ({field['unit']})", min_value=float(field['minimum']), max_value=float(field['maximum']), value=None, step=0.01, format='%.6f', help=field['help'], key='feature_' + field['key'])
                st.caption('The model also uses two seasonal values. The backend calculates these from your selected month; you do not need to enter them.')
                accept_extrapolation = st.checkbox(
                    'Score even if a value is outside the model training range',
                    value=False,
                    help='The result will be labelled as an extrapolation and should not be used for decisions.',
                )
                submitted = st.form_submit_button('Generate assessment  →', type='primary', width='stretch')
            if submitted:
                st.session_state.assessment = None
                st.session_state.report_key = None
                missing = [f['label'] for f in schema['features'] if values[f['key']] is None]
                if not county or not date or missing:
                    st.error('Please choose a county and month and complete every measurement.' + (' Missing: ' + ', '.join(missing) if missing else ''))
                else:
                    payload = {'county_name': county, 'period': date.strftime('%Y-%m'), **values,
                               'accept_extrapolation': accept_extrapolation}
                    with st.spinner('Evaluating your observations…'):
                        result = api(client.predict, payload)
                    if result:
                        remember_assessment(result)
                        st.session_state.report_key = None
                        st.rerun()
        with raw_tab:
            st.write('Have the original measurements? Enter them below and the backend will calculate the indicators using the same formulas as model training.')
            st.caption('For the normal rainfall, use this county and calendar month’s 2015–2023 average. For normal NDVI and its variation, use the county’s 2015–2023 mean and sample standard deviation. The same training sources and definitions are needed for comparable results.')
            raw_groups = {
                'Rain, temperature & soil': [
                    ('rainfall_mm', 'Rainfall this month (mm)', 0., 2000.),
                    ('rain_previous_1', 'Rainfall last month (mm)', 0., 2000.),
                    ('rain_previous_2', 'Rainfall two months ago (mm)', 0., 2000.),
                    ('rain_normal', 'Normal rainfall for this calendar month (mm)', 0., 2000.),
                    ('temp_mean_c', 'Average temperature this month (°C)', -20., 60.),
                    ('soil_moisture', 'Average soil moisture this month (m³/m³)', 0., 1.),
                ],
                'Vegetation greenness': [
                    ('ndvi_lag1', 'NDVI last month', -1., 1.),
                    ('ndvi_lag2', 'NDVI two months ago', -1., 1.),
                    ('ndvi_lag3', 'NDVI three months ago', -1., 1.),
                    ('ndvi_historical_mean', 'County’s historical average NDVI', -1., 1.),
                    ('ndvi_historical_std', 'County’s historical NDVI variation', 0., 2.),
                ],
                'County households': [
                    ('total_households', 'Total households', 1, 100000000),
                    ('farming_households', 'Households farming', 0, 100000000),
                    ('crop_households', 'Households growing crops', 0, 100000000),
                    ('livestock_households', 'Households keeping livestock', 0, 100000000),
                    ('irrigation_households', 'Farming households using irrigation', 0, 100000000),
                ],
            }
            with st.form('measurement_form'):
                a, b = st.columns(2)
                raw_county = a.selectbox('County', counties, index=None, placeholder='Choose a county', key='raw_county')
                raw_date = b.date_input('Observation month', value=None, key='raw_date')
                raw_values = {}
                for group, fields in raw_groups.items():
                    st.markdown(f'#### {group}')
                    for i in range(0, len(fields), 2):
                        for col, (key, label, minimum, maximum) in zip(st.columns(2), fields[i:i+2], strict=False):
                            if isinstance(minimum, int):
                                raw_values[key] = col.number_input(label, min_value=minimum, max_value=maximum, value=None, step=1, key='raw_' + key)
                            else:
                                raw_values[key] = col.number_input(label, min_value=minimum, max_value=maximum, value=None, step=0.01, format='%.6f', key='raw_' + key)
                raw_accept_extrapolation = st.checkbox(
                    'Score even if a calculated indicator is outside the model training range',
                    value=False,
                    key='raw_accept_extrapolation',
                    help='The result will be labelled as an extrapolation and should not be used for decisions.',
                )
                raw_submitted = st.form_submit_button('Calculate and assess  →', type='primary', width='stretch')
            if raw_submitted:
                st.session_state.assessment = None
                st.session_state.report_key = None
                if not raw_county or not raw_date or any(v is None for v in raw_values.values()):
                    st.error('Please choose a county and month and complete every measurement.')
                else:
                    payload = {'county_name': raw_county, 'period': raw_date.strftime('%Y-%m'), **raw_values,
                               'accept_extrapolation': raw_accept_extrapolation}
                    with st.spinner('Calculating indicators and evaluating your observations…'):
                        result = api(client.predict_measurements, payload)
                    if result:
                        remember_assessment(result)
        with csv_tab:
            st.write('Upload a UTF-8 CSV containing **one complete observation**. Column names and units must match the template. No missing values are filled in automatically.')
            st.caption('Values outside the model training range are rejected with the offending column. If you genuinely have such an observation, add an `accept_extrapolation` column set to `true`; the result is then labelled as an extrapolation.')
            buffer = io.StringIO()
            csv.writer(buffer).writerow(schema['csv_columns'] + ['accept_extrapolation'])
            st.download_button('Download empty CSV template', buffer.getvalue(), 'agrishield-template.csv', 'text/csv')
            with st.form('csv_form'):
                upload = st.file_uploader('Choose a CSV file', type=['csv'])
                csv_submit = st.form_submit_button('Assess uploaded data', type='primary')
            if csv_submit:
                st.session_state.assessment = None
                st.session_state.report_key = None
                if upload is None:
                    st.error('Choose a CSV file first.')
                else:
                    with st.spinner('Checking and evaluating your file…'):
                        result = api(client.predict_csv, upload.name, upload.getvalue())
                    if result:
                        remember_assessment(result)
                        st.session_state.report_key = None
        if st.session_state.get('assessment'):
            st.divider()
            show_result(st.session_state.assessment)

elif page == 'Historical explorer':
    page_heading(
        '02 / HISTORICAL DATA',
        'Explore Kenya’s past seasons',
        'Look back at past growing conditions across all 47 Kenyan counties. Each county gets a stress score from 0 (healthy and green) to 100 (very dry and stressed) using past satellite and weather records. This page shows past records only — open Live conditions for today’s weather.',
    )
    disclaimer()

    with st.expander('How to read this page (Plain-English guide)', expanded=False):
        st.markdown(
            """
            - **Stress score (0–100):** Shows how dry or stressed crops and pasture looked during that month. **Lower is healthier; higher means drier conditions.**
            - **Score levels:**
              - **Lower (0–24):** Crops and pasture look green and healthy for the season.
              - **Moderate (25–49):** Mild dryness or slightly weaker plant growth — worth watching.
              - **Elevated (50–74):** Noticeable dryness and stress on crops or grazing land.
              - **High (75–100):** Heavy dryness or much weaker plant growth than normal.
            - **What the features measure:**
              - **Plant greenness (NDVI):** A satellite score from **0** (bare dry earth) to **1** (thick green vegetation).
              - **Rainfall (mm):** Total rain measured across the county during that month (and over the last 3 months).
              - **Topsoil moisture:** How much water is held in the upper soil (**0** = bone dry, **0.45+** = very wet soil).
              - **Combined heat & pasture dryness:** Combines heat, dry soil, and drops in greenness into one dryness gauge.
            """
        )

    months = api(client.historical_months)
    if months is not None:
        if not months:
            st.warning('No past county records are loaded on the server right now. Ask the administrator to load the historical dataset.')
        else:
            month = st.selectbox(
                'Choose a past month to inspect',
                sorted(months, reverse=True),
                key='hist_explorer_month',
                help='Pick any past month in the dataset to see how all 47 counties performed.',
            )
            data = api(client.historical, month)
            if data:
                df = pd.DataFrame(data['observations'])
                a, b, c = st.columns(3)
                a.metric('Counties with data', len(df))
                b.metric('National average score', f"{df['score'].mean():.1f} / 100")
                c.metric('Selected month', month)
                st.caption('The national average is a simple average across all counties for this month — higher numbers mean drier, more stressed conditions overall.')
                st.info(f"Past records only · Latest month available: {max(months)}. For current weather conditions, open Live conditions in the sidebar.")
                if len(df) < 47:
                    st.warning(f"Only {len(df)} of 47 counties had complete records for this month; counties with missing data are left unscored.")
                centroids = county_centroids()
                plotted = [_map_row(record, centroids) for record in df.to_dict('records')]
                plotted = [row for row in plotted if row is not None]
                name_all = st.toggle(
                    'Show every county name on the map',
                    value=True,
                    key='hist_label_all',
                    help='Turn off for a cleaner map — you can still hover over any dot to see the county name and score.',
                )
                fig = (
                    county_map(
                        plotted,
                        band_key='band',
                        height=600,
                        label_all=name_all,
                        hover_lines=lambda row: (
                            f"Stress score: {row['score']} / 100<br>"
                            f"Level: {row['band']} — {_BAND_SHORT_MEANING.get(row['band'], '')}<br>"
                            f"Region: {row.get('region', 'Kenya')}"
                        ),
                    )
                    if plotted
                    else None
                )
                if fig is not None:
                    st.plotly_chart(fig, width='stretch', key=f'hist_map_{month}_{name_all}')
                    legend_scores()
                    st.caption(
                        map_caption(fig)
                        + ' Green dots mean healthier conditions; orange and rust dots mean higher dryness stress. Each dot sits at the centre of the county.'
                    )
                else:
                    st.warning('No scored counties could be placed on the map.')
                counts = df['band'].value_counts().reindex(list(BAND_ORDER), fill_value=0).reset_index()
                counts.columns = ['Stress level', 'Counties']
                st.markdown('#### How many counties fell into each stress level?')
                st.caption('Counts how many counties had Lower (healthy green), Moderate, Elevated, or High dryness stress during this month.')
                bands = px.bar(counts, x='Stress level', y='Counties', color='Stress level', color_discrete_map=BAND_COLORS)
                bands.update_layout(height=260, showlegend=False, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(bands, width='stretch', key=f'hist_bands_{month}')
                st.caption('These levels group scores from 0–100 for easy reading; they are not official government drought alerts.')

                st.markdown('#### County-by-county scoreboard')
                st.caption('Sorted from highest stress at the top to healthiest at the bottom. Filter by region to focus on one part of Kenya.')
                region = st.selectbox('Filter table by region', ['All regions'] + sorted(df['region'].dropna().unique().tolist()), key='hist_region_filter')
                display = (df if region == 'All regions' else df[df['region'] == region]).copy()
                display['What it means'] = display['band'].map(lambda b: _BAND_SHORT_MEANING.get(b, b))
                st.dataframe(
                    display.sort_values('score', ascending=False).rename(
                        columns={'county': 'County', 'region': 'Region', 'score': 'Stress score / 100', 'band': 'Stress level'}
                    )[['County', 'Region', 'Stress score / 100', 'Stress level', 'What it means']],
                    hide_index=True,
                    width='stretch',
                )
                st.caption(f"Past records for {month} · Calculated using {data['model_used']}. Always confirm field conditions locally.")

                st.markdown('#### Compare counties side by side')
                st.caption('Pick up to 10 counties to compare their stress scores for this month — longer, darker bars mean drier conditions.')
                chosen = st.multiselect('Choose counties to compare', sorted(df['county'].tolist()), max_selections=10, placeholder='Select up to ten counties', key='hist_compare_counties')
                if chosen:
                    subset = df[df['county'].isin(chosen)].sort_values('score')
                    comparison = px.bar(
                        subset,
                        x='score',
                        y='county',
                        orientation='h',
                        color='score',
                        color_continuous_scale=['#aacb91', '#d8b77a', '#ac6547'],
                        range_color=(0, 100),
                        labels={'score': 'Stress score (0 = healthy, 100 = high stress)', 'county': 'County'},
                    )
                    comparison.update_layout(height=max(230, len(chosen) * 38 + 100), margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', showlegend=False)
                    st.plotly_chart(comparison, width='stretch', key=f'hist_compare_{month}_{"_".join(chosen)}')

                st.markdown('#### Deep dive into one county')
                st.caption('Select a county below to see its 12-month history, weather and plant greenness charts, and a plain-English breakdown of what drove its score.')
                trend_county = st.selectbox('Choose a county to inspect in detail', sorted(df['county'].tolist()), key='hist_trend_county')
                if trend_county:
                    detail = api(client.historical_detail, trend_county, month)
                    if detail:
                        m1, m2, m3 = st.columns(3)
                        m1.metric(f'{trend_county} score', f"{detail['score']} / 100")
                        m2.metric('Stress level', detail['band'])
                        m3.metric('Selected month', detail['period'])
                        band_explain = _BAND_PLAIN_MEANING.get(detail['band'], detail['band'])
                        st.caption(f"**What this means:** {trend_county} fell in the **{detail['band']}** band — {band_explain}.")
                        feats = detail.get('features') or {}
                        f1, f2, f3, f4 = st.columns(4)
                        rain_v = feats.get('rainfall_mm')
                        ndvi_v = feats.get('ndvi_lag1')
                        soil_v = feats.get('soil_moisture')
                        temp_v = feats.get('temp_mean_c')
                        f1.metric(
                            'Monthly rainfall',
                            f'{rain_v:.1f} mm' if isinstance(rain_v, (int, float)) else '—',
                            help='Total rain recorded in the county this month. More rain helps crops and pasture grow.',
                        )
                        f2.metric(
                            'Plant greenness (NDVI)',
                            f'{ndvi_v:.2f}' if isinstance(ndvi_v, (int, float)) else '—',
                            help='Satellite greenness from last month on a 0 to 1 scale (0 = bare dry land, 1 = thick green plants).',
                        )
                        f3.metric(
                            'Topsoil moisture',
                            f'{soil_v:.2f}' if isinstance(soil_v, (int, float)) else '—',
                            help='Water held in the top layer of soil (0 = bone dry, 0.45+ = very wet).',
                        )
                        f4.metric(
                            'Average temperature',
                            f'{temp_v:.1f} °C' if isinstance(temp_v, (int, float)) else '—',
                            help='Average air temperature for the month. Higher heat dries soil faster.',
                        )
                    trend = api(client.historical_trends, trend_county, month)
                    if trend:
                        series = pd.DataFrame(trend['observations'])
                        st.markdown(f'##### 12-month stress trend for {trend_county}')
                        line = px.line(
                            series,
                            x='period',
                            y='score',
                            markers=True,
                            labels={'period': 'Month', 'score': 'Stress score (0–100)'},
                        )
                        line.update_traces(line_color='#39744a')
                        line.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', yaxis_range=[0, 100])
                        st.plotly_chart(line, width='stretch', key=f'hist_trend_score_{trend_county}_{month}')
                        st.caption(f'Shows how {trend_county}’s stress score moved over the 12 months leading up to {month}. A rising line means conditions got drier; a falling line means recovery.')

                        st.markdown(f'##### Weather & plant health trends for {trend_county}')
                        rain_tab, vegetation_tab, moisture_tab = st.tabs(['🌧️ Rainfall', '🌿 Plant greenness (NDVI)', '💧 Soil moisture'])
                        tab_specs = [
                            (
                                rain_tab,
                                'rainfall_mm',
                                'Rainfall (mm)',
                                '#39744a',
                                'Total rain (in millimetres) recorded across the county each month. More rain helps refill soil moisture and grow crops and pasture.',
                            ),
                            (
                                vegetation_tab,
                                'ndvi_lag1',
                                'Plant greenness (NDVI, 0–1)',
                                '#78a159',
                                'Satellite greenness score (NDVI) from the previous month, ranging from 0 (bare dry ground) to 1 (thick green plants). Drops show vegetation drying out.',
                            ),
                            (
                                moisture_tab,
                                'soil_moisture',
                                'Topsoil moisture (0–1)',
                                '#4a8a9b',
                                'How much water is held in the top layer of soil (0 = bone dry, 0.45+ = very wet). Dry soil limits how much water crop roots can absorb.',
                            ),
                        ]
                        for tab, col, title, color, plain_desc in tab_specs:
                            with tab:
                                st.caption(plain_desc)
                                chart = px.line(series, x='period', y=col, markers=True, labels={'period': 'Month', col: title})
                                chart.update_traces(line_color=color)
                                chart.update_layout(height=250, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                                st.plotly_chart(chart, width='stretch', key=f'history_{col}_{trend_county}_{month}')
                    if detail:
                        st.markdown(f'#### Why did {trend_county} get this score?')
                        show_shap(detail.get('explanation'), f'historical_shap_{trend_county}_{month}')
                        st.caption('Want a written summary? Use Gria below to explain these numbers in plain language or download a shareable PDF report.')
                        include_gria_hist_save = st.checkbox(
                            'Include Gria’s plain-English explanation when saving to History',
                            value=False,
                            key='include_gria_hist_explorer',
                            help='Saves Gria’s written explanation alongside the score inside your 90-day private History and PDF download.',
                        )
                        col_ai, col_pdf, col_save = st.columns(3)
                        if col_ai.button('Ask Gria to analyze this county', key='hist_analyze_btn', width='stretch'):
                            with st.spinner(f'Asking Gria to analyze {trend_county} ({month})…'):
                                analyzed = api(client.analyze_history, trend_county, month)
                            if analyzed:
                                st.session_state.history_analysis = {'key': (trend_county, month), 'analysis': analyzed['analysis']}
                        if col_pdf.button('Prepare county PDF with Gria', key='hist_pdf_btn', width='stretch'):
                            with st.spinner(f'Generating Gria analysis & county PDF for {trend_county}…'):
                                report = api(client.historical_report, trend_county, month)
                            if report:
                                st.session_state.historical_pdf, snapshot = report
                                st.session_state.historical_snapshot = snapshot
                                st.session_state.historical_pdf_key = (trend_county, month)
                                st.session_state.setdefault('saved_reports', []).append({**snapshot, 'county': trend_county, 'period': month})
                        if col_save.button('Save this county assessment to history', key='hist_save_btn', width='stretch'):
                            history_key, created_now = _ensure_history_key()
                            if history_key:
                                spin = 'Generating Gria analysis and saving to history…' if include_gria_hist_save else 'Saving county assessment to private history…'
                                with st.spinner(spin):
                                    saved_resp = api(
                                        client.save_historical_history,
                                        history_key,
                                        trend_county,
                                        month,
                                        include_gria=include_gria_hist_save,
                                    )
                                if saved_resp:
                                    st.session_state.hist_explorer_saved_notice = {
                                        'key': (trend_county, month),
                                        'id': saved_resp['id'],
                                        'created_now': created_now,
                                        'history_key': history_key,
                                        'has_analysis': bool(saved_resp.get('has_analysis')),
                                    }

                        hist_notice = st.session_state.get('hist_explorer_saved_notice')
                        if hist_notice and hist_notice['key'] == (trend_county, month):
                            extra = ' (including Gria analysis)' if hist_notice.get('has_analysis') else ''
                            st.success(f"Historical assessment for **{trend_county} ({month})** saved to private history{extra} for up to 90 days. View it in **History**.")
                            if hist_notice.get('created_now'):
                                st.caption('A new private history key was created automatically — copy or download it safely:')
                                st.code(hist_notice['history_key'])
                                st.download_button(
                                    'Download my private history key',
                                    hist_notice['history_key'],
                                    file_name='agrishield-private-history-key.txt',
                                    mime='text/plain',
                                    key='download_hist_explorer_key',
                                )

                        analysis = st.session_state.get('history_analysis')
                        if analysis and analysis['key'] == (trend_county, month):
                            show_analysis(analysis['analysis'])

                        if st.session_state.get('historical_pdf_key') == (trend_county, month):
                            st.success(f"County PDF report for **{trend_county} ({month})** is ready.")
                            pdf_a, pdf_b = st.columns(2)
                            pdf_a.download_button(
                                'Download county PDF',
                                st.session_state.historical_pdf,
                                file_name=_pdf_filename('county', trend_county, month),
                                mime='application/pdf',
                                key=f'download_county_pdf_{trend_county}_{month}',
                            )
                            if pdf_b.button('Delete county report', key=f'delete_county_pdf_{trend_county}_{month}'):
                                snap = st.session_state.get('historical_snapshot')
                                if snap and api(client.delete_report, snap):
                                    st.session_state.historical_pdf_key = None
                                    st.session_state.saved_reports = [
                                        item for item in st.session_state.get('saved_reports', []) if item['id'] != snap['id']
                                    ]
                                    st.success('Saved county report deleted. Any PDF already downloaded stays on your device.')

                        with st.expander(f'What each factor means for {trend_county} ({month}) — full plain-English guide', expanded=True):
                            st.caption('Simple, plain-English explanation of every measurement the model used for this county and month.')
                            plain_rows = []
                            for feat_key, raw_val in detail['features'].items():
                                nice_name, fmt_fn, plain_desc = _feature_plain_info(feat_key)
                                try:
                                    formatted_val = fmt_fn(float(raw_val))
                                except (TypeError, ValueError):
                                    formatted_val = str(raw_val)
                                plain_rows.append({
                                    'Factor': nice_name,
                                    'Recorded value': formatted_val,
                                    'What it measures (plain English)': plain_desc,
                                })
                            st.dataframe(pd.DataFrame(plain_rows), hide_index=True, width='stretch')
                    if trend:
                        with st.expander(f'See 12-month weather & greenness numbers for {trend_county}'):
                            st.caption('Month-by-month table of the stress score, rainfall, satellite plant greenness (NDVI), and topsoil moisture.')
                            st.dataframe(
                                series.rename(
                                    columns={
                                        'period': 'Month',
                                        'score': 'Stress score (0–100)',
                                        'rainfall_mm': 'Rainfall (mm)',
                                        'ndvi_lag1': 'Plant greenness (NDVI, 0–1)',
                                        'soil_moisture': 'Topsoil moisture (0–1)',
                                    }
                                ),
                                hide_index=True,
                                width='stretch',
                            )

elif page == 'History':
    page_heading('SAVED ASSESSMENTS', 'Your private history', 'Return to assessments and Gria conversations you chose to save, and download their original results.')
    st.info('History is opt-in and kept for up to 90 days. Anyone with your private key can access and delete your history. Save the key securely: it cannot be recovered if lost.')
    if st.button('Create a new private history key'):
        created = api(client.new_history_key)
        if created:
            st.session_state.history_key = created['key']
            st.session_state.history_key_created = True
            st.session_state.history_pdf_id = None
    if st.session_state.get('history_key'):
        with st.expander(
            'Your active private history key (save this safely)',
            expanded=bool(st.session_state.get('history_key_created')),
        ):
            st.code(st.session_state.history_key)
            st.download_button(
                'Download my private history key',
                st.session_state.history_key,
                file_name='agrishield-private-history-key.txt',
                mime='text/plain',
                key='download_history_page_key',
            )
            st.caption('Store this key somewhere safe. Treat it like a password.')
    with st.form('history_key_form'):
        entered_key = st.text_input('Enter an existing private history key', type='password')
        open_history = st.form_submit_button('Open history')
    if open_history:
        cleaned_key = (entered_key or '').strip()
        if not cleaned_key:
            st.error('Enter your private history key.')
        else:
            verified = api(client.history, cleaned_key)
            if verified is not None:
                st.session_state.history_key = cleaned_key
                st.session_state.history_key_created = False
                st.session_state.history_pdf_id = None
                st.success('Private history unlocked.')
    if st.session_state.get('history_key'):
        if st.button('Lock history on this device'):
            st.session_state.history_key = None
            st.session_state.history_key_created = False
            st.session_state.history_pdf_id = None
            st.rerun()
        history = api(client.history, st.session_state.history_key)
        if history is not None:
            records = history['records']
            chats_resp = api(client.list_gria_chats, st.session_state.history_key)
            chats = (chats_resp or {}).get('conversations', [])
            assess_tab, chats_tab = st.tabs([
                f"Saved assessments ({len(records)})",
                f"Saved Gria conversations ({len(chats)})",
            ])
            with assess_tab:
                if not records:
                    st.info('No saved assessments yet. Click **Save assessment to history** on any New assessment or Historical explorer result.')
                else:
                    st.caption('Showing up to the latest 500 saved assessments; expired records cannot be accessed.')
                    summary_rows = [
                        {
                            'County': r['county'],
                            'Period': r['period'],
                            'Score / 100': r['score'],
                            'Score band': r['band'],
                            'Gria': 'Yes' if r.get('has_analysis') else 'No',
                            'Saved (UTC)': r['created_at'].replace('T', ' ')[:19],
                        }
                        for r in records
                    ]
                    st.dataframe(pd.DataFrame(summary_rows), hide_index=True, width='stretch')
                    choices = {
                        r['id']: f"{r['county']} · {r['period']} · {r['score']}/100 ({r['band']}) · saved {r['created_at'][:10]}"
                        for r in records
                    }
                    selected_record = st.selectbox(
                        'Select a saved assessment',
                        list(choices),
                        format_func=lambda ident: choices[ident],
                    )
                    saved = api(client.history_record, st.session_state.history_key, selected_record)
                    if saved:
                        c1, c2, c3 = st.columns(3)
                        c1.metric('Saved score', f"{saved['score']}/100", help='The original saved result, not a new calculation.')
                        c2.metric('Score band', saved['band'])
                        c3.metric('Observation period', saved['period'])
                        st.caption(f"{saved['county_name']} County · {saved['period']} · {saved.get('data_source', '')}")
                        if saved.get('report_analysis'):
                            show_analysis(saved['report_analysis'])
                        show_shap(saved.get('explanation'), f'saved_history_shap_{selected_record}')
                        if saved.get('measurements'):
                            with st.expander('Saved raw measurements'):
                                st.dataframe(
                                    pd.DataFrame([{'Measurement': k, 'Value': v} for k, v in saved['measurements'].items()]),
                                    hide_index=True,
                                    width='stretch',
                                )
                        with st.expander('Saved model inputs and details'):
                            st.dataframe(pd.DataFrame([{'Input': k, 'Value': v} for k, v in saved['features'].items()]), hide_index=True, width='stretch')
                            st.caption(f"Model {saved['model_used']} · SHA-256 {saved.get('model_sha256', 'unavailable')}")
                        act_a, act_b = st.columns(2)
                        if act_a.button('Prepare saved PDF', key=f'prepare_hist_pdf_{selected_record}'):
                            with st.spinner('Building PDF from saved snapshot…'):
                                pdf = api(client.history_pdf, st.session_state.history_key, selected_record)
                            if pdf:
                                st.session_state.history_pdf = pdf
                                st.session_state.history_pdf_id = selected_record
                        if act_b.button('Delete this saved assessment', key=f'delete_hist_{selected_record}'):
                            if api(client.delete_history, st.session_state.history_key, selected_record):
                                st.session_state.history_pdf_id = None
                                st.rerun()
                        if st.session_state.get('history_pdf_id') == selected_record:
                            st.download_button(
                                'Download saved PDF',
                                st.session_state.history_pdf,
                                file_name=_pdf_filename('history', saved['county_name'], saved['period']),
                                mime='application/pdf',
                                key=f'download_hist_pdf_{selected_record}',
                            )
            with chats_tab:
                if not chats:
                    st.info('No saved Gria conversations yet. Use **Save to private history** in Ask Gria to archive a conversation.')
                else:
                    chat_choices = {
                        c['id']: (
                            (
                                f"{c['county_name']} · {c['month']}"
                                if c.get('county_name') and c.get('month')
                                else "General agriculture"
                            )
                            + f" · {c.get('message_count', 0)} messages · saved {str(c.get('created_at', ''))[:10]}"
                        )
                        for c in chats
                    }
                    selected_chat = st.selectbox(
                        'Select a saved conversation',
                        list(chat_choices),
                        format_func=lambda ident: chat_choices[ident],
                    )
                    loaded_chat = api(client.get_gria_chat, st.session_state.history_key, selected_chat)
                    if loaded_chat:
                        chat_county = loaded_chat.get('county_name')
                        chat_month = loaded_chat.get('month')
                        chat_saved = loaded_chat.get('saved_at') or loaded_chat.get('created_at') or ''
                        ctx_caption = (
                            f"{chat_county} County · {chat_month}"
                            if chat_county and chat_month
                            else "General agriculture (no county evidence attached)"
                        )
                        st.caption(f"{ctx_caption} · saved {chat_saved}")
                        for msg in loaded_chat.get('messages', []):
                            speaker = 'You' if msg.get('role') == 'user' else 'Gria'
                            st.markdown(f"**{speaker}:** {msg.get('content', '')}")

else:
    _GRIA_MARK_SVG = (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        '<path d="M5 19C5 11 11 5 19 5C19 13 13 19 5 19Z" fill="#2b6842"/>'
        '<path d="M5 19L14 10" stroke="#edf4e9" stroke-width="1.8" stroke-linecap="round"/>'
        '</svg>'
    )
    _GRIA_HERO_SVG = (
        '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" aria-hidden="true">'
        '<path d="M5 19C5 11 11 5 19 5C19 13 13 19 5 19Z" fill="#b8dc9c"/>'
        '<path d="M5 19L14 10" stroke="#173e2c" stroke-width="1.9" stroke-linecap="round"/>'
        '</svg>'
    )

    st.markdown("""
    <style>
    /* Full-viewport Gria Chat Studio (edge-to-edge top-to-bottom layout) */
    section.main > div.block-container,
    [data-testid="stMainBlockContainer"] {
        padding-top: 0.45rem !important;
        padding-bottom: 0.55rem !important;
        padding-left: 1.55rem !important;
        padding-right: 1.55rem !important;
        max-width: 100% !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 2.25rem !important;
    }
    .gria-topbar {
        display: flex; align-items: center; justify-content: space-between;
        gap: 14px; flex-wrap: wrap;
        padding: 0 2px 9px; margin-bottom: 10px;
        border-bottom: 1px solid #dfeae0;
    }
    .gria-topbar-left {
        display: flex; align-items: baseline; gap: 12px; flex-wrap: wrap;
    }
    .gria-topbar-kicker {
        font-size: 0.67rem; font-weight: 700; letter-spacing: 0.15em;
        text-transform: uppercase; color: #628168;
    }
    .gria-topbar-title {
        font-family: 'DM Serif Display', serif; font-size: 1.7rem;
        line-height: 1.05; color: #173e2c; margin: 0; letter-spacing: -0.02em;
    }
    .gria-topbar-sub {
        color: #5f7464; font-size: 0.85rem; margin: 0;
    }
    .gria-status-group {
        display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap;
    }
    .gria-status-pill {
        display: inline-flex; align-items: center; gap: 6px;
        padding: 5px 11px; border-radius: 999px; font-size: 0.75rem; font-weight: 600;
        border: 1px solid #d7e5d2; background: #ffffff; color: #245335;
        white-space: nowrap;
    }
    .gria-status-pill.summary {
        background: #f3f5f1; border-color: #dde3da; color: #536457;
    }
    .gria-status-pill.scope {
        background: #eef6e9; border-color: #c8dfc0; color: #1a4b2e;
    }
    .gria-status-dot {
        width: 7px; height: 7px; border-radius: 50%; background: #2f7a49; display: inline-block;
    }
    .gria-status-pill.summary .gria-status-dot { background: #8a9b8d; }

    /* Override Streamlit 1.67 flex: 1 (flex-basis: 0%) on stVerticalBlock containers so calc(100dvh) takes full effect */
    [data-testid="stColumn"] > [data-testid="stVerticalBlock"]:has([class*="st-key-gria_chat_shell"]),
    [data-testid="stColumn"] > [data-testid="stVerticalBlock"]:has([class*="st-key-gria_side_rail"]) {
        flex: 0 0 auto !important;
        height: auto !important;
    }
    [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_chat_shell"]),
    [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_side_rail"]) {
        flex: 0 0 auto !important;
        height: calc(100vh - 128px) !important;
        height: calc(100dvh - 128px) !important;
        min-height: 480px !important;
    }

    /* Left Main Pane: Full-height Chat Studio Shell */
    [class*="st-key-gria_chat_shell"] {
        background: #ffffff !important;
        border: 1px solid #dce6d8 !important;
        border-radius: 18px !important;
        padding: 0 !important;
        box-shadow: 0 6px 24px rgba(23, 62, 44, 0.045) !important;
        flex: 0 0 auto !important;
        flex-basis: auto !important;
        height: calc(100vh - 128px) !important;
        height: calc(100dvh - 128px) !important;
        min-height: 480px !important;
        overflow: hidden !important;
        display: flex !important;
        flex-direction: column !important;
        gap: 0 !important;
    }
    [class*="st-key-gria_chat_shell"] > [data-testid="stElementContainer"] {
        flex: 0 0 auto !important;
    }
    [class*="st-key-gria_chat_shell"] > [data-testid="stLayoutWrapper"]:has([class*="st-key-gria_thread"]),
    [class*="st-key-gria_chat_shell"] > [class*="st-key-gria_thread"] {
        flex: 1 1 0 !important;
        min-height: 0 !important;
        height: auto !important;
        overflow: hidden !important;
        display: flex !important;
        flex-direction: column !important;
    }
    .gria-shell-head {
        display: flex; align-items: center; justify-content: space-between;
        gap: 10px; padding: 12px 20px;
        background: #f8fbf6; border-bottom: 1px solid #e6efe3;
    }
    .gria-shell-head-left {
        display: inline-flex; align-items: center; gap: 9px;
        font-size: 0.86rem; font-weight: 600; color: #173e2c;
    }
    .gria-shell-head-meta {
        display: inline-flex; align-items: center; gap: 7px;
        font-size: 0.76rem; color: #5c7261; font-weight: 500;
    }
    .gria-shell-pill {
        padding: 2px 9px; border-radius: 999px; font-size: 0.72rem; font-weight: 600;
        background: #e9f3e4; color: #215435;
    }
    .gria-shell-pill.muted {
        background: #eff3ee; color: #586c5d;
    }

    /* Middle Scrollable Thread Area — stretches dynamically to fill all remaining vertical space */
    [class*="st-key-gria_thread"] {
        flex: 1 1 0 !important;
        min-height: 0 !important;
        height: 100% !important;
        overflow-y: auto !important;
        display: flex !important;
        flex-direction: column !important;
        padding: 22px 26px 16px !important;
        scrollbar-width: thin;
        scrollbar-color: #c8dbc2 transparent;
    }
    [class*="st-key-gria_thread"] > [data-testid="stLayoutWrapper"]:has([class*="st-key-gria_empty_wrap"]),
    [class*="st-key-gria_thread"] > [class*="st-key-gria_empty_wrap"] {
        flex: 0 0 auto !important;
        height: auto !important;
        margin-top: auto !important;
        margin-bottom: auto !important;
    }
    [class*="st-key-gria_empty_wrap"] {
        flex: 0 0 auto !important;
        height: auto !important;
        max-width: 820px !important;
        margin-left: auto !important;
        margin-right: auto !important;
        width: 100% !important;
    }
    [class*="st-key-gria_empty_wrap"] [data-testid="stHorizontalBlock"] {
        flex: 0 0 auto !important;
        height: auto !important;
    }

    /* Pinned Bottom Composer Dock */
    [class*="st-key-gria_chat_shell"] > [data-testid="stLayoutWrapper"]:has([class*="st-key-gria_composer_dock"]),
    [class*="st-key-gria_chat_shell"] > [class*="st-key-gria_composer_dock"] {
        flex: 0 0 auto !important;
        height: auto !important;
        margin-top: auto !important;
    }
    [class*="st-key-gria_composer_dock"] {
        flex: 0 0 auto !important;
        height: auto !important;
        background: #fafcf8 !important;
        border-top: 1px solid #e6efe3 !important;
        padding: 12px 20px 12px !important;
        gap: 0.4rem !important;
    }
    .gria-composer-hint {
        font-size: 0.74rem; color: #6c8070; text-align: center;
        margin: 3px 0 0; line-height: 1.35;
    }

    /* Empty-state welcome hero (well-proportioned inside full-height shell) */
    .gria-welcome {
        background: linear-gradient(180deg, #fafcf9 0%, #f3f8f0 100%);
        border: 1px solid #e1ebe0; border-radius: 18px;
        padding: 36px 34px 30px; text-align: center;
        margin: 0 auto 22px; max-width: 720px;
    }
    .gria-welcome-emblem {
        width: 54px; height: 54px; border-radius: 16px;
        background: #173e2c; margin: 0 auto 14px;
        display: flex; align-items: center; justify-content: center;
        box-shadow: 0 8px 20px rgba(23, 62, 44, 0.16);
    }
    .gria-welcome h3 {
        font-family: 'DM Serif Display', serif; font-size: 1.68rem;
        color: #173e2c; margin: 0 0 8px; font-weight: 400; letter-spacing: -0.015em;
    }
    .gria-welcome p {
        color: #5a7060; font-size: 0.94rem; line-height: 1.56;
        max-width: 560px; margin: 0 auto;
    }
    .gria-starter-label {
        font-size: 0.7rem; font-weight: 700; letter-spacing: 0.14em;
        text-transform: uppercase; color: #67836d;
        margin: 6px 0 12px; text-align: center;
    }

    /* Starter prompt cards */
    [class*="st-key-gria_chip_"] button {
        background: #ffffff !important;
        border: 1px solid #dae6d6 !important;
        border-radius: 13px !important;
        color: #1c3f2b !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 15px 18px !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        line-height: 1.4 !important;
        min-height: 62px !important;
        box-shadow: 0 1px 4px rgba(23, 62, 44, 0.025) !important;
        transition: border-color 0.15s ease, background 0.15s ease, transform 0.15s ease !important;
    }
    [class*="st-key-gria_chip_"] button:hover {
        border-color: #2b6842 !important;
        background: #f4faf1 !important;
        color: #143624 !important;
        transform: translateY(-1px);
    }

    /* Keep chat turn containers and live slot at natural content height inside flex thread */
    [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_msg_user_"]),
    [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_msg_ai_"]),
    [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_live_slot"]),
    [class*="st-key-gria_live_slot"] {
        flex: 0 0 auto !important;
        height: auto !important;
    }

    /* User message bubble — soft botanical sage, right-aligned */
    [class*="st-key-gria_msg_user_"] {
        flex: 0 0 auto !important;
        height: auto !important;
        background: #eaf3e4 !important;
        border: 1px solid #d1e3c8 !important;
        border-radius: 16px 16px 4px 16px !important;
        padding: 13px 17px !important;
        max-width: 78% !important;
        margin-left: auto !important;
        margin-bottom: 10px !important;
        box-shadow: 0 1px 4px rgba(23, 62, 44, 0.03) !important;
    }
    [class*="st-key-gria_msg_user_"] [data-testid="stMarkdownContainer"] p {
        color: #173e2c; font-size: 0.93rem; line-height: 1.54; margin-bottom: 0.35rem;
    }
    [class*="st-key-gria_msg_user_"] [data-testid="stMarkdownContainer"] p:last-child {
        margin-bottom: 0;
    }

    /* Assistant message card — clean editorial surface */
    [class*="st-key-gria_msg_ai_"] {
        flex: 0 0 auto !important;
        height: auto !important;
        background: #fbfdf9 !important;
        border: 1px solid #e1eae0 !important;
        border-radius: 15px !important;
        padding: 16px 20px !important;
        margin-bottom: 12px !important;
        box-shadow: 0 2px 10px rgba(23, 62, 44, 0.03) !important;
    }
    [class*="st-key-gria_msg_ai_"] [data-testid="stMarkdownContainer"] p {
        color: #223b2c; font-size: 0.93rem; line-height: 1.62; margin-bottom: 0.6rem;
    }
    [class*="st-key-gria_msg_ai_"] [data-testid="stMarkdownContainer"] p:last-child {
        margin-bottom: 0;
    }
    [class*="st-key-gria_msg_ai_"] [data-testid="stMarkdownContainer"] ul,
    [class*="st-key-gria_msg_ai_"] [data-testid="stMarkdownContainer"] ol {
        color: #223b2c; font-size: 0.93rem; line-height: 1.58;
        margin-top: 0.25rem; margin-bottom: 0.6rem; padding-left: 1.35rem;
    }
    [class*="st-key-gria_msg_ai_"] [data-testid="stMarkdownContainer"] strong {
        color: #143624;
    }

    .gria-turn-head {
        display: flex; align-items: center; justify-content: space-between;
        gap: 10px; padding-bottom: 8px; margin-bottom: 10px;
        border-bottom: 1px solid #edf3eb;
    }
    .gria-turn-id {
        display: inline-flex; align-items: center; gap: 8px;
        font-size: 0.84rem; font-weight: 600; color: #173e2c;
    }
    .gria-turn-badge {
        display: inline-flex; align-items: center; justify-content: center;
        width: 24px; height: 24px; border-radius: 7px;
        background: #edf4e9; border: 1px solid #d6e6cf;
    }
    .gria-mode-tag {
        font-size: 0.7rem; font-weight: 600; letter-spacing: 0.03em;
        padding: 2px 8px; border-radius: 999px;
        background: #eaf4e6; color: #245a38;
    }
    .gria-mode-tag.summary { background: #f1f3ef; color: #5c6c60; }
    .gria-mode-tag.guardrail { background: #fdf3dc; color: #8c5c0e; }
    .gria-turn-ctx { font-size: 0.74rem; color: #6c8070; font-weight: 500; }
    .gria-user-meta {
        font-size: 0.72rem; font-weight: 600; color: #54725b;
        letter-spacing: 0.02em; margin-bottom: 4px;
    }
    .gria-turn-foot {
        margin-top: 10px; padding-top: 8px; border-top: 1px solid #eef3ec;
        font-size: 0.74rem; color: #6e8172;
    }
    .gria-ctx-switch {
        text-align: center; font-size: 0.77rem; color: #5b7261;
        background: #edf4e9; border: 1px dashed #c8dcc1;
        border-radius: 999px; padding: 4px 13px; margin: 4px auto 10px;
        width: fit-content;
    }

    /* Right-hand Organized Side Rail — matches Chat Shell full viewport height top-to-bottom */
    [class*="st-key-gria_side_rail"] {
        background: #ffffff !important;
        border: 1px solid #dce6d8 !important;
        border-radius: 18px !important;
        padding: 18px 18px 16px !important;
        box-shadow: 0 6px 24px rgba(23, 62, 44, 0.045) !important;
        flex: 0 0 auto !important;
        flex-basis: auto !important;
        height: calc(100vh - 128px) !important;
        height: calc(100dvh - 128px) !important;
        min-height: 480px !important;
        overflow-y: auto !important;
        display: flex !important;
        flex-direction: column !important;
        gap: 0.75rem !important;
        scrollbar-width: thin;
        scrollbar-color: #c8dbc2 transparent;
    }
    [class*="st-key-gria_side_rail"] > [data-testid="stLayoutWrapper"],
    [class*="st-key-gria_side_rail"] > [data-testid="stElementContainer"],
    [class*="st-key-gria_side_rail"] [data-testid="stHorizontalBlock"] {
        flex: 0 0 auto !important;
        height: auto !important;
    }
    [class*="st-key-gria_side_rail"] > [data-testid="stElementContainer"]:has(.gria-fineprint),
    [class*="st-key-gria_side_rail"] > [data-testid="stLayoutWrapper"]:has(.gria-fineprint) {
        margin-top: auto !important;
        padding-top: 12px;
    }
    .gria-rail-section {
        font-size: 0.69rem; font-weight: 700; letter-spacing: 0.14em;
        text-transform: uppercase; color: #628168; margin: 2px 0 8px;
        padding-bottom: 4px;
        display: flex; align-items: center; justify-content: space-between;
    }
    .gria-rail-div {
        border: 0; border-top: 1px solid #e8f0e5; margin: 8px 0 6px;
    }
    .gria-evidence-off-note {
        background: #f7faf5; border: 1px solid #e1ece0; border-radius: 12px;
        padding: 13px 14px; font-size: 0.8rem; line-height: 1.5; color: #48634f;
    }
    .gria-topic-grid {
        display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px;
    }
    .gria-topic-chip {
        background: #ffffff; border: 1px solid #d7e5d2; border-radius: 999px;
        padding: 4px 10px; font-size: 0.72rem; font-weight: 600; color: #245335;
    }
    .gria-score-box {
        background: #f7faf5; border: 1px solid #e3ece0; border-radius: 12px;
        padding: 13px 14px; margin-top: 4px;
    }
    .gria-score-top {
        display: flex; align-items: baseline; justify-content: space-between; gap: 8px;
    }
    .gria-score-num {
        font-family: 'DM Serif Display', serif; font-size: 1.85rem;
        line-height: 1; color: #173e2c;
    }
    .gria-score-denom { font-size: 0.84rem; color: #6b7f70; font-family: 'DM Sans', sans-serif; }
    .gria-band-pill {
        font-size: 0.73rem; font-weight: 700; padding: 3px 10px;
        border-radius: 999px; color: #ffffff; letter-spacing: 0.02em;
    }
    .gria-score-bar-track {
        height: 5px; border-radius: 999px; background: #e4ece0;
        overflow: hidden; margin: 9px 0 11px;
    }
    .gria-score-bar-fill { height: 100%; border-radius: 999px; }
    .gria-stat-grid {
        display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px;
    }
    .gria-stat-item {
        background: #ffffff; border: 1px solid #e7efe4; border-radius: 8px;
        padding: 7px 8px;
    }
    .gria-stat-label { font-size: 0.66rem; color: #6c8070; display: block; margin-bottom: 2px; }
    .gria-stat-val { font-size: 0.82rem; font-weight: 700; color: #1a3f2b; }
    .gria-drivers-list { margin-top: 10px; padding-top: 9px; border-top: 1px solid #e7efe4; }
    .gria-driver-row {
        display: flex; align-items: center; justify-content: space-between;
        gap: 8px; font-size: 0.77rem; padding: 3px 0; color: #2b4435;
    }
    .gria-driver-val { font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap; }
    .gria-driver-up { color: #a95339; }
    .gria-driver-down { color: #2f6d46; }
    .gria-fineprint {
        background: #f2f7ef; border: 1px solid #dce8d7; border-radius: 12px;
        padding: 12px 14px; font-size: 0.77rem; line-height: 1.5; color: #4c6753;
    }

    /* Composer polish */
    [data-testid="stChatInput"] {
        background: transparent !important;
        padding-top: 0 !important;
        padding-bottom: 0 !important;
    }
    [data-testid="stChatInput"] > div {
        background: #ffffff !important;
        border: 1.5px solid #cde0c7 !important;
        border-radius: 13px !important;
        box-shadow: 0 2px 10px rgba(23, 62, 44, 0.05) !important;
    }
    [data-testid="stChatInput"] > div:focus-within {
        border-color: #2b6842 !important;
        box-shadow: 0 3px 14px rgba(43, 104, 66, 0.14) !important;
    }
    [data-testid="stChatInputSubmitButton"] {
        background: #2b6842 !important; color: #ffffff !important; border-radius: 9px !important;
    }
    @media (max-width: 960px) {
        [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_chat_shell"]),
        [data-testid="stLayoutWrapper"]:has(> [class*="st-key-gria_side_rail"]),
        [class*="st-key-gria_chat_shell"],
        [class*="st-key-gria_side_rail"] {
            height: auto !important;
            min-height: 0 !important;
        }
        [class*="st-key-gria_chat_shell"] > [data-testid="stLayoutWrapper"]:has([class*="st-key-gria_thread"]),
        [class*="st-key-gria_chat_shell"] > [class*="st-key-gria_thread"] {
            flex: none !important;
        }
        [class*="st-key-gria_thread"] {
            height: 440px !important;
            min-height: 300px !important;
        }
        [class*="st-key-gria_msg_user_"] { max-width: 92% !important; }
    }
    </style>
    """, unsafe_allow_html=True)

    counties, months = api(client.counties), api(client.historical_months)
    if counties is not None and months is not None:
        sorted_months = sorted(months, reverse=True) if months else []
        has_historical = bool(counties and sorted_months)

        if "gria_messages" not in st.session_state:
            st.session_state.gria_messages = []
        if "gria_pending_use_evidence" in st.session_state:
            st.session_state.gria_use_evidence = bool(st.session_state.pop("gria_pending_use_evidence")) and has_historical
        elif "gria_use_evidence" not in st.session_state:
            st.session_state.gria_use_evidence = False
        elif not has_historical:
            st.session_state.gria_use_evidence = False
        if has_historical:
            if "gria_county" not in st.session_state or st.session_state.gria_county not in counties:
                st.session_state.gria_county = counties[0]
            if "gria_month" not in st.session_state or st.session_state.gria_month not in sorted_months:
                st.session_state.gria_month = sorted_months[0]

        is_ai_live = bool(health and health.get('gria_available'))
        status_label = 'AI ready' if is_ai_live else 'Local summary mode'
        status_cls = '' if is_ai_live else ' summary'

        st.markdown(f"""
        <div class="gria-topbar">
            <div class="gria-topbar-left">
                <div>
                    <div class="gria-topbar-kicker">03 / GRIA ASSISTANT</div>
                    <div class="gria-topbar-title">Ask Gria</div>
                </div>
                <p class="gria-topbar-sub">Free agricultural AI workspace — crops, livestock, soils, climate &amp; optional county evidence.</p>
            </div>
            <div class="gria-status-group">
                <div class="gria-status-pill scope">🌾 Agriculture-only</div>
                <div class="gria-status-pill{status_cls}">
                    <span class="gria-status-dot"></span>{html.escape(status_label)}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        col_chat, col_ctx = st.columns([2.35, 1.0], gap="medium")

        active_county = None
        active_month = None

        # --- Right Inspector: Unified Full-Height Organized Side Rail ---
        with col_ctx:
            with st.container(key="gria_side_rail", border=True):
                st.markdown(
                    '<div class="gria-rail-section"><span>01 · Active evidence</span><span>Optional</span></div>',
                    unsafe_allow_html=True,
                )
                attach_evidence = st.toggle(
                    "Attach county evidence",
                    key="gria_use_evidence",
                    disabled=not has_historical,
                    help="Optional: ground Gria in a specific county-month score and SHAP drivers. Leave off to chat freely about any agricultural topic.",
                )

                if attach_evidence and has_historical:
                    sel_a, sel_b = st.columns(2, gap="small")
                    with sel_a:
                        county = st.selectbox(
                            'County',
                            counties,
                            index=counties.index(st.session_state.gria_county),
                            key="gria_county_sel",
                        )
                    with sel_b:
                        month = st.selectbox(
                            'Month',
                            sorted_months,
                            index=sorted_months.index(st.session_state.gria_month),
                            key="gria_month_sel",
                        )

                    st.session_state.gria_county, st.session_state.gria_month = county, month
                    active_county, active_month = county, month

                    # Cache the active county-month evidence in session_state so switching stays snappy.
                    detail_cache = st.session_state.setdefault("gria_detail_cache", {})
                    detail_key = (county, month)
                    if detail_key not in detail_cache:
                        fetched_detail = api(client.historical_detail, county, month)
                        if fetched_detail:
                            detail_cache[detail_key] = fetched_detail
                    detail = detail_cache.get(detail_key)

                    if detail:
                        score_val = int(detail.get("score", 0))
                        band_val = str(detail.get("band", "Lower"))
                        band_hex = BAND_COLORS.get(band_val, "#438059")
                        feats = detail.get("features") or {}
                        rain_v = feats.get("rainfall_mm")
                        ndvi_v = feats.get("ndvi_lag1")
                        soil_v = feats.get("soil_moisture")

                        drivers_html = ""
                        exp = detail.get("explanation") or {}
                        top_vals = [
                            v for v in (exp.get("values") or [])
                            if v.get("feature") not in ("month_sin", "month_cos")
                        ][:2]
                        if top_vals:
                            rows_html = []
                            for item in top_vals:
                                contrib = float(item.get("contribution", 0.0))
                                cls = "gria-driver-up" if contrib >= 0 else "gria-driver-down"
                                arrow = "▲" if contrib >= 0 else "▼"
                                short_lbl = html.escape(str(item.get("label", item.get("feature", ""))))
                                rows_html.append(
                                    f'<div class="gria-driver-row">'
                                    f'<span>{short_lbl}</span>'
                                    f'<span class="gria-driver-val {cls}">{arrow} {contrib:+.2f}</span>'
                                    f'</div>'
                                )
                            drivers_html = (
                                '<div class="gria-drivers-list">'
                                '<div class="gria-stat-label" style="margin-bottom:3px;">Top SHAP drivers</div>'
                                + "".join(rows_html)
                                + '</div>'
                            )

                        rain_txt = f"{rain_v:.0f} mm" if isinstance(rain_v, (int, float)) else "—"
                        ndvi_txt = f"{ndvi_v:.2f}" if isinstance(ndvi_v, (int, float)) else "—"
                        soil_txt = f"{soil_v:.2f}" if isinstance(soil_v, (int, float)) else "—"

                        st.markdown(f"""
                        <div class="gria-score-box">
                            <div class="gria-score-top">
                                <div>
                                    <span class="gria-score-num">{score_val}</span>
                                    <span class="gria-score-denom"> / 100</span>
                                </div>
                                <span class="gria-band-pill" style="background:{html.escape(band_hex)};">{html.escape(band_val)}</span>
                            </div>
                            <div class="gria-score-bar-track">
                                <div class="gria-score-bar-fill" style="width:{max(4, min(100, score_val))}%;background:{html.escape(band_hex)};"></div>
                            </div>
                            <div class="gria-stat-grid">
                                <div class="gria-stat-item"><span class="gria-stat-label">Rainfall</span><span class="gria-stat-val">{html.escape(rain_txt)}</span></div>
                                <div class="gria-stat-item"><span class="gria-stat-label">Prev NDVI</span><span class="gria-stat-val">{html.escape(ndvi_txt)}</span></div>
                                <div class="gria-stat-item"><span class="gria-stat-label">Soil moist.</span><span class="gria-stat-val">{html.escape(soil_txt)}</span></div>
                            </div>
                            {drivers_html}
                        </div>
                        """, unsafe_allow_html=True)
                elif not has_historical:
                    st.markdown(
                        '<div class="gria-evidence-off-note">'
                        '<strong>Independent mode.</strong> Historical county data is unavailable, '
                        'but you can still chat freely with Gria on any agricultural topic.'
                        '</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div class="gria-evidence-off-note">'
                        '<strong>Independent mode active.</strong> Ask anything in agriculture — toggle on above anytime to attach a county score &amp; SHAP drivers.'
                        '<div class="gria-topic-grid">'
                        '<span class="gria-topic-chip">🌱 Crops</span>'
                        '<span class="gria-topic-chip">🐄 Livestock</span>'
                        '<span class="gria-topic-chip">💧 Soil &amp; Water</span>'
                        '<span class="gria-topic-chip">🐛 Pests &amp; IPM</span>'
                        '<span class="gria-topic-chip">🌦️ Climate</span>'
                        '<span class="gria-topic-chip">🛰️ NDVI</span>'
                        '</div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                st.markdown('<hr class="gria-rail-div">', unsafe_allow_html=True)
                st.markdown(
                    '<div class="gria-rail-section"><span>02 · Reference document</span><span>Optional</span></div>',
                    unsafe_allow_html=True,
                )
                doc_loaded = st.session_state.get('document')
                doc_title = f"Ready · {doc_loaded['file_name']}" if doc_loaded else "Attach PDF, DOCX, or TXT"
                with st.expander(doc_title, expanded=False):
                    st.caption('Up to 5 MB. Text is reviewed by you first and never used as model input.')
                    with st.form('gria_doc_form'):
                        document = st.file_uploader('Choose a file', type=['pdf', 'docx', 'txt'], label_visibility='collapsed')
                        extract = st.form_submit_button('Extract text', width='stretch')
                    if extract:
                        st.session_state.document = None
                        if document is None:
                            st.error('Choose a document first.')
                        else:
                            extracted = api(
                                client.extract_document,
                                document.name,
                                document.getvalue(),
                                document.type or 'application/octet-stream',
                            )
                            if extracted:
                                st.session_state.document = extracted
                                st.rerun()
                    if st.session_state.get('document'):
                        st.text_area('Extracted preview', value=st.session_state.document['text'], height=100, disabled=True)
                        if st.session_state.document.get('truncated'):
                            st.caption('Shortened to 4,000 characters.')
                        if st.button('Remove document', key='gria_remove_doc', width='stretch'):
                            st.session_state.document = None
                            st.rerun()

                st.markdown('<hr class="gria-rail-div">', unsafe_allow_html=True)
                st.markdown(
                    '<div class="gria-rail-section"><span>03 · Conversation</span><span>90-day history</span></div>',
                    unsafe_allow_html=True,
                )
                act_a, act_b = st.columns(2, gap="small")
                with act_a:
                    if st.button('New chat', key='gria_clear_btn', width='stretch', disabled=not st.session_state.gria_messages):
                        st.session_state.gria_messages = []
                        st.rerun()
                with act_b:
                    if st.button('Save chat', key='gria_save_btn', width='stretch', help='Kept for 90 days under your private History key.'):
                        if not st.session_state.gria_messages:
                            st.info('Send a message first to save a conversation.')
                        else:
                            hk, created_now = _ensure_history_key()
                            if hk:
                                res = api(client.save_gria_chat, hk, active_county, active_month, st.session_state.gria_messages)
                                if res:
                                    msg_ok = f"Saved ({res['id'][:8]}…) for 90 days."
                                    if created_now:
                                        msg_ok += " A new private key was created — see History to copy/download it."
                                    st.success(msg_ok)
                if st.button('Load last saved chat', key='gria_load_btn', width='stretch'):
                    hk = st.session_state.get('history_key')
                    if not hk:
                        st.warning('Enter your private key in History first.')
                    else:
                        lst = api(client.list_gria_chats, hk)
                        if lst and lst.get('conversations'):
                            last = lst['conversations'][0]
                            saved_chat = api(client.get_gria_chat, hk, last['id'])
                            if saved_chat and saved_chat.get('messages'):
                                st.session_state.gria_messages = saved_chat['messages']
                                saved_county = saved_chat.get('county_name')
                                saved_month = saved_chat.get('month')
                                if has_historical and saved_county in counties and saved_month in sorted_months:
                                    st.session_state.gria_county = saved_county
                                    st.session_state.gria_month = saved_month
                                    st.session_state.gria_pending_use_evidence = True
                                else:
                                    st.session_state.gria_pending_use_evidence = False
                                st.rerun()
                            else:
                                st.info('Saved conversation has no messages.')
                        else:
                            st.info('No saved conversations found.')

                st.markdown(
                    '<div class="gria-fineprint">'
                    '<strong>Agriculture-only scope.</strong> Gria answers farming, livestock, soil, climate, '
                    'and AgriShield questions only. Verify high-stakes decisions with local extension officers.'
                    '</div>',
                    unsafe_allow_html=True,
                )

        # --- Left Main Studio: Full-Height Chat Shell (Header + Scrollable Thread + Pinned Composer) ---
        def _fmt_ctx_label(c_val, m_val) -> str:
            if c_val and m_val:
                return f"{c_val} · {m_val}"
            return "General agriculture"

        active_ctx_label = html.escape(_fmt_ctx_label(active_county, active_month))
        msg_count = len(st.session_state.gria_messages)
        count_label = f"{msg_count} {'message' if msg_count == 1 else 'messages'}" if msg_count else "Ready"
        mode_pill_html = (
            '<span class="gria-shell-pill">Evidence attached</span>'
            if active_county and active_month
            else '<span class="gria-shell-pill muted">Independent mode</span>'
        )

        with col_chat:
            with st.container(key="gria_chat_shell", border=True, gap=None):
                st.markdown(f"""
                <div class="gria-shell-head">
                    <div class="gria-shell-head-left">
                        <span class="gria-turn-badge">{_GRIA_MARK_SVG}</span>
                        <span>{active_ctx_label}</span>
                        {mode_pill_html}
                    </div>
                    <div class="gria-shell-head-meta">{html.escape(count_label)}</div>
                </div>
                """, unsafe_allow_html=True)

                with st.container(key="gria_thread", border=False, autoscroll=True):
                    if not st.session_state.gria_messages:
                        with st.container(key="gria_empty_wrap"):
                            if active_county and active_month:
                                safe_county = html.escape(str(active_county))
                                safe_month = html.escape(str(active_month))
                                st.markdown(f"""
                                <div class="gria-welcome">
                                    <div class="gria-welcome-emblem">{_GRIA_HERO_SVG}</div>
                                    <h3>What would you like to explore in {safe_county}?</h3>
                                    <p>Ask about {safe_county}’s {safe_month} score, the factors moving it,
                                    its 12-month history, or any agricultural topic across Kenya’s 47 counties.</p>
                                </div>
                                <div class="gria-starter-label">Suggested questions</div>
                                """, unsafe_allow_html=True)

                                starter_prompts = [
                                    (f"Explain {active_county}'s {active_month} score", f"Explain what drove {active_county}'s score in {active_month}."),
                                    ("Recommended next steps", f"What practical low-regret steps should I consider for {active_county} in {active_month}?"),
                                    ("Compare across Kenya", f"How does {active_county} compare with other Kenyan counties in {active_month}?"),
                                    ("Who built you?", "Who built you?"),
                                ]
                            else:
                                st.markdown(f"""
                                <div class="gria-welcome">
                                    <div class="gria-welcome-emblem">{_GRIA_HERO_SVG}</div>
                                    <h3>Ask Gria anything about agriculture</h3>
                                    <p>Chat freely about Kenyan crops, livestock, soils, pests, irrigation, weather resilience,
                                    or AgriShield — no county evidence required. Strictly dedicated to agriculture.</p>
                                </div>
                                <div class="gria-starter-label">Suggested agricultural topics</div>
                                """, unsafe_allow_html=True)

                                starter_prompts = [
                                    ("Drought-tolerant crops for dry zones", "Which drought-tolerant crops and moisture-conservation practices work best in semi-arid Kenyan counties?"),
                                    ("Scout & manage fall armyworm", "How can a smallholder maize farmer scout for and manage fall armyworm using low-regret IPM practices?"),
                                    ("Protect livestock in a dry spell", "What practical steps help pastoral and dairy farmers protect livestock and pasture during a dry spell?"),
                                    ("Who built you?", "Who built you?"),
                                ]

                            r1_a, r1_b = st.columns(2, gap="small")
                            r2_a, r2_b = st.columns(2, gap="small")
                            for idx, (col, (btn_label, prompt_text)) in enumerate(
                                zip((r1_a, r1_b, r2_a, r2_b), starter_prompts, strict=False)
                            ):
                                with col:
                                    if st.button(btn_label, key=f"gria_chip_{idx}", width="stretch"):
                                        st.session_state.gria_pending_prompt = prompt_text
                    else:
                        last_msg = st.session_state.gria_messages[-1]
                        context_changed = (last_msg.get("county") != active_county) or (last_msg.get("month") != active_month)
                        last_ai_idx = max(
                            (i for i, item in enumerate(st.session_state.gria_messages) if item.get("role") == "assistant"),
                            default=-1,
                        )
                        for idx, m in enumerate(st.session_state.gria_messages):
                            m_ctx = html.escape(_fmt_ctx_label(m.get("county"), m.get("month")))
                            if m.get("role") == "user":
                                with st.container(key=f"gria_msg_user_{idx}"):
                                    st.markdown(
                                        f'<div class="gria-user-meta">You · {m_ctx}</div>',
                                        unsafe_allow_html=True,
                                    )
                                    st.markdown(m["content"])
                            else:
                                mode = str(m.get("mode") or "summary")
                                if mode == "ai":
                                    mode_label, mode_cls = "AI", ""
                                elif mode == "guardrail":
                                    mode_label, mode_cls = "Agriculture-only", " guardrail"
                                else:
                                    mode_label, mode_cls = "Local summary", " summary"
                                with st.container(key=f"gria_msg_ai_{idx}"):
                                    st.markdown(f"""
                                    <div class="gria-turn-head">
                                        <div class="gria-turn-id">
                                            <span class="gria-turn-badge">{_GRIA_MARK_SVG}</span>
                                            <span>Gria</span>
                                            <span class="gria-mode-tag{mode_cls}">{html.escape(mode_label)}</span>
                                        </div>
                                        <span class="gria-turn-ctx">{m_ctx}</span>
                                    </div>
                                    """, unsafe_allow_html=True)
                                    st.markdown(m["content"])
                                    if idx == last_ai_idx:
                                        if mode == "guardrail":
                                            foot_txt = "Gria is locked to agriculture, food security, livestock, climate resilience, and AgriShield."
                                        elif mode == "ai" and m.get("county") and m.get("month"):
                                            foot_txt = "AI-generated response grounded in backend evidence — verify decisions with a local extension officer."
                                        elif mode == "ai":
                                            foot_txt = "AI-generated agricultural guidance — verify high-stakes farm or veterinary decisions with a local extension officer."
                                        else:
                                            foot_txt = "Factual backend summary (offline-ready) — verify decisions with a local extension officer."
                                        st.markdown(f'<div class="gria-turn-foot">{foot_txt}</div>', unsafe_allow_html=True)

                        if context_changed:
                            switch_note = (
                                f"Context switched to <strong>{active_ctx_label}</strong> — next reply will include this county’s evidence"
                                if active_county and active_month
                                else "Switched to <strong>General agriculture</strong> — next reply will run freely without attached county evidence"
                            )
                            st.markdown(f'<div class="gria-ctx-switch">{switch_note}</div>', unsafe_allow_html=True)
                    live_slot = st.container(key="gria_live_slot")

                with st.container(key="gria_composer_dock", gap="xsmall"):
                    use_document = False
                    if st.session_state.get('document'):
                        use_document = st.checkbox(
                            f"Share “{st.session_state.document['file_name']}” with next message (one-shot)",
                            value=False,
                            key='gria_share_doc',
                        )

                    input_placeholder = (
                        f"Ask Gria about {active_county} ({active_month}) or any agricultural topic…"
                        if active_county and active_month
                        else "Ask Gria any agriculture, crop, livestock, soil, or climate question…"
                    )
                    typed_prompt = st.chat_input(
                        input_placeholder,
                        max_chars=4000,
                    )
                    st.markdown(
                        '<div class="gria-composer-hint">Agriculture-only AI · Press Enter to send · Verify critical farm or veterinary actions with local extension officers</div>',
                        unsafe_allow_html=True,
                    )

                prompt = typed_prompt or st.session_state.pop('gria_pending_prompt', None)
                if prompt:
                    st.session_state.gria_messages.append({
                        "role": "user",
                        "content": prompt,
                        "county": active_county,
                        "month": active_month,
                    })
                    pending_idx = len(st.session_state.gria_messages) - 1
                    with live_slot:
                        with st.container(key=f"gria_msg_user_live_{pending_idx}"):
                            st.markdown(
                                f'<div class="gria-user-meta">You · {active_ctx_label}</div>',
                                unsafe_allow_html=True,
                            )
                            st.markdown(prompt)

                        history_for_api = [
                            {"role": h["role"], "content": h["content"]}
                            for h in st.session_state.gria_messages[:-1]
                        ][-20:]
                        spinner_msg = (
                            f'Analyzing {active_county} ({active_month})…'
                            if active_county and active_month
                            else 'Thinking about your agricultural question…'
                        )
                        with st.spinner(spinner_msg):
                            resp = api(
                                client.chat,
                                prompt,
                                active_county,
                                active_month,
                                st.session_state.document['text'] if use_document and st.session_state.get('document') else None,
                                st.session_state.document['file_name'] if use_document and st.session_state.get('document') else None,
                                history=history_for_api if history_for_api else None,
                            )
                    if resp:
                        st.session_state.gria_messages.append({
                            "role": "assistant",
                            "content": resp['reply'],
                            "county": active_county,
                            "month": active_month,
                            "mode": resp.get('mode'),
                        })
                        if use_document:
                            st.session_state.document = None
                        st.rerun()
                    else:
                        st.session_state.gria_messages.pop()
