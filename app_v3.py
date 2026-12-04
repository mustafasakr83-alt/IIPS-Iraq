import streamlit as st
import pandas as pd
import numpy as np
from model2 import *
from engine import multipliers
from sector_ui import industrial_indices, EN_NAMES
from policy_v3 import *

st.set_page_config(page_title='IIPS v3.0',layout='wide')
lang=st.sidebar.radio('اللغة / Language',['العربية','English']); ar=lang=='العربية'
def t(a,b): return a if ar else b
if ar:
    st.markdown('<style>[data-testid="stAppViewContainer"],[data-testid="stSidebar"]{direction:rtl;text-align:right}[data-testid="stAppViewContainer"]{flex-direction:row-reverse}[data-testid="stSidebar"]{left:auto;right:0} input,textarea{text-align:right}</style>',unsafe_allow_html=True)
st.title(t('منصة تصميم السياسات الصناعية العراقية | v3.0','Iraq Industrial Policy Design Platform | v3.0'))
st.caption(t('نسخة انتقالية تعيد تنظيم النموذج حول التشخيص، تصميم حزمة السياسة، المحاكاة، التمويل والتنفيذ. النتائج التدريبية لا تمثل تقديرات سببية ما لم تُعاير ببيانات عراقية موثقة.','Transitional release organised around diagnosis, policy-package design, simulation, financing and implementation. Illustrative outputs are not causal estimates unless calibrated with documented Iraqi data.'))

if 'm3' not in st.session_state:
    m=load_model(); st.session_state.m3=m; st.session_state.c3=defaults(m)
    st.session_state.targets3=baseline(m)*np.array([1.2,1.2,1.2,.8,1.2])
    st.session_state.diagnostics={}; st.session_state.package3=[]; st.session_state.implementation3=[]
m=st.session_state.m3; c=st.session_state.c3; names=m['names'] if ar else EN_NAMES; industrial=industrial_indices(m)

pages=[('لوحة القيادة','Dashboard'),('البيانات والأدلة','Data & evidence'),('تشخيص القطاع','Sector diagnosis'),('الأهداف والأولويات','Targets & priorities'),('تصميم السياسة','Policy design'),('المحاكاة والمخاطر','Simulation & risk'),('التمويل والتنفيذ','Financing & implementation'),('المتابعة والتقارير','Monitoring & reports')]
page=st.sidebar.radio(t('رحلة تصميم السياسة','Policy design journey'),range(len(pages)),format_func=lambda i:t(*pages[i]))
st.progress((page+1)/len(pages),text=t(f'المرحلة {page+1} من {len(pages)}',f'Step {page+1} of {len(pages)}'))
st.header(t(*pages[page]))
base=baseline(m)

def current_diag(code):
    if code in st.session_state.diagnostics: return st.session_state.diagnostics[code]
    i=m['codes'].index(code); p=m['elasticity'].iloc[i]
    scores={
      'electricity':2.5,'gas':2.5,'water':2.0,'labor':2.5,'finance':3.0,'technology':max(0,min(5,5-float(p.get('حصة الملكية الخاصة',.5))*2)),
      'standards':2.5,'market':2.5,'import_dependence':max(0,min(5,float(p['المحتوى المستورد'])*5))}
    return Diagnostic(code,scores,{k:'E' for k in CONSTRAINTS})

if page==0:
    cols=st.columns(5)
    labels=['الإنتاج','القيمة المضافة','الصادرات','الواردات الوسيطة','العمالة'] if ar else ['Output','Value added','Exports','Intermediate imports','Jobs']
    for col,l,v in zip(cols,labels,base): col.metric(l,f'{v:,.0f}')
    st.subheader(t('القطاعات الصناعية الثمانية','Eight industrial sectors'))
    dash=pd.DataFrame({'الرمز' if ar else 'Code':[m['codes'][i] for i in industrial],'القطاع' if ar else 'Sector':[names[i] for i in industrial],'الإنتاج' if ar else 'Output':m['baseline'][industrial],'القيمة المضافة' if ar else 'Value added':m['baseline'][industrial]*m['va'][industrial],'المحتوى المستورد %' if ar else 'Imported content %':m['elasticity'].iloc[industrial]['المحتوى المستورد'].to_numpy()*100})
    st.dataframe(dash,use_container_width=True,hide_index=True)
    st.info(t('ابدأ من تشخيص القطاع قبل اختيار التدخل أو مبلغ الاستثمار.','Start with sector diagnosis before choosing an intervention or investment amount.'))

elif page==1:
    st.warning(t('الإنتاج والقيمة المضافة أكثر رسوخاً من معاملات A وB والتجارة والعمالة والاستثمار، التي تتضمن افتراضات معيارية.','Output and value-added are better grounded than A, B, trade, employment and investment coefficients, which include benchmark assumptions.'))
    evidence=pd.DataFrame([
      ['خط الأساس / Baseline','A/B','بيانات عراقية منشورة/مشتقة مع توزيع فرعي تقديري'],['A','D','مصفوفة استرشادية وليست IO عراقية مرصودة'],['B','D','مزيج استثماري افتراضي قابل للاستبدال'],['Trade coefficients','D','معاملات معيارية'],['Employment coefficients','D','معاملات معيارية'],['Elasticities','E','افتراضات تدريبية']
    ],columns=[t('المجموعة','Group'),t('التقدير','Grade'),t('ملاحظة','Note')])
    st.dataframe(evidence,use_container_width=True,hide_index=True)
    st.subheader(t('المضاعفات الحالية','Current multipliers')); st.dataframe(multipliers(m),use_container_width=True,hide_index=True)

elif page==2:
    i=st.selectbox(t('اختر القطاع الصناعي','Select industrial sector'),industrial.tolist(),format_func=lambda j:names[j]); code=m['codes'][i]; d0=current_diag(code)
    st.caption(t('قيّم شدة الاختناق من 0 (غير مقيد) إلى 5 (اختناق حرج)، ثم حدد قوة الدليل A–E.','Rate each constraint from 0 (not binding) to 5 (critical), then assign evidence grade A–E.'))
    scores={}; evidence={}
    for k,(a,e) in CONSTRAINTS.items():
        c1,c2=st.columns([3,1]); scores[k]=c1.slider(t(a,e),0.0,5.0,float(d0.scores[k]),.5,key='s_'+code+k); evidence[k]=c2.selectbox(t('الدليل','Evidence'),list('ABCDE'),index=list('ABCDE').index(d0.evidence.get(k,'E')),key='e_'+code+k)
    d=Diagnostic(code,scores,evidence)
    if st.button(t('اعتماد التشخيص','Save diagnosis')): st.session_state.diagnostics[code]=d; st.success(t('تم اعتماد التشخيص','Diagnosis saved'))
    st.metric(t('درجة موثوقية الأدلة','Evidence confidence'),f'{scenario_evidence_score(d):.0f}/100')
    st.dataframe(diagnostic_table(d,ar).drop(columns=['key','evidence_weight']),use_container_width=True,hide_index=True)
    st.subheader(t('الأدوات الأكثر اتساقاً مع الاختناقات','Best-matched instruments')); st.dataframe(recommend_instruments(d,ar),use_container_width=True,hide_index=True)

elif page==3:
    goals=GOALS if ar else ['Output','Value added','Exports','Imports','Jobs']; targets=[]
    for j,g in enumerate(goals):
        default=float(st.session_state.targets3[j]); targets.append(st.number_input(g,min_value=0.,value=default,key='target3'+str(j)))
    if st.button(t('اعتماد الأهداف','Save targets')): st.session_state.targets3=np.array(targets); st.success(t('تم اعتماد الأهداف','Targets saved'))
    gap=(st.session_state.targets3-base)*SIGN
    trial=st.number_input(t('صدمة مقارنة موحدة (مليون د.ع)','Common comparison shock (million IQD)'),min_value=0.,value=1_000_000.)
    e=compare(m,c,trial,SHOCKS[0],0,None); p=contributions(e,gap)
    w=np.array([.25,.25,.20,.10,.20]); score=p@w
    out=pd.DataFrame({t('القطاع','Sector'):[names[i] for i in industrial],t('درجة الأثر','Impact score'):score[industrial]})
    st.dataframe(out.sort_values(out.columns[1],ascending=False),use_container_width=True,hide_index=True)
    st.caption(t('هذه مفاضلة أثر وليست قراراً نهائياً؛ يجب قراءتها مع التشخيص وقابلية التنفيذ وجودة الأدلة.','This is an impact screen, not a final decision; read it with diagnosis, feasibility and evidence quality.'))

elif page==4:
    i=st.selectbox(t('القطاع المستهدف','Target sector'),industrial.tolist(),format_func=lambda j:names[j]); code=m['codes'][i]; d=current_diag(code)
    rec=recommend_instruments(d,ar,8); st.dataframe(rec,use_container_width=True,hide_index=True)
    labelcol=rec.columns[0]; instrument=st.selectbox(t('أداة السياسة','Policy instrument'),rec[labelcol].tolist())
    public=st.number_input(t('التكلفة/الالتزام الحكومي (مليون د.ع)','Public cost/commitment (million IQD)'),min_value=0.,value=100_000.)
    leverage=st.number_input(t('معامل تعبئة الاستثمار الخاص','Private-investment mobilisation ratio'),min_value=0.,value=1.5,step=.1)
    if st.button(t('إضافة إلى حزمة السياسة','Add to policy package')):
        st.session_state.package3.append({'sector':code,'instrument':instrument,'public_cost':public,'private_mobilised':public*leverage}); st.success(t('أضيفت الأداة إلى الحزمة','Instrument added'))
    if st.session_state.package3:
        pkg=pd.DataFrame(st.session_state.package3); st.dataframe(pkg,use_container_width=True,hide_index=True); s=portfolio_summary(pkg)
        c1,c2,c3=st.columns(3); c1.metric(t('التكلفة العامة','Public cost'),f"{s['public_cost']:,.0f}"); c2.metric(t('الاستثمار الخاص المعبأ','Private mobilised'),f"{s['private_mobilised']:,.0f}"); c3.metric(t('نسبة الرفع','Leverage'),f"{s['leverage_ratio']:.2f}x")

elif page==5:
    i=st.selectbox(t('القطاع','Sector'),industrial.tolist(),format_func=lambda j:names[j]); amount=st.number_input(t('الاستثمار/الطلب الأولي (مليون د.ع)','Initial investment/demand (million IQD)'),min_value=0.,value=1_000_000.)
    low,central,high=st.columns(3); scenarios=[('Low',.8),('Central',1.),('High',1.2)]; rows=[]
    for label,factor in scenarios:
        r=run(m,c,np.eye(15)[i]*amount*factor,SHOCKS[0],0,None); rows.append([label,*r['effects']])
    cols=['Scenario',*(GOALS if ar else ['Output','Value added','Exports','Imports','Jobs'])]; df=pd.DataFrame(rows,columns=cols); st.dataframe(df,use_container_width=True,hide_index=True); st.bar_chart(df.set_index('Scenario'))
    st.caption(t('Low/Central/High هنا اختبار نطاق أولي ±20% للصدمة؛ لا يمثل بعد تحليل Monte Carlo أو نطاق ثقة إحصائياً.','Low/Central/High is an initial ±20% shock test, not yet a Monte Carlo analysis or statistical confidence interval.'))

elif page==6:
    if not st.session_state.package3: st.info(t('أنشئ حزمة سياسة أولاً.','Build a policy package first.'))
    else:
        pkg=pd.DataFrame(st.session_state.package3); s=portfolio_summary(pkg); st.dataframe(pkg,use_container_width=True,hide_index=True)
        st.metric(t('إجمالي التمويل المعبأ','Total mobilised'),f"{s['total_mobilised']:,.0f}")
        st.subheader(t('خطة التنفيذ','Implementation plan'))
        plan=pkg[['sector','instrument','public_cost']].copy(); plan['lead_institution']=t('وزارة الصناعة والمعادن','Ministry of Industry and Minerals'); plan['start_year']=2027; plan['end_year']=2029; plan['KPI']=t('يحدد وفق أداة السياسة والقطاع','Defined by instrument and sector')
        edited=st.data_editor(plan,use_container_width=True,hide_index=True)
        if st.button(t('حفظ خطة التنفيذ','Save implementation plan')): st.session_state.implementation3=edited.to_dict('records'); st.success(t('تم الحفظ','Saved'))

else:
    st.subheader(t('إطار المتابعة','Monitoring framework'))
    if st.session_state.implementation3: st.dataframe(pd.DataFrame(st.session_state.implementation3),use_container_width=True,hide_index=True)
    summary=pd.DataFrame({'المؤشر' if ar else 'Indicator':GOALS if ar else ['Output','Value added','Exports','Imports','Jobs'],'خط الأساس' if ar else 'Baseline':base,'المستهدف' if ar else 'Target':st.session_state.targets3})
    st.dataframe(summary,use_container_width=True,hide_index=True)
    evidence_scores=[scenario_evidence_score(x) for x in st.session_state.diagnostics.values()]
    st.metric(t('متوسط موثوقية التشخيصات','Average diagnosis confidence'),f'{np.mean(evidence_scores):.0f}/100' if evidence_scores else t('لم يُسجل تشخيص','No diagnosis saved'))
    export={'targets':summary.to_dict('records'),'policy_package':st.session_state.package3,'implementation':st.session_state.implementation3}
    st.download_button(t('تنزيل ملخص القرار CSV','Download decision summary CSV'),summary.to_csv(index=False).encode('utf-8-sig'),'iips_v3_decision_summary.csv')
