from pathlib import Path
p=Path('app.py'); s=p.read_text()
s=s.replace("page=st.sidebar.radio('القائمة الرئيسية' if ar else 'Main menu',list(T.values()))", "page=st.sidebar.radio('القائمة الرئيسية' if ar else 'Main menu',list(T.values()),key='nav_page')")
s=s.replace("st.session_state.screen=screen_all_sectors(model,amount,project,cons,st.session_state.get('elasticity',model['elasticity']))", "st.session_state.sector_screen_results=screen_all_sectors(model,amount,project,cons,st.session_state.get('elasticity',model['elasticity']))")
s=s.replace("if 'screen' in st.session_state:\n  d=st.session_state.screen", "if 'sector_screen_results' in st.session_state:\n  d=st.session_state.sector_screen_results")
s=s.replace("if 'screen' not in st.session_state: st.warning('شغّل المقارنة القطاعية أولاً لتوفير نتائج القطاعات الخمسة عشر.'); st.stop()", "if 'sector_screen_results' not in st.session_state: st.warning('شغّل المقارنة القطاعية أولاً لتوفير نتائج القطاعات الخمسة عشر.'); st.stop()")
s=s.replace("st.session_state.ranking=weighted_ranking(st.session_state.screen,weights)", "st.session_state.ranking=weighted_ranking(st.session_state.sector_screen_results,weights)")
# Add link button to comparison page after chart
needle="  st.plotly_chart(px.bar(d,x='القطاع',y=metric,title=metric),use_container_width=True)"
repl=needle+"\n  if st.button('الانتقال إلى إدخال الأوزان النسبية للأهداف' if ar else 'Enter user-defined objective weights',type='primary',key='go_weights'):\n   st.session_state.nav_page=T['المفاضلة']; st.rerun()"
s=s.replace(needle,repl)
# Replace single scenario form fields with allocation section and execution logic
old="""  sec=st.selectbox('القطاع المستهدف',sector_labels,index=3); typ=st.selectbox('نوع الصدمة',['زيادة الاستثمار','زيادة الطلب النهائي','زيادة الإنتاج المباشر']); project=st.selectbox('نوع المشروع',['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']); amount=st.number_input('قيمة الصدمة (مليون دينار عراقي)',min_value=0.0,value=1000.0,step=100.0)"""
new="""  sec=st.selectbox('القطاع المستهدف',sector_labels,index=3); typ=st.selectbox('نوع الصدمة',['زيادة الاستثمار','زيادة الطلب النهائي','زيادة الإنتاج المباشر']); project=st.selectbox('نوع المشروع',['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']); amount=st.number_input('قيمة الصدمة (مليون دينار عراقي)',min_value=0.0,value=1000.0,step=100.0)
  split_on=st.checkbox('تقسيم الاستثمار بين أنواع المشروعات بدلاً من تخصيصه لنوع واحد')
  project_mix={}
  if split_on:
   st.caption('حدد نسب توزيع إجمالي الاستثمار؛ يجب أن يساوي مجموعها 100%.')
   mixcols=st.columns(4); project_names=['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']; defaults=[25.0,25.0,25.0,25.0]
   for j,n in enumerate(project_names): project_mix[n]=mixcols[j].number_input(n+' %',min_value=0.0,max_value=100.0,value=defaults[j],step=5.0,key='single_mix_'+str(j))
   if abs(sum(project_mix.values())-100)>1e-6: st.warning('يجب أن يساوي مجموع نسب توزيع الاستثمار 100%.')"""
s=s.replace(old,new)
old=""" if run:
  cons={'حصة التمويل الحكومي %':gov,'سقف الاستثمار الحكومي':cap if cap_on else None,'توافر الكهرباء %':elec,'توافر الوقود والغاز %':gas,'توافر المياه %':water,'توافر العمالة %':labor,'تغير سعر الصرف %':fx,'هدف إحلال الواردات %':sub,'نمو الطلب الخارجي %':ext_growth,'نمو الدخل المحلي %':domestic_growth}
  try:
   df,tot,controls=simulate(model,label_to_code[sec],typ,amount,project,cons,st.session_state.get('elasticity',model['elasticity']))
   case={'name':f'{sec} | {typ} | {project} | {amount:,.0f}','df':df,'totals':tot,'controls':controls,'sector':label_to_code[sec],'shock':typ,'amount':amount,'project':project}
   st.session_state.last_case=case; st.session_state.cases.append(case)
  except Exception as e: st.error(str(e))"""
new=""" if run:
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
  except Exception as e: st.error(str(e))"""
s=s.replace(old,new)
# cross sector investment mix interface and aggregation through engine function
old="""  amount=st.number_input('قيمة الاستثمار المتماثل لكل قطاع (مليون د.ع)',min_value=0.0,value=1000.0,step=100.0); project=st.selectbox('نوع المشروع',['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']); elec=st.slider('توافر الكهرباء %',0,100,100); gas=st.slider('توافر الوقود والغاز %',0,100,100); water=st.slider('توافر المياه %',0,100,100); fx=st.slider('تغير سعر الصرف %',-30,60,0); ext_growth=st.slider('نمو الطلب الخارجي %',-20,30,0); domestic_growth=st.slider('نمو الدخل المحلي %',-20,30,0); run=st.form_submit_button('تشغيل المقارنة على القطاعات الـ15',type='primary')"""
new="""  amount=st.number_input('قيمة الاستثمار المتماثل لكل قطاع (مليون د.ع)',min_value=0.0,value=1000.0,step=100.0); split_all=st.checkbox('تقسيم الاستثمار بين أنواع المشروعات في كل قطاع'); project=st.selectbox('نوع المشروع عند عدم التقسيم',['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']); project_mix_all={}
  if split_all:
   st.caption('توزيع الاستثمار نفسه يطبق على كل قطاع من القطاعات الخمسة عشر.')
   mixcols=st.columns(4)
   for j,n in enumerate(['مشروع جديد','تحديث مشروع قائم','إعادة تأهيل','توسعة مشروع قائم']): project_mix_all[n]=mixcols[j].number_input(n+' %',min_value=0.0,max_value=100.0,value=25.0,step=5.0,key='all_mix_'+str(j))
  elec=st.slider('توافر الكهرباء %',0,100,100); gas=st.slider('توافر الوقود والغاز %',0,100,100); water=st.slider('توافر المياه %',0,100,100); fx=st.slider('تغير سعر الصرف %',-30,60,0); ext_growth=st.slider('نمو الطلب الخارجي %',-20,30,0); domestic_growth=st.slider('نمو الدخل المحلي %',-20,30,0); run=st.form_submit_button('تشغيل المقارنة على القطاعات الـ15',type='primary')"""
s=s.replace(old,new)
s=s.replace("""  cons={'توافر الكهرباء %':elec,'توافر الوقود والغاز %':gas,'توافر المياه %':water,'تغير سعر الصرف %':fx,'نمو الطلب الخارجي %':ext_growth,'نمو الدخل المحلي %':domestic_growth}
  st.session_state.sector_screen_results=screen_all_sectors(model,amount,project,cons,st.session_state.get('elasticity',model['elasticity']))""", """  cons={'توافر الكهرباء %':elec,'توافر الوقود والغاز %':gas,'توافر المياه %':water,'تغير سعر الصرف %':fx,'نمو الطلب الخارجي %':ext_growth,'نمو الدخل المحلي %':domestic_growth}
  if split_all and abs(sum(project_mix_all.values())-100)>1e-6: st.error('مجموع نسب توزيع الاستثمار يجب أن يساوي 100%.')
  else: st.session_state.sector_screen_results=screen_all_sectors(model,amount,project,cons,st.session_state.get('elasticity',model['elasticity']),project_mix_all if split_all else None)""")
p.write_text(s)
