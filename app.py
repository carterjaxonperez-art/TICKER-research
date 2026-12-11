"""Capital Decision Lab: development build, educational use only."""
from dataclasses import replace
from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path
import pandas as pd
import streamlit as st
from src.legacy_corporate import BASE
from src.corporate_finance import dcf
from src.pipeline import calculate, PRICE, AS_OF
from src.ai_analyst import prompt, list_models, challenge
from src.ai_guardrails import validate, apply_approved

st.set_page_config(page_title='Capital Decision Lab', layout='wide')
st.title('Capital Decision Lab')
st.caption('AI-Augmented Corporate Valuation and Portfolio Risk Intelligence · Development build')
st.warning('Historical, provisional inputs; no investment recommendation is authorized. All settings are proposed for student review.')
if 'base' not in st.session_state:
    st.session_state.base = BASE
if 'record' not in st.session_state:
    st.session_state.record = None

with st.sidebar:
    st.header('Proposed mandate')
    value = st.number_input('Portfolio value ($)', min_value=1., value=1000000., step=10000.)
    tsla = st.number_input('Existing TSLA weight (%)', min_value=0., max_value=100., value=0.)/100
    bil = st.number_input('Existing BIL weight (%)', min_value=0., max_value=100., value=40.)/100
    vt = 1-tsla-bil
    st.caption(f'VT residual: {vt:.1%}. Universe: TSLA, BIL and VT; BIL funds purchases.')
    max_position = st.number_input('Maximum TSLA weight (%)', 0., 100., 8.)/100
    reserve = st.number_input('Minimum BIL reserve (%)', 0., 100., 3.)/100
    budget = st.number_input('Maximum total stress loss (%)', 0., 100., 10.)/100
    vt_shock = st.number_input('VT scenario change (%)', -100., 100., -10.)/100
    st.caption('Illustrative 5-year horizon; benchmark: 60% VT / 40% LQD from Project 2. ETF look-through exposure and the original liquidity and turnover rules are not yet measured.')

try:
    weights = {'TSLA':tsla, 'BIL':bil, 'VT':vt}
    result = calculate(st.session_state.base, weights, vt_shock, max_position, budget, reserve)
except (ValueError, KeyError) as exc:
    st.error(f'Calculation suspended: {exc}')
    st.stop()

tabs = st.tabs(['Committee overview','Corporate valuation','Portfolio and risk','AI assumption challenger','Evidence and report'])
with tabs[0]:
    a,b,c = st.columns(3)
    a.metric('Investment action', result['portfolio']['action'])
    b.metric('System decision-use verdict', result['system_verdict'])
    c.metric('Historical price', f'${PRICE:,.2f}', help=f'Close labeled {AS_OF} in retained source; not a live quote.')
    vals = result['valuation']
    st.write('Conditional scenario values per share:', {k: round(vals[k],2) for k in ('bear','base','bull')})
    st.write('Mandate status: **not established**. Allocation recommendation: **suspended**.')
    st.write('Revisit only after independent verification of share dilution, date alignment, market inputs, opening balance-sheet bridge and portfolio look-through; threshold and mandate choices require student approval.')
    st.markdown('**Integration flow:** operating assumptions → FCFF → valuation → scenario return → portfolio stress and constraints → proposed action')
    with st.expander('Calculation trace'):
        st.json({'handoff': result['valuation'], 'portfolio_inputs': result['inputs'], 'portfolio_result': result['portfolio']})

with tabs[1]:
    st.info('FY2025 reported starting revenue $94,827m. Scenario assumptions are provisional. Current code uses full-year 2026 forecast cash flows and FY2025 bridge against an October 2026 quote; this mismatch blocks decision use.')
    for name, (rows, bridge) in result['scenarios'].items():
        with st.expander(name.title() + ' forecast and bridge', expanded=name=='base'):
            st.dataframe(pd.DataFrame(rows), hide_index=True)
            st.json(bridge)
    st.caption('Amounts USD millions, except share count in millions and per-share amounts. FCFF = EBIT × (1 − tax rate) + D&A − CapEx − increase in NWC. An immediately usable tax shield is assumed; operating lease and other claims are not yet reconciled.')
    rows = result['scenarios']['base'][0]
    w = st.slider('Sensitivity center WACC (%)', 5., 30., 15.6)/100
    g = st.slider('Sensitivity center terminal growth (%)', 0., 5., 3.)/100
    table = {}
    from src.legacy_corporate import HISTORICAL, SHARES
    for ww in (w-.01,w,w+.01):
        table[f'{ww:.1%}'] = {f'{gg:.1%}': dcf(rows,ww,gg,HISTORICAL['cash'],HISTORICAL['investments'],HISTORICAL['debt'],SHARES)['per_share'] if ww>gg else None for gg in (g-.005,g,g+.005)}
    st.dataframe(pd.DataFrame(table))
    st.caption('No separate values assigned to robotaxi, FSD licensing, or Optimus; reported automotive revenue already includes certain FSD features.')

with tabs[2]:
    st.write('Existing weights', weights)
    st.write('Bear scenario loss on existing portfolio', f"{result['portfolio']['existing_loss']:.2%}", f"(${value*result['portfolio']['existing_loss']:,.0f})")
    st.write('Sizing is suspended for unverified inputs. This scenario loss is not a volatility forecast or maximum possible loss.')
    st.write('Benchmark definition: 60% VT / 40% LQD; retained monthly-price history has an unknown retrieval date and is not used to imply outperformance.')
    try:
        from src.legacy_portfolio import estimate_from_prices, covariance_matrix, portfolio_return, portfolio_volatility
        price_path=Path(__file__).parent/'data'/'portfolio-prices.csv'
        price_frame=pd.read_csv(price_path,parse_dates=['Date'])
        if price_frame.isna().any().any() or not price_frame['Date'].is_monotonic_increasing or price_frame['Date'].duplicated().any():
            raise ValueError('Snapshot has missing or unordered observations')
        if not (price_frame[['BIL','IEF','LQD','VT']]>0).all().all():
            raise ValueError('Snapshot contains nonpositive prices')
        sleeves,corr=estimate_from_prices(price_path)
        benchmark={'BIL':0.,'IEF':0.,'LQD':.4,'VT':.6}
        historical_mean=portfolio_return(benchmark,sleeves)
        historical_vol=portfolio_volatility(benchmark,covariance_matrix(sleeves,corr))
        st.write(f"Retained 60/40 benchmark: {historical_mean:.2%} annualized arithmetic historical mean; {historical_vol:.2%} annualized sample volatility. Monthly adjusted-price observations: {price_frame['Date'].iloc[0].date()} to {price_frame['Date'].iloc[-1].date()}.")
        st.caption('Retained Project 2 calculation; monthly simple returns, mean × 12, sample volatility × √12. No missing observations are imputed. Corporate-action adjustments are inherited from the vendor and cannot be independently audited from this file. These figures are historical, not forward estimates.')
    except (ValueError, KeyError, OSError) as exc:
        st.error(f'Historical benchmark unavailable: {exc}')

with tabs[3]:
    left,right=st.columns(2)
    with left:
        st.subheader('Current assumptions')
        st.json({'auto_margin_2026':st.session_state.base.auto_margin[0], 'capex_2026':st.session_state.base.capex[0], 'wacc':st.session_state.base.wacc, 'terminal_growth':st.session_state.base.terminal_growth})
        source_id=st.text_input('Source identifier')
        excerpt=st.text_area('Source excerpt (untrusted data)')
    with right:
        st.subheader('Challenge and verify')
        exact=prompt(source_id,excerpt,{'auto_margin_2026':st.session_state.base.auto_margin[0], 'capex_2026':st.session_state.base.capex[0]})
        st.text_area('Exact prompt',exact,height=160,disabled=True)
        if st.button('Discover accessible Purdue models'):
            try: st.session_state.models=list_models()
            except ValueError as exc: st.error(str(exc))
        models=st.session_state.get('models',[])
        model=st.selectbox('Accessible model',models) if models else ''
        if st.button('Request live challenge',disabled=not model):
            try:
                st.session_state.raw_response=challenge(model,exact)
                st.session_state.live_response=st.session_state.raw_response
                st.session_state.live_prompt=exact
                st.session_state.live_model=model
                st.session_state.route='Purdue live'
                st.session_state.interaction_date=datetime.now(timezone.utc).isoformat()
            except ValueError as exc: st.error(str(exc))
        raw=st.text_area('Genuine response (or paste a manual response)',key='raw_response',height=180)
        manual_model=st.text_input('Manual response model/version, if applicable')
        manual_date=st.text_input('Manual interaction date (ISO 8601, if applicable)')
        if st.button('Validate proposal'):
            try:
                obj=validate(raw,source_id,excerpt,st.session_state.base)
                is_live=(st.session_state.get('route')=='Purdue live' and raw==st.session_state.get('live_response') and exact==st.session_state.get('live_prompt') and model==st.session_state.get('live_model'))
                if not is_live and (not manual_model.strip() or not manual_date.strip()):
                    raise ValueError('Enter the real model/version and interaction date for the manual response')
                st.session_state.pending={'obj':obj,'prompt':exact,'raw':raw,'source_id':source_id,'source_excerpt':excerpt,'model':model if is_live else manual_model,'route':'Purdue live' if is_live else 'manual pasted response','interaction_date':st.session_state.get('interaction_date') if is_live else manual_date}
                st.success('Schema and excerpt checks passed. This does not establish that the claim is true; independently verify the source and finance rationale.')
            except ValueError as exc:
                st.session_state.pending=None
                st.error(str(exc))
        pending=st.session_state.get('pending')
        if pending:
            st.json(pending['obj'])
            approval_key='approval_'+hashlib.sha256((pending['raw']+pending['prompt']).encode()).hexdigest()
            checked=st.checkbox('I independently checked the evidence and approve this proposed assumption change',key=approval_key)
            if st.button('Apply approved proposal',disabled=not checked):
                try:
                    obj=validate(pending['raw'],source_id,excerpt,st.session_state.base)
                    before=calculate(st.session_state.base,weights,vt_shock,max_position,budget,reserve)
                    revised=apply_approved(obj,st.session_state.base)
                    after=calculate(revised,weights,vt_shock,max_position,budget,reserve)
                    st.session_state.base=revised
                    st.session_state.record={**pending,'human_disposition':'approved in app; independent verification not established by software','before':before,'after':after}
                    st.session_state.pending=None
                    st.rerun()
                except ValueError as exc: st.error(str(exc))
            if st.button('Reject proposal'):
                st.session_state.record={**pending,'human_disposition':'rejected','before':result,'after':None}
                st.session_state.pending=None
                st.rerun()
        if st.session_state.record:
            st.write('Most recent decision record',st.session_state.record)
            st.download_button('Download interaction record',json.dumps(st.session_state.record,default=str,indent=2),'ai-interaction.json','application/json')
        if st.button('Reset to AI-disabled base case'):
            st.session_state.base=BASE
            st.session_state.pending=None
            st.session_state.route='manual pasted response'
            st.rerun()

with tabs[4]:
    st.write('Source: retained Project 1 2025 Tesla 10-K snapshot and October 16, 2026 historical market reference. See the baseline inventory for limitations and independent source check.')
    st.write('The system does not continuously monitor data. No live Purdue interaction or human-authored locked experiment is represented as complete.')
    report = '# Capital Decision Lab — development run\n\n' + 'Investment action: '+result['portfolio']['action']+'\n\nSystem verdict: '+result['system_verdict']+'\n\n```json\n'+json.dumps(result,default=str,indent=2)+'\n```\n\nHistorical, provisional inputs; not investment advice. See source and validation records.\n'
    st.download_button('Download run report',report,'committee-run.md','text/markdown')
