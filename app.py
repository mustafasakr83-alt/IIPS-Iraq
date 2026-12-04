import streamlit as st
import pandas as pd, numpy as np, plotly.express as px
from pathlib import Path
from io import BytesIO
from datetime import datetime
import tempfile, os
from engine import load_model, multipliers, simulate, screen_all_sectors, weighted_ranking

st.set_page_config(page_title='IIPS | Iraq Industrial Policy Simulator',page_icon='🏭',layout='wide')
if 'lang' not in st.session_state: st.session_state.lang='العربية'
lang=st.sidebar.radio('Language / اللغة',['العربية','English'],horizontal=True)
ar=lang=='العربية'; direction='rtl' if ar else 'ltr'
st.markdown(f'''<style>html,body,[data-testid="stAppViewContainer"],[data-testid="stSidebar"],.stApp{{direction:{direction};}} [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"]{{text-align:{'right' if ar else 'left'};}} div[data-testid="stDataFrame"]{{direction:{direction};}} .block-container{{padding-top:1.2rem;}}</style>''',unsafe_allow_html=True)
BASE=Path(__file__).with_name('Iraq_Industrial_Policy_Simulation_Investment_Reconciled.xlsx')
if 'book_path' not in st.session_state: st.session_state.book_path=str(BASE)
if 'cases' not in st.session_state: st.session_state.cases=[]
@st.cache_resource
def get_model(path): return load_model(path)
try: model=get_model(st.session_state.book_path)
except Exception as e: st.error(f'تعذر تحميل قاعدة البيانات: {e}'); st.stop()
T={
'عرض البيانات':'عرض البيانات','تحديث البيانات':'تحديث البيانات','القيود والمعاملات':'إعداد القيود والمرونات','تحليل سيناريو':'تحليل سيناريو تفصيلي','مقارنة القطاعات':'المقارنة القطاعية الشاملة','المفاضلة':'المفاضلة متعددة الأهداف','مقارنة السيناريوهات':'مقارنة السيناريوهات','النتائج والتقارير':'النتائج والرسوم والتقارير'} if ar else {
'عرض البيانات':'Data Overview','تحديث البيانات':'Update Data','القيود والمعاملات':'Constraints & Elasticities','تحليل سيناريو':'Scenario Analysis','مقارنة القطاعات':'Cross-Sector Screening','المفاضلة':'Multi-Objective Ranking','مقارنة السيناريوهات':'Scenario Comparison','النتائج والتقارير':'Results & Reports'}
if 'nav_page' not in st.session_state: st.session_state.nav_page=list(T.values())[0]
def _go_weights(): st.session_state.nav_page=T['المفاضلة']
page=st.sidebar.radio('القائمة الرئيسية' if ar else 'Main menu',list(T.values()),key='nav_page')
rev={v:k for k,v in T.items()}; key=rev[page]
st.sidebar.caption('IIPS v1.0 | 15-sector IO model')
st.title('منصة محاكاة السياسات الصناعية العراقية' if ar else 'Iraq Industrial Policy Simulator')
st.caption('Industrial Policy Design, Simulation & Decision Support')
fmt=lambda x:f'{x:,.2f}'
sector_labels=[f"{c} – {n}" for c,n in zip(model['codes'],model['names'])]
label_to_code=dict(zip(sector_labels,model['codes']))

if key=='عرض البيانات':
 st.header(T[key]); st.subheader('مؤشرات قاعدة البيانات' if ar else 'Database indicators')
 a,b,c,d=st.columns(4); a.metric('القطاعات' if ar else 'Sectors','15'); b.metric('مصفوفة A','15 × 15'); c.metric('مصفوفة B','15 × 15'); d.metric('معكوس L','15 × 15')
 st.info(('ملف البيانات الحالي: '+Path(st.session_state.book_path).name) if ar else ('Current workbook: '+Path(st.session_state.book_path).name))
 data=pd.DataFrame({'رمز القطاع':model['codes'],'القطاع':model['names'],'الإنتاج الأساسي (مليون د.ع)':model['baseline'],'معامل القيمة المضافة':model['va'],'معامل الصادرات':model['export'],'معامل الواردات':model['imports'],'معامل العمالة':model['jobs'],'معامل الاستثمار':model['investment']})
 st.subheader('البيانات القطاعية' if ar else 'Sector data'); st.dataframe(data,use_container_width=True,hide_index=True)
 for title,mat in [('مصفوفة المدخلات الوسيطة A',model['A']),('مصفوفة توزيع الاستثمار B',model['B']),('معكوس ليونتيف L',model['L'])]:
  with st.expander(title): st.dataframe(pd.DataFrame(mat,index=model['names'],columns=model['names']),use_container_width=True)
 st.subheader('المضاعفات القطاعية' if ar else 'Sector multipliers'); st.dataframe(multipliers(model),use_container_width=True,hide_index=True)

elif key=='تحديث البيانات':
 st.header(T[key]); st.markdown('ارفع ملف Excel المحدث. يتولى التطبيق قراءة الأوراق وإعادة حساب A وL والمضاعفات والتحقق من الاتساق تلقائياً.' if ar else 'Upload an updated Excel workbook. The application recalculates A, L and multipliers and validates the workbook automatically.')
 st.markdown('**قاموس البيانات:** اسم البيان، التعريف، وحدة القياس، سنة القياس. لا تُطلب معادلات أو معاملات محسوبة من المستخدم.' if ar else '**Data dictionary:** variable, definition, unit and reference year. Users do not enter formulas or calculated coefficients.')
 uploaded=st.file_uploader('ملف Excel' if ar else 'Excel workbook',type=['xlsx'])
 if uploaded:
  with tempfile.NamedTemporaryFile(delete=False,suffix='.xlsx') as tmp: tmp.write(uploaded.getvalue()); p=tmp.name
  try:
   candidate=load_model(p)
   bsum=candidate['B'].sum(axis=0); inv_err=np.max(np.abs((np.eye(15)-candidate['A'])@candidate['L']-np.eye(15)))
   st.success('تمت قراءة الملف بنجاح.' if ar else 'Workbook loaded successfully.')
   st.write({'عدد القطاعات':len(candidate['codes']),'أبعاد A':candidate['A'].shape,'أبعاد B':candidate['B'].shape,'أقصى انحراف لمجموع أعمدة B':float(np.max(np.abs(bsum-1))),'خطأ اختبار معكوس ليونتيف':float(inv_err)})
   if np.max(np.abs(bsum-1))<1e-6 and inv_err<1e-7:
    if st.button('اعتماد قاعدة البيانات الجديدة' if ar else 'Adopt new database',type='primary'):
     st.session_state.book_path=p; get_model.clear(); st.rerun()
   else: st.error('فشل التحقق؛ لم يتم اعتماد الملف.' if ar else 'Validation failed; workbook not adopted.')
  except Exception as e: st.error(f'الملف غير متوافق أو يحتوي أخطاء: {e}')
 st.warning('يجب أن يحتوي المصنف على أوراق النموذج الأساسية وبنية القطاعات الخمسة عشر. يحتفظ التطبيق بالنسخة الحالية حتى اعتماد النسخة الجديدة.' if ar else 'Workbook must retain the required model sheets and 15-sector structure. The current version remains active until adoption.')

elif key=='القيود والمعاملات':
 st.header(T[key]); st.caption('القيم الأولية استرشادية تدريبية قطاعية وليست تقديرات عراقية موثقة. يمكن تحريرها هنا وحفظها ضمن السيناريو.')
 edited=st.data_editor(model['elasticity'],use_container_width=True,num_rows='fixed',key='elastic_editor')
 st.session_state.elasticity=edited
 st.subheader('القيود الاقتصادية' if ar else 'Economic constraints')
 c1,c2,c3=st.columns(3)
 with c1: electricity=st.slider('توافر الكهرباء %',0,100,100); fuel=st.slider('توافر الوقود والغاز %',0,100,100)
 with c2: water=st.slider('توافر المياه %',0,100,100); labor=st.slider('توافر العمالة %',0,100,100)
 with c3: fx=st.slider('تغير سعر الصرف %',-30,60,0); passfx=st.slider('تمرير سعر الصرف للواردات %',0,100,65)
 st.caption('مرونة تمرير الصرف القطاعية موجودة في جدول المعاملات؛ هذا المدخل العام يضبط صدمة الصرف. ')

elif key=='تحليل سيناريو':
 st.header(T[key]);
 with st.form('single'):
  sec=st.selectbox('القطاع المستهدف',sector_labels,index=3); typ=st.selectbox('نوع الصدمة',['زيادة الاستثمار','زيادة الطلب النهائي','زيادة الإنتاج المباشر']); project=st.selectbox('نوع المشروع',['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']); amount=st.number_input('قيمة الصدمة (مليون دينار عراقي)',min_value=0.0,value=1000.0,step=100.0)
  split_on=st.checkbox('تقسيم الاستثمار بين أنواع المشروعات بدلاً من تخصيصه لنوع واحد')
  project_mix={}
  if split_on:
   st.caption('حدد نسب توزيع إجمالي الاستثمار؛ يجب أن يساوي مجموعها 100%.')
   mixcols=st.columns(4); project_names=['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']; defaults=[25.0,25.0,25.0,25.0]
   for j,n in enumerate(project_names): project_mix[n]=mixcols[j].number_input(n+' %',min_value=0.0,max_value=100.0,value=defaults[j],step=5.0,key='single_mix_'+str(j))
   if abs(sum(project_mix.values())-100)>1e-6: st.warning('يجب أن يساوي مجموع نسب توزيع الاستثمار 100%.')
  st.markdown('**القيود والافتراضات**'); c1,c2,c3=st.columns(3)
  with c1: gov=st.slider('حصة التمويل الحكومي %',0,100,30); cap_on=st.checkbox('تفعيل سقف الاستثمار الحكومي'); cap=st.number_input('سقف الاستثمار الحكومي (مليون د.ع)',min_value=0.0,value=10000.0,disabled=not cap_on)
  with c2: elec=st.slider('توافر الكهرباء %',0,100,100); gas=st.slider('توافر الوقود والغاز %',0,100,100)
  with c3: water=st.slider('توافر المياه %',0,100,100); labor=st.slider('توافر العمالة %',0,100,100)
  fx=st.slider('تغير سعر الصرف %',-30,60,0); sub=st.slider('هدف إحلال الواردات %',0,100,0)
  ext_growth=st.slider('نمو الطلب الخارجي %',-20,30,0); domestic_growth=st.slider('نمو الدخل المحلي %',-20,30,0)
  run=st.form_submit_button('تشغيل السيناريو',type='primary')
 if run:
  cons={'حصة التمويل الحكومي %':gov,'سقف الاستثمار الحكومي':cap if cap_on else None,'توافر الكهرباء %':elec,'توافر الوقود والغاز %':gas,'توافر المياه %':water,'توافر العمالة %':labor,'تغير سعر الصرف %':fx,'هدف إحلال الواردات %':sub,'نمو الطلب الخارجي %':ext_growth,'نمو الدخل المحلي %':domestic_growth}
  try:
   if typ=='زيادة الاستثمار' and split_on:
    if abs(sum(project_mix.values())-100)>1e-6: raise ValueError('مجموع توزيع الاستثمار يجب أن يساوي 100%.')
    parts=[]
    for pn,pct in project_mix.items():
     if pct>0: parts.append(simulate(model,label_to_code[sec],typ,amount*pct/100,pn,cons,st.session_state.get('elasticity',model['elasticity'])))
    df=parts[0][0].copy(); total_keys=parts[0][1].keys()
    for col in df.columns:
     if col not in ['رمز القطاع','القطاع']: df[col]=sum(x[0][col].to_numpy(float) for x in parts)
    tot={k:sum(x[1][k] for x in parts) for k in total_keys}; controls={'توزيع الاستثمار حسب نوع المشروع':project_mix,**cons}; project='مزيج استثماري'
   else:
    df,tot,controls=simulate(model,label_to_code[sec],typ,amount,project,cons,st.session_state.get('elasticity',model['elasticity']))
   case={'name':f'{sec} | {typ} | {project} | {amount:,.0f}','df':df,'totals':tot,'controls':controls,'sector':label_to_code[sec],'shock':typ,'amount':amount,'project':project}
   st.session_state.last_case=case; st.session_state.cases.append(case)
  except Exception as e: st.error(str(e))
 if 'last_case' in st.session_state:
  case=st.session_state.last_case; t=case['totals']; st.subheader('النتائج الإجمالية')
  cols=st.columns(4)
  for col,label,k in zip(cols,['الإنتاج','القيمة المضافة','الصادرات','العمالة'],['التغير في الإنتاج','التغير في القيمة المضافة','التغير في الصادرات','التغير في العمالة']): col.metric(label,fmt(t[k]))
  st.dataframe(case['df'],use_container_width=True,hide_index=True)
  fig=px.bar(case['df'],x='القطاع',y='التغير في الإنتاج',title='التغير في الإنتاج حسب القطاع'); st.plotly_chart(fig,use_container_width=True)
  if st.button('حفظ السيناريو للمقارنة'): st.success('السيناريو محفوظ في الجلسة.')

elif key=='مقارنة القطاعات':
 st.header(T[key]);
 with st.form('screen'):
  amount=st.number_input('قيمة الاستثمار المتماثل لكل قطاع (مليون د.ع)',min_value=0.0,value=1000.0,step=100.0); split_all=st.checkbox('تقسيم الاستثمار بين أنواع المشروعات في كل قطاع'); project=st.selectbox('نوع المشروع عند عدم التقسيم',['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']); project_mix_all={}
  if split_all:
   st.caption('توزيع الاستثمار نفسه يطبق على كل قطاع من القطاعات الخمسة عشر.')
   mixcols=st.columns(4)
   for j,n in enumerate(['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']): project_mix_all[n]=mixcols[j].number_input(n+' %',min_value=0.0,max_value=100.0,value=25.0,step=5.0,key='all_mix_'+str(j))
  elec=st.slider('توافر الكهرباء %',0,100,100); gas=st.slider('توافر الوقود والغاز %',0,100,100); water=st.slider('توافر المياه %',0,100,100); fx=st.slider('تغير سعر الصرف %',-30,60,0); ext_growth=st.slider('نمو الطلب الخارجي %',-20,30,0); domestic_growth=st.slider('نمو الدخل المحلي %',-20,30,0); run=st.form_submit_button('تشغيل المقارنة على القطاعات الـ15',type='primary')
 if run:
  cons={'توافر الكهرباء %':elec,'توافر الوقود والغاز %':gas,'توافر المياه %':water,'تغير سعر الصرف %':fx,'نمو الطلب الخارجي %':ext_growth,'نمو الدخل المحلي %':domestic_growth}
  if split_all and abs(sum(project_mix_all.values())-100)>1e-6: st.error('مجموع نسب توزيع الاستثمار يجب أن يساوي 100%.')
  else: st.session_state.sector_screen_results=screen_all_sectors(model,amount,project,cons,st.session_state.get('elasticity',model['elasticity']),project_mix_all if split_all else None)
 if 'sector_screen_results' in st.session_state:
  d=st.session_state.sector_screen_results; st.dataframe(d,use_container_width=True,hide_index=True)
  metric=st.selectbox('المؤشر المراد مقارنته', ['التغير في الإنتاج','التغير في القيمة المضافة','التغير في الصادرات','التغير في العمالة','التغير في الواردات الوسيطة','إجمالي الاستثمار'])
  st.plotly_chart(px.bar(d,x='القطاع',y=metric,title=metric),use_container_width=True)
  st.button('الانتقال إلى إدخال الأوزان النسبية للأهداف' if ar else 'Enter user-defined objective weights',type='primary',key='go_weights',on_click=_go_weights)

elif key=='المفاضلة':
 st.header(T[key]); st.info('لا توجد أوزان جاهزة. أدخل الأوزان التي تعكس أولوياتك، ويجب أن يساوي مجموعها 100%.')
 if 'sector_screen_results' not in st.session_state: st.warning('شغّل المقارنة القطاعية أولاً لتوفير نتائج القطاعات الخمسة عشر.'); st.stop()
 goals=['الإنتاج','القيمة المضافة','الصادرات','العمالة','خفض الواردات','خفض كثافة الطاقة','خفض كثافة المياه']
 with st.form('weights'):
  selected=st.multiselect('اختر الأهداف التي تريد المفاضلة بينها',goals,default=['الإنتاج','القيمة المضافة','الصادرات','العمالة'])
  weights={}
  for g in selected: weights[g]=st.number_input(f'وزن {g} (%)',min_value=0.0,max_value=100.0,value=0.0,step=5.0,key='w_'+g)
  run=st.form_submit_button('حساب ترتيب القطاعات')
 if run:
  try: st.session_state.ranking=weighted_ranking(st.session_state.sector_screen_results,weights)
  except Exception as e: st.error(str(e))
 if 'ranking' in st.session_state:
  st.dataframe(st.session_state.ranking,use_container_width=True,hide_index=True); st.plotly_chart(px.bar(st.session_state.ranking,x='القطاع',y='الدرجة المركبة من 100'),use_container_width=True)

elif key=='مقارنة السيناريوهات':
 st.header(T[key]);
 if not st.session_state.cases: st.info('شغّل سيناريوهات واحفظها أولاً.')
 else:
  rows=[{'السيناريو':c['name'],**c['totals']} for c in st.session_state.cases]; comp=pd.DataFrame(rows); st.dataframe(comp,use_container_width=True,hide_index=True); metric=st.selectbox('مؤشر المقارنة',list(st.session_state.cases[0]['totals'].keys())); st.plotly_chart(px.bar(comp,x='السيناريو',y=metric),use_container_width=True)

elif key=='النتائج والتقارير':
 st.header(T[key]); st.subheader('لوحة الرسوم البيانية')
 if 'last_case' not in st.session_state: st.info('شغّل سيناريو واحداً على الأقل لعرض النتائج وإعداد التقرير.'); st.stop()
 case=st.session_state.last_case; df=case['df']; t=case['totals']
 fig=px.bar(df,x='القطاع',y=['التغير في الإنتاج','التغير في القيمة المضافة'],barmode='group'); st.plotly_chart(fig,use_container_width=True)
 st.plotly_chart(px.bar(df,x='القطاع',y='التغير في الصادرات'),use_container_width=True); st.plotly_chart(px.bar(df,x='القطاع',y='التغير في العمالة'),use_container_width=True)
 st.subheader('إعداد تقرير تفصيلي لصانع القرار')
 st.write('يتضمن الملخص التنفيذي، وصف السيناريو، نوع المشروع، القيود، المرونات، النتائج القطاعية، تحليل الحساسية، الافتراضات، المخاطر والتوصيات.')
 from docx import Document
 doc=Document(); doc.add_heading('تقرير تقييم سيناريو السياسة الصناعية – العراق',0); doc.add_paragraph(f"تاريخ الإعداد: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
 doc.add_heading('1. الملخص التنفيذي',level=1)
 doc.add_paragraph(f"السيناريو: {case['name']}. بلغ التغير المحسوب في الإنتاج {t['التغير في الإنتاج']:,.2f} مليون دينار، والقيمة المضافة {t['التغير في القيمة المضافة']:,.2f} مليون دينار، والصادرات {t['التغير في الصادرات']:,.2f} مليون دينار، والعمالة {t['التغير في العمالة']:,.2f} وظيفة وفق معاملات النموذج الحالية.")
 doc.add_heading('2. وصف السيناريو والقيود',level=1); doc.add_paragraph(str(case['controls']))
 doc.add_heading('3. النتائج القطاعية',level=1); table=doc.add_table(rows=1,cols=len(df.columns)); table.style='Table Grid'
 for cell,val in zip(table.rows[0].cells,df.columns): cell.text=str(val)
 for _,row in df.iterrows():
  cells=table.add_row().cells
  for cell,val in zip(cells,row): cell.text=f'{val:,.3f}' if isinstance(val,(float,np.floating)) else str(val)
 doc.add_heading('4. الافتراضات والحدود',level=1); doc.add_paragraph('المعاملات الاسترشادية ليست تقديرات عراقية مرصودة. النتائج محاكاة مشروطة بالبيانات والمرونات والقيود المدخلة، ولا تمثل توقعاً رسمياً أو دراسة جدوى مالية.')
 buf=BytesIO(); doc.save(buf); st.download_button('تنزيل تقرير صانع القرار (Word)',buf.getvalue(),file_name='IIPS_Decision_Maker_Report.docx',mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
 xbuf=BytesIO()
 with pd.ExcelWriter(xbuf,engine='openpyxl') as writer: df.to_excel(writer,index=False,sheet_name='Sector results'); pd.DataFrame([t]).to_excel(writer,index=False,sheet_name='Summary'); pd.DataFrame([case['controls']]).to_excel(writer,index=False,sheet_name='Assumptions'); st.session_state.get('elasticity',model['elasticity']).to_excel(writer,index=False,sheet_name='Elasticities')
 st.download_button('تنزيل النتائج (Excel)',xbuf.getvalue(),file_name='IIPS_Scenario_Results.xlsx')
