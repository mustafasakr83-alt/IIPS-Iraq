import streamlit as st
import pandas as pd
import numpy as np
import io
from model2 import *
from engine import DEFAULT_BOOK,multipliers
st.set_page_config(page_title='IIPS v2.2',layout='wide')
lang=st.sidebar.radio('Language / اللغة',['العربية','English']); ar=lang=='العربية'
def t(a,b): return a if ar else b
if ar: st.markdown('<style>[data-testid="stAppViewContainer"]{direction:rtl;text-align:right}</style>',unsafe_allow_html=True)
st.title(t('المنصة العراقية لتخطيط السياسات الصناعية','Iraq Industrial Policy Planning Platform')+' | v2.2')
st.caption(t('نموذج تدريبي ثابت المعاملات؛ القيم النقدية بمليون دينار بأسعار الأساس 2024. الافتراضات غير موثقة.','Training model; monetary values in million IQD at 2024 base prices. Assumptions are illustrative.'))
if 'm2' not in st.session_state:
    m=load_model(); st.session_state.m2=m; st.session_state.c2=defaults(m); st.session_state.targets2=baseline(m)*np.array([1.2,1.2,1.2,.8,1.2]); st.session_state.years2=[2030]*5; st.session_state.fx2=0.; st.session_state.cap2=None; st.session_state.saved2={}
m=st.session_state.m2;c=st.session_state.c2; fx=st.session_state.fx2; cap=st.session_state.cap2; base=baseline(m); gap=(st.session_state.targets2-base)*SIGN
names=m['names']; goals=GOALS if ar else ['Output','Value added','Exports','Imports','Jobs']; pages=['عرض البيانات','تحديث البيانات','القيود والخصائص','الحساسية والمخاطر','الأهداف الوطنية','السيناريو التفصيلي','المقارنة القطاعية','المفاضلة متعددة الأهداف','التخطيط الاستثماري','النتائج المحفوظة']; en=['Data','Update data','Constraints','Sensitivity and risk','National targets','Single scenario','Sector comparison','Multi-objective ranking','Investment planning','Saved results']; page=st.sidebar.radio(t('القائمة','Navigation'),range(len(pages)),format_func=lambda i:t(pages[i],en[i])); st.header(t(pages[page],en[page]))
def save(df,key):
    st.download_button(t('تنزيل النتائج CSV','Download CSV'),df.to_csv(index=False).encode('utf-8-sig'),key+'.csv',key='dl'+key)
    if st.button(t('حفظ النتائج','Save results'),key='sv'+key): st.session_state.saved2[key]=df.copy(); st.success(t('تم الحفظ في الجلسة','Saved in session'))
def result(e): return pd.DataFrame({t('المؤشر','Indicator'):goals,t('الأثر','Impact'):e,t('التغير %','Change %'):np.divide(e,base,out=np.zeros(5),where=base!=0)*100,t('المساهمة %','Contribution %'):contributions(e,gap)})
def show(df,key): st.dataframe(df,use_container_width=True); save(df,key)
def groups():
    return {'Baseline':pd.DataFrame({'code':m['codes'],'sector':names,'output':m['baseline'],'va':m['baseline']*m['va'],'exports':m['baseline']*m['export'],'imports':m['baseline']*m['imports'],'jobs':m['baseline']*m['jobs']/1000}),'Coefficients':pd.DataFrame({k:m[k] for k in ['va','export','imports','jobs','investment']},index=m['codes']).rename_axis('code').reset_index(),'Z':pd.DataFrame(m['A']*m['baseline'][None,:],columns=m['codes']).assign(code=m['codes']),'A':pd.DataFrame(m['A'],columns=m['codes']).assign(code=m['codes']),'B':pd.DataFrame(m['B'],columns=m['codes']).assign(code=m['codes']),'L':pd.DataFrame(m['L'],columns=m['codes']).assign(code=m['codes']),'Multipliers':multipliers(m),'Elasticities':m['elasticity']}
if page in [0,1]:
    gs=groups(); k=st.selectbox(t('مجموعة البيانات','Data group'),list(gs)); df=gs[k]; st.caption(t('سنة الأساس 2024؛ المرونات افتراضات تدريبية؛ المضاعفات ومعكوس ليونتيف مشتقة.','2024 baseline; elasticities illustrative; multipliers and inverse derived.')); st.dataframe(pd.DataFrame({'Indicator':df.columns,'Definition':[{'output':'Gross output','va':'Value added','jobs':'Employment / coefficient per billion IQD','imports':'Intermediate imports','exports':'Exports','code':'Sector identifier'}.get(x,str(x)) for x in df.columns]})); show(df,k)
    if page==1 and k not in ['L','Multipliers','A','Coefficients']:
        u=st.file_uploader('CSV',type=['csv'],key='up'+k)
        if u and st.button(t('اعتماد التحديث','Apply update')):
            try:
                d=pd.read_csv(u); mm=m.copy(); assert list(d.columns)==list(df.columns) and len(d)==15
                assert d.iloc[:,list(df.columns).index('code') if 'code' in df else 0].astype(str).tolist()==m['codes']
                if k=='Baseline':
                    mm['baseline']=d.output.to_numpy(float); assert np.all(mm['baseline']>0)
                    for col,key in [('va','va'),('exports','export'),('imports','imports'),('jobs','jobs')]: mm[key]=d[col].to_numpy(float)/mm['baseline']*(1000 if key=='jobs' else 1)
                elif k=='Coefficients':
                    for key in ['va','export','imports','jobs','investment']: mm[key]=d[key].to_numpy(float)
                elif k in ['Z','B']:
                    key='A' if k=='Z' else 'B'; mm[key]=d[m['codes']].to_numpy(float)/(mm['baseline'][None,:] if k=='Z' else 1); assert np.all(mm[key]>=0)
                    assert max(abs(np.linalg.eigvals(mm['A'])))<1 and np.allclose(mm['B'].sum(0),1); mm['L']=np.linalg.inv(np.eye(15)-mm['A'])
                else: mm['elasticity']=d
                assert all(np.isfinite(mm[key]).all() and np.all(mm[key]>=0) for key in ['baseline','va','export','imports','jobs','investment']); matrices(mm,c,fx); st.session_state.m2=mm; st.session_state.pop('ranking2',None); st.rerun()
            except Exception as e: st.error(str(e) or 'Invalid data')
    elif page==1: st.info(t('يتم إعادة الحساب تلقائياً','Automatically recalculated'))
elif page==2:
    cols=['code','electricity','gas','water','labor','government','new']; d=st.data_editor(c[cols],disabled=['code'],key='constraints_editor'); d['private']=100-d.government; d['rehab']=100-d.new; st.dataframe(d); limit=st.number_input(t('سقف التمويل الحكومي (صفر = بلا سقف)','Public funding cap (0 = unlimited)'),min_value=0.,value=float(cap or 0))
    if st.button(t('اعتماد القيود','Apply constraints')):
        try:
            cc=c.copy(); cc[cols]=d[cols]; validate(m,cc); st.session_state.c2=cc; st.session_state.cap2=limit or None; st.session_state.pop('ranking2',None); st.rerun()
        except Exception as e: st.error(str(e))
    save(d,'constraints')
elif page==3:
    f=st.number_input(t('تغير سعر الصرف %','Exchange rate change %'),-90.,100.,float(fx)); cols=['code','foreign_intermediate','foreign_capital']; d=st.data_editor(c[cols],disabled=['code']);
    if st.button(t('اعتماد المخاطر','Apply risks')):
        try:
            cc=c.copy(); cc[cols]=d; validate(m,cc); st.session_state.c2=cc; st.session_state.fx2=f; st.session_state.pop('ranking2',None); st.rerun()
        except Exception as e: st.error(str(e))
    i=st.selectbox(t('القطاع','Sector'),range(15),format_func=lambda i:names[i]); a=st.number_input(t('استثمار الاختبار','Test investment'),min_value=0.,value=1000000.); out=pd.DataFrame([run(m,c,np.eye(15)[i]*a,fx=z,govcap=cap)['effects'] for z in [max(-90,fx-10),fx,fx+10]],columns=goals); out.insert(0,'FX %',[max(-90,fx-10),fx,fx+10]); show(out,'risk')
elif page==4:
    d=st.data_editor(pd.DataFrame({'goal':goals,'baseline':base,'base year':2024,'target':st.session_state.targets2,'target year':st.session_state.years2}),disabled=['goal','baseline','base year']);
    if st.button(t('اعتماد الأهداف','Apply targets')):
        if np.all((d.target.to_numpy()-base)*SIGN>0) and np.all(d['target year']>2024) and d['target year'].nunique()==1: st.session_state.targets2=d.target.to_numpy(); st.session_state.years2=d['target year'].tolist(); st.session_state.pop('ranking2',None); st.rerun()
        else: st.error(t('تحقق من اتجاه الأهداف والسنوات','Check target direction and years'))
    save(d,'targets')
elif page in [5,6,7]:
    if page==7:
        w=np.array([st.number_input(g,0.,100.,value=None,key='w'+str(i)) or 0 for i,g in enumerate(goals)])/100
    shock=st.selectbox(t('الصدمة','Shock'),SHOCKS,format_func=lambda s:s if ar else ['Investment','Direct output','Exports','Import substitution','Final demand'][SHOCKS.index(s)]); a=st.number_input(t('القيمة (مليون دينار)','Amount (million IQD)'),min_value=0.,value=1000000.)
    if page==5:
        i=st.selectbox(t('القطاع','Sector'),range(15),format_func=lambda i:names[i]); r=run(m,c,np.eye(15)[i]*a,shock,fx,cap); show(result(r['effects']),'single'); st.write('Execution ratio',r['scale']); st.bar_chart(pd.DataFrame({'sector':names,'output':r['x']}).set_index('sector'))
    else:
        e=compare(m,c,a,shock,fx,cap); p=contributions(e,gap); df=pd.DataFrame({'sector':names})
        for j,g in enumerate(goals): df[g]=e[:,j]; df[g+' %']=p[:,j]; df[g+' Δ%']=e[:,j]/base[j]*100 if base[j] else 0
        if page==7:
            if not np.isclose(w.sum(),1): st.warning(t('مجموع الأوزان يجب أن يكون 100%','Weights must total 100%')); st.stop()
            score=p@w; idx=np.argsort(-score)[:5]; df['score']=score; df=df.sort_values('score',ascending=False); st.session_state.ranking2=(idx,w,score,a); st.subheader(t('أفضل خمسة قطاعات','Top five sectors')); st.dataframe(df.head(5)); r=run(m,c,np.isin(np.arange(15),idx)*a,shock,fx,cap); show(result(r['effects']),'top5_joint')
        show(df,'ranking' if page==7 else 'comparison')
elif page==8:
    if 'ranking2' not in st.session_state: st.info(t('أكمل المفاضلة أولاً','Complete ranking first')); st.stop()
    _,w,_,trial=st.session_state.ranking2
    score=contributions(compare(m,c,trial,SHOCKS[0],fx,cap),gap)@w; idx=np.argsort(-score)[:5]
    st.caption(t('ترتيب القطاعات وفق صدمة استثمارية موحدة. الميزانية تشمل الاستثمار الأولي والتكميلي.','Ranking uses a common investment shock. Budget includes primary and complementary investment.'))
    mode=st.radio(t('منهج التخطيط','Planning method'),['budget','targets'],format_func=lambda k:t('ميزانية متاحة','Available budget') if k=='budget' else t('تحقيق الأهداف الوطنية','Meet national targets'))
    budget=st.number_input(t('إجمالي الميزانية (مليون دينار)','Total budget (million IQD)'),min_value=0.,value=10000000.) if mode=='budget' else None
    if mode=='targets': st.caption(t('يحسب النموذج الحد الأدنى لكل توزيع ثابت؛ عند التعذر يعرض أقصى تنفيذ ممكن والفجوات المتبقية.','Minimum investment for each fixed allocation; if infeasible, maximum feasible execution and remaining gaps are shown.'))
    custom=np.array([st.number_input(names[i],0.,100.,20.,key='custom'+str(i)) for i in idx])/100
    if not np.isclose(custom.sum(),1): st.warning(t('مجموع النسب يجب أن يساوي 100%','Shares must total 100%')); st.stop()
    methods=allocation_methods(score[idx],custom)
    if np.maximum(score[idx],0).sum()==0: st.warning(t('لا توجد درجات موجبة؛ التوزيع النسبي يعود إلى المتساوي','No positive scores; proportional falls back to equal'))
    labels=dict(zip(methods,[t('متساوي','Equal'),t('وفق المؤشر المركب','Composite proportional'),t('تحكمي','Custom')]))
    rows=[]; plans={}
    for k,s in methods.items():
        r=fixed_budget_plan(m,c,idx,s,budget,fx,cap) if mode=='budget' else target_plan(m,c,idx,s,gap,fx,cap)
        p=contributions(r['effects'],gap); row={'plan':labels[k],'primary':r['primary'],'complementary':r['complementary'],'total':r['total_investment'],'public primary':r['public'],'private primary':r['private'],**dict(zip(goals,p)),'score':p@w}
        if mode=='budget': row['unused budget']=max(0,budget-r['total_investment'])
        else: row.update({'all targets feasible':r['feasible'],'theoretical total':r['theoretical_total'] if np.isfinite(r['theoretical_total']) else None,'maximum feasible total':r['maximum_total']})
        rows.append(row); plans[k]=r
    df=pd.DataFrame(rows); show(df,'plans'); st.bar_chart(df.set_index('plan')[goals]); k=st.selectbox(t('اختيار الخطة','Select plan'),list(plans),format_func=lambda k:labels[k]); r=plans[k]
    show(pd.DataFrame({'sector':[names[i] for i in idx],'share %':methods[k]*100,'primary':r['allocation'][idx]}),'allocation'); detail=result(r['effects']); detail['remaining gap']=np.maximum(0,gap-SIGN*r['effects']); show(detail,'selected_plan')
    if mode=='targets':
        st.subheader(t('الاستثمار النظري المطلوب لكل هدف','Theoretical investment by goal'))
        show(pd.DataFrame({'goal':goals,'required total':np.where(np.isfinite(r['required_by_goal']),r['required_by_goal'],np.nan),'reachable per unit':np.isfinite(r['required_by_goal'])}),'target_requirements')
        if not r['feasible']: st.warning(t('لا يمكن تحقيق جميع الأهداف بهذا التوزيع ضمن القيود الحالية.','All targets cannot be achieved with this allocation under current constraints.'))
    st.caption(t('التمويل الحكومي والخاص المعروض للاستثمار الأولي فقط؛ التمويل التكميلي غير موزع. الأثر هو أثر الإنفاق وليس توقع تشغيل المصانع.','Funding split covers primary investment only. Impacts are spending effects, not factory operating forecasts.'))

else:
    for k,d in st.session_state.saved2.items(): st.subheader(k); st.dataframe(d); st.download_button('CSV',d.to_csv(index=False).encode('utf-8-sig'),k+'.csv',key='saved'+k)
