# Iraq Industrial Policy Simulator (IIPS) — Prototype v0.1

## العربية

هذه نسخة أولية قابلة للتشغيل محلياً من منصة تدريبية ثنائية اللغة (العربية/الإنجليزية)، مبنية على مصنف Excel المرجعي:
`Iraq_Industrial_Policy_Simulation_Investment_Reconciled.xlsx`

### ما الذي تم الحفاظ عليه؟
- القطاعات الخمسة عشر وأسماؤها ورموزها.
- مصفوفة المدخلات الوسيطة A من ورقة `مصفوفة_A_للنموذج`.
- مصفوفة توزيع الاستثمار B من ورقة `مزيج_الاستثمار`.
- معاملات القيمة المضافة والصادرات والواردات والعمالة والاستثمار من `معاملات_ومضاعفات`.
- الإنتاج الأساسي من `الخط_الأساسي`.
- منطق سيناريوهات ورقة `محاكاة_تفاعلية`:
  1. زيادة الاستثمار: `ΔF = B[:,j] × الاستثمار`.
  2. زيادة الإنتاج المباشر: صدمة الطلب النهائي للقطاع المختار = هدف زيادة الإنتاج ÷ العنصر القطري `L[j,j]`.
  3. زيادة الطلب النهائي: توضع الصدمة في القطاع المختار مباشرة.
- حساب الإنتاج: `ΔX = L × ΔF`.
- حساب القيمة المضافة والصادرات والواردات والعمالة والاستثمار التابع باستخدام المعاملات القطاعية في المصنف.

### ملاحظة فنية مهمة
في ملف Excel، خلايا مصفوفة ليونتيف هي صيغ مرتبطة بورقة حساب داخلية، ولا تتوفر لها قيم مخزنة عند القراءة البرمجية. لذلك يعيد التطبيق حساب:
`L = inverse(I - A)`
باستخدام مصفوفة A نفسها الموجودة في المصنف. هذه هي الطريقة الرياضية القياسية المكافئة، ويجب إجراء اختبار مصالحة نهائي في Excel/LibreOffice قبل اعتماد التطبيق رسمياً.

### التشغيل على Windows
1. ثبّت Python 3.10 أو أحدث.
2. فك ضغط الحزمة في مجلد.
3. انقر مرتين على `Run_IIPS_Windows.bat`.
4. انتظر تثبيت المتطلبات وفتح المتصفح على عنوان محلي يعرضه Streamlit.

### التشغيل على macOS / Linux
```bash
chmod +x run_iips_mac_linux.sh
./run_iips_mac_linux.sh
```

### الويب والكمبيوتر
النسخة الحالية تطبيق ويب محلي متجاوب يعمل على متصفح الكمبيوتر. يمكن استضافته لاحقاً على خادم داخلي أو سحابي. ولتقديمه كتطبيق سطح مكتب مستقل (EXE/MSI) نحتاج مرحلة تغليف إضافية واختبارها على Windows؛ لم يتم ادعاء إنشاء ملف تنفيذي في هذه النسخة.

### الوظائف الموجودة
- لوحة معلومات.
- محاكاة الاستثمار / الإنتاج المباشر / الطلب النهائي.
- نتائج قطاعية وإجمالية ورسوم بيانية.
- حفظ سيناريوهات داخل جلسة المستخدم ومقارنتها.
- عرض بيانات القطاعات ومصفوفات A وB وL.
- أدوات تدريب أولية للطاقة والموارد والحوافز وإحلال الواردات والتصدير والمفاضلة والمحاكاة الديناميكية.
- تنزيل نتائج السيناريو إلى Excel.

### حدود النسخة التجريبية
أدوات السياسة الجديدة معروضة كتمارين تدريبية منفصلة، وليست كلها مقيدة أو مدمجة تلقائياً داخل حل ليونتيف. كما أن بعض معاملات المصنف موسومة بأنها معيارية أو افتراضية. لا تستخدم النتائج كتوقعات رسمية أو لتخصيص موازنة قبل تدقيق البيانات والمعاملات.

---

## English

This is a runnable local bilingual (Arabic/English) training prototype based on the supplied Excel workbook.

### Preserved model logic
- 15 sectors and sector identifiers.
- Intermediate input matrix A.
- Investment allocation matrix B.
- Value-added, export, import, employment and investment coefficients.
- Baseline sector output.
- Three scenario types matching the Excel simulation sheet:
  - Investment increase: `ΔF = B[:,j] × investment shock`.
  - Direct output increase: selected-sector final-demand shock = target output increase / `L[j,j]`.
  - Final-demand increase: full shock placed in the selected sector.
- Output response: `ΔX = L × ΔF`.
- Derived indicators use the workbook's sector coefficients.

### Technical note
The workbook's Leontief inverse cells are formulas linked to an internal calculation sheet and do not contain cached values readable by the app. The app therefore recomputes `L = inverse(I - A)` from the exact A matrix in the workbook. Reconciliation against Excel/LibreOffice is required before formal deployment.

### Run
- Windows: double-click `Run_IIPS_Windows.bat`.
- macOS/Linux: run `./run_iips_mac_linux.sh`.
- Requires Python 3.10+.

The current build is a responsive local web app. Hosting and native Windows desktop packaging are subsequent deployment steps.

### Limitations
New policy tools are currently training exercises, not fully integrated constraints in the Leontief engine. Some workbook coefficients are benchmark/hypothetical. Do not treat outputs as official forecasts.
