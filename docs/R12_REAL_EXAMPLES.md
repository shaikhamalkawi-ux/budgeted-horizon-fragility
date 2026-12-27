# Two real-data walkthroughs for non-specialists (R12)

[Open the live application and select a historical example](https://shaikhamalkawi-ux.github.io/budgeted-horizon-fragility/certification.html#real-examples).

These walkthroughs use frozen December 2023 U.S. EIA generator cohorts and a 24-month registry follow-up. They reproduce already-reported R11/R12 examples, not new prospective audits or a manuscript revision.

## Example 1 — protect the audit budget (R12 Section IV-D)
Two fixed review plans, independent budgeted horizon fragility (BHF-I) and the ratio review rule, each select 98 records. The definite registry-late capacity captured is 25,378.9 MW and 22,452.5 MW, respectively. Of 50 unresolved records, only eight affect this signed contrast. The actual sharp paired range is [1,799.6, 3,526.4] MW; its width is 1,726.8 MW.

Select **15 cost units**, **one allowed inconclusive attempt**. The precomputed exact failure-robust scenario allocates five attempts for cost 15. Its guarantee is 812.9 MW width reduction (47.1%); the worst-case remaining width is 913.9 MW. The decision-coefficient/cost and perfect-success optimized plans guarantee 777.8 MW; capacity/cost guarantees 0 MW. A different budget or failure cap selects a different row of the frozen scenario ledger. This narrows the estimate; it is not needed to establish the already-positive sign.

## Example 2 — know when to stop (R12 Sections IV-A and IV-C)
Independent integrated horizon fragility (IHFI-I) and logistic also each select 98 records. Definite registry-late captured capacity is 27,514.9 versus 24,534.6 MW. Only three of 50 unresolved records influence this comparison. The paired range [2,406.3, 2,980.3] MW remains strictly positive under every unrestricted binary completion. Its width is 574 MW.

A practitioner who only needs the direction can stop: the conditional fixed comparison is certified at zero additional audit cost. If tighter estimation is required, the same 15-unit, one-failure scenario guarantees 374 MW of width reduction (200 MW maximum remaining). This is not statistical or causal superiority.

## Four simple steps

1. Choose either historical example. The app displays the data, the comparison, the width and the reason for the decision.
2. Change the budget or allowed inconclusive attempts. Compare the four methods and the remaining width. These are the original modeled aggregate scenario results, not live measurements.
3. **Inspect recorded bounds** loads only the nonzero public numerical weights and the definite-late signed offset. Genuine unresolved outcomes are unavailable, and cannot be changed. Cost and probability inputs are placeholders (1 and 0.5); no private identifiers or per-record original costs are republished.
4. **Practise an audit** makes an independent training-only copy of the same weights, at one hypothetical unit per attempt. Try response 0 (not registry-late), 1 (registry-late), or Inconclusive. This is a hypothetical teaching exercise: it neither imputes missing historical outcomes nor changes the fixed scenario table. JSON exports explicitly identify the historical-bounds or hypothetical-practice mode. To use your own observations, choose a synthetic preset or enter your own CSV in the existing calculator.

A positive range throughout means A is better for this fixed measure; a negative range throughout means B is better. A range including zero does not certify a strict winner. A width reduction is not a guarantee of a strict winner.

## شرح بالعربية

- المثال الأول: اختر ميزانية 15 وحدة وفشل محاولة واحدة. التطبيق يوضح أن الخطة الرياضية تضمن تقليص عدم اليقين بمقدار 812.9 ميغاواط بدلًا من صفر وفق قاعدة السعة/التكلفة.
- المثال الثاني: أدنى فرق 2,406.3 ميغاواط لصالح الخطة الأولى. لهذا لا يلزم تدقيق إضافي إذا كان المطلوب فقط معرفة أي الخطتين أفضل وفق المقابل الثابت.
- زر Inspect recorded bounds يعرض حدود البيانات الحقيقية دون افتراض نتائج مفقودة. زر Practise an audit يفتح نسخة تدريبية بنتائج وتكاليف افتراضية، ولا يغير نتائج البحث.
- غير المتخصص لا يحتاج إلى البرمجة أو المعادلات؛ يختار المثال والميزانية وعدد المحاولات الفاشلة ويقرأ النتيجة.

## Evidence and verification

- [Published scenario ledger](../r11/release/results/R11_robust_audit_scenarios.csv): six rows per worked example (two budgets, three caps).
- [Public cohort](../ctc-v0.13.0/data/eia_r12/cohort_2023_24.csv) and [reference contrasts](../ctc-v0.13.0/data/eia_r12/reference_contrasts.csv): source of all coefficients, observed offsets and bounds.
- [Data provenance](../ctc-v0.13.0/data/eia_r12/README.md). Data are registry outcomes, not operator-confirmed commissioning dates. The audit costs and failures are scenarios, not measured labor or field inspections. The original R12 results, eight-page manuscript and pinned v0.13.0 archive remain unchanged.
- Run `node docs/test-certification-walkthroughs.js` from the repository root. It verifies both public-cohort contrasts, every one of the 12 frozen scenario rows, all UI filters, real-bounds lock, practice responses and export provenance. The prior functional and 3,300 exhaustive browser-batch tests are still available with `node ctc-v0.13.0/code/test_app_node.js docs/certification.html`.

No Zenodo or DOI publication is made; that step is deferred until paper acceptance.
