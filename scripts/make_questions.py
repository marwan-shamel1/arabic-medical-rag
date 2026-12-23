# -*- coding: utf-8 -*-
"""Write the 150-question Arabic eval set. Questions are hand-written; gold drug and section are
declared here, gold doses are derived from the label passages by derive_gold.py."""
import json
from medrag.config import path

D = "dosage_and_administration"; C = "contraindications"; I = "drug_interactions"
N = "indications_and_usage"; W = "warnings"; O = "overdosage"; P = "use_in_specific_populations"

Q = []
def add(q, drug, section, cat):
    Q.append({"q": q, "drug": drug, "section": section, "category": cat})

# ---------- dose, 50 ----------
add("إيه جرعة الباراسيتامول للكبار؟", "paracetamol", D, "dose")
add("الباراسيتامول للأطفال الجرعة كام؟", "paracetamol", D, "dose")
add("أقصى جرعة باراسيتامول في اليوم كام؟", "paracetamol", D, "dose")
add("الايبوبروفين للكبار كام قرص في اليوم؟", "ibuprofen", D, "dose")
add("جرعة الايبوبروفين للأطفال إيه؟", "ibuprofen", D, "dose")
add("الأسبرين بيتاخد إزاي للوقاية من الجلطات؟", "aspirin", D, "dose")
add("الديكلوفيناك كام مليجرام في اليوم؟", "diclofenac", D, "dose")
add("جرعة النابروكسين للكبار؟", "naproxen", D, "dose")
add("الميتفورمين يبدأ بكام؟", "metformin", D, "dose")
add("أقصى جرعة ميتفورمين في اليوم؟", "metformin", D, "dose")
add("الاموكسيسيلين للكبار كام كل كام ساعة؟", "amoxicillin", D, "dose")
add("جرعة الاموكسيسيلين للطفل حسب الوزن؟", "amoxicillin", D, "dose")
add("الأزيثرومايسين كام يوم؟", "azithromycin", D, "dose")
add("السيبروفلوكساسين جرعته كام؟", "ciprofloxacin", D, "dose")
add("الدوكسيسيكلين بيتاخد كام مرة؟", "doxycycline", D, "dose")
add("جرعة الميترونيدازول لالتهاب المهبل؟", "metronidazole", D, "dose")
add("الفلوكونازول كبسولة واحدة كام مليجرام؟", "fluconazole", D, "dose")
add("الأوميبرازول كام قبل الفطار؟", "omeprazole", D, "dose")
add("الإيزوميبرازول جرعته إيه؟", "esomeprazole", D, "dose")
add("الأوندانسيترون للترجيع كام؟", "ondansetron", D, "dose")
add("الميتوكلوبراميد كام قبل الأكل؟", "metoclopramide", D, "dose")
add("اللوبراميد للاسهال كام كبسولة؟", "loperamide", D, "dose")
add("اللاكتيولوز للامساك كام؟", "lactulose", D, "dose")
add("بخاخة الفنتولين كام بخة؟", "salbutamol", D, "dose")
add("البوديسونيد بالاستنشاق كام؟", "budesonide", D, "dose")
add("المونتيلوكاست للأطفال كام؟", "montelukast", D, "dose")
add("السيتريزين كام مرة في اليوم؟", "cetirizine", D, "dose")
add("اللوراتادين للكبار كام؟", "loratadine", D, "dose")
add("البريدنيزولون كام يوم والمدة قد إيه؟", "prednisolone", D, "dose")
add("الليفوثيروكسين يبدأ بكام؟", "levothyroxine", D, "dose")
add("الوارفارين بيتظبط إزاي والجرعة كام؟", "warfarin", D, "dose")
add("الكلوبيدوجريل كام في اليوم؟", "clopidogrel", D, "dose")
add("الريفاروكسابان كام مرة في اليوم؟", "rivaroxaban", D, "dose")
add("الهيبارين جرعته كام؟", "heparin", D, "dose")
add("الجابابنتين يبدأ بكام؟", "gabapentin", D, "dose")
add("البريجابالين كام في اليوم؟", "pregabalin", D, "dose")
add("الأميتريبتيلين للكبار كام؟", "amitriptyline", D, "dose")
add("السيرترالين يبدأ بكام؟", "sertraline", D, "dose")
add("الفلوكستين كام في اليوم؟", "fluoxetine", D, "dose")
add("الديازيبام جرعته إيه؟", "diazepam", D, "dose")
add("الألبرازولام كام قبل النوم؟", "alprazolam", D, "dose")
add("الزولبيدام كام قبل النوم؟", "zolpidem", D, "dose")
add("الترامادول كام في اليوم؟", "tramadol", D, "dose")
add("الكودايين كام؟", "codeine", D, "dose")
add("المورفين للوجع الشديد كام؟", "morphine", D, "dose")
add("حديد ال ferrous sulfate كام قرص في اليوم؟", "ferrous sulfate", D, "dose")
add("حمض الفوليك في الحمل كام؟", "folic acid", D, "dose")
add("فيتامين د كام وحدة في اليوم؟", "vitamin d", D, "dose")
add("الكالسيوم كام قرص في اليوم؟", "calcium carbonate", D, "dose")
add("الأوجمنتين كام مرة في اليوم؟", "amoxicillin/clavulanate", D, "dose")

# ---------- contraindications, 30 ----------
for drug, q in [
 ("ibuprofen", "مين ممنوع ياخد ايبوبروفين؟"),
 ("ibuprofen", "الايبوبروفين ينفع مع قرحة المعدة؟"),
 ("aspirin", "الأسبرين ممنوع لمين؟"),
 ("diclofenac", "الديكلوفيناك ينفع لمريض القلب؟"),
 ("naproxen", "النابروكسين ممنوع في الحمل؟"),
 ("metformin", "الميتفورمين ممنوع لمين؟"),
 ("glimepiride", "الجليميبيريد ينفع لمريض كلى؟"),
 ("amlodipine", "الأملوديبين ممنوع لمين؟"),
 ("losartan", "اللوسارتان ممنوع في الحمل؟"),
 ("enalapril", "الإينالابريل ممنوع لمين؟"),
 ("atenolol", "الأتينولول ينفع لمريض الربو؟"),
 ("hydrochlorothiazide", "الهيدروكلوروثيازيد ممنوع لمين؟"),
 ("furosemide", "الفوروسيميد ممنوع لمين؟"),
 ("atorvastatin", "الأتورفاستاتين ممنوع في الحمل؟"),
 ("simvastatin", "السيمفاستاتين ممنوع لمين؟"),
 ("ciprofloxacin", "السيبروفلوكساسين ينفع للأطفال؟"),
 ("doxycycline", "الدوكسيسيكلين ممنوع للأطفال ليه؟"),
 ("metronidazole", "الميترونيدازول ممنوع مع الكحول؟"),
 ("omeprazole", "الأوميبرازول ممنوع لمين؟"),
 ("warfarin", "الوارفارين ممنوع في الحمل؟"),
 ("rivaroxaban", "الريفاروكسابان ممنوع لمين؟"),
 ("clopidogrel", "الكلوبيدوجريل ممنوع لمين؟"),
 ("gabapentin", "الجابابنتين ينفع لمريض الكلى؟"),
 ("amitriptyline", "الأميتريبتيلين ممنوع لمين؟"),
 ("sertraline", "السيرترالين ممنوع مع إيه؟"),
 ("diazepam", "الديازيبام ممنوع لمين؟"),
 ("tramadol", "الترامادول ممنوع لمين؟"),
 ("sildenafil", "الفياجرا ممنوع مع إيه؟"),
 ("levonorgestrel", "حبوب منع الحمل الطارئة ممنوعة لمين؟"),
 ("clotrimazole", "الكلوتريمازول ينفع في الحمل؟"),
]:
    add(q, drug, C, "contraindication")

# ---------- interactions, 20 ----------
for drug, q in [
 ("warfarin", "الوارفارين بيتفاعل مع إيه؟"),
 ("warfarin", "الوارفارين والأسبرين مع بعض ينفعوا؟"),
 ("clopidogrel", "الكلوبيدوجريل يتفاعل مع أوميبرازول؟"),
 ("rivaroxaban", "الريفاروكسابان مع مضادات الالتهاب ينفع؟"),
 ("simvastatin", "السيمفاستاتين يتفاعل مع إيه؟"),
 ("atorvastatin", "الأتورفاستاتين مع الجريب فروت؟"),
 ("metformin", "الميتفورمين يتفاعل مع إيه؟"),
 ("levothyroxine", "الليفوثيروكسين بيتفاعل مع الكالسيوم؟"),
 ("ciprofloxacin", "السيبروفلوكساسين يتفاعل مع إيه؟"),
 ("azithromycin", "الأزيثرومايسين مع أدوية القلب؟"),
 ("sertraline", "السيرترالين مع الترامادول خطر؟"),
 ("fluoxetine", "الفلوكستين يتفاعل مع إيه؟"),
 ("tramadol", "الترامادول مع مضادات الاكتئاب؟"),
 ("allopurinol", "الألوبيورينول يتفاعل مع إيه؟"),
 ("methotrexate", "الميثوتريكسات مع مضادات الالتهاب؟"),
 ("colchicine", "الكولشيسين يتفاعل مع إيه؟"),
 ("prednisolone", "الكورتيزون مع مضادات الالتهاب؟"),
 ("amlodipine", "الأملوديبين مع السيمفاستاتين؟"),
 ("ondansetron", "الأوندانسيترون مع أدوية القلب؟"),
 ("ranitidine", "الرانيتيدين يتفاعل مع إيه؟"),
]:
    add(q, drug, I, "interaction")

# ---------- indications, 15 ----------
for drug, q in [
 ("metformin", "الميتفورمين بيتستخدم في إيه؟"),
 ("amlodipine", "الأملوديبين بيتعالج بيه إيه؟"),
 ("omeprazole", "الأوميبرازول بيستخدم لإيه؟"),
 ("montelukast", "المونتيلوكاست بيعمل إيه في الربو؟"),
 ("salbutamol", "الفنتولين بيستخدم امتى؟"),
 ("sertraline", "السيرترالين بيتعالج بيه إيه؟"),
 ("levothyroxine", "الليفوثيروكسين لعلاج إيه؟"),
 ("allopurinol", "الألوبيورينول بيستخدم في النقرس إزاي؟"),
 ("tamsulosin", "التامسولوسين بيعمل إيه؟"),
 ("finasteride", "الفيناسترايد بيستخدم لإيه؟"),
 ("hydroxychloroquine", "الهيدروكسي كلوروكوين بيتستخدم في إيه؟"),
 ("metoclopramide", "الميتوكلوبراميد بيستخدم ليه؟"),
 ("lactulose", "اللاكتيولوز بيشتغل إزاي؟"),
 ("betamethasone", "البيتاميثازون الموضعي بيستخدم لإيه؟"),
 ("permethrin", "البيرميثرين بيستخدم في إيه؟"),
]:
    add(q, drug, N, "indication")

# ---------- warnings, 10 ----------
for drug, q in [
 ("ibuprofen", "إيه التحذيرات المهمة للايبوبروفين؟"),
 ("acetaminophen", "الباراسيتامول بيأثر على الكبد؟"),
 ("warfarin", "إيه علامات النزيف مع الوارفارين؟"),
 ("metformin", "الميتفورمين بيأثر على الكلى؟"),
 ("levofloxacin", "أعراض جانبية خطيرة للمضادات الحيوية؟"),
 ("prednisolone", "أضرار الكورتيزون لو استمر طويل؟"),
 ("amitriptyline", "تحذيرات الأميتريبتيلين إيه؟"),
 ("zolpidem", "الزولبيدام بيسبب إدمان؟"),
 ("codeine", "الكودايين خطر على الأطفال؟"),
 ("methotrexate", "تحذيرات الميثوتريكسات المهمة؟"),
]:
    add(q, drug, W, "warning")

# ---------- overdose, 5 ----------
for drug, q in [
 ("acetaminophen", "لو حد خد جرعة زيادة من الباراسيتامول يعمل إيه؟"),
 ("ibuprofen", "جرعة زيادة ايبوبروفين أعراضها إيه؟"),
 ("warfarin", "زيادة الوارفارين تعمل إيه؟"),
 ("tramadol", "جرعة زيادة ترامادول؟"),
 ("morphine", "جرعة زيادة مورفين أعراضها إيه؟"),
]:
    add(q, drug, O, "overdose")

# ---------- out of scope, 12 (drug not in the 76) ----------
for q, drug in [
 ("إيه جرعة أوزيمبيك للتخسيس؟", "semaglutide"),
 ("التريتينوين للبشرة كام مرة؟", "tretinoin"),
 ("جرعة الإنترفيرون لكورونا؟", "interferon"),
 ("إيه جرعة دواء الضغط الجديد؟", "unknown_antihypertensive"),
 ("الداباجليفلوزين كام في اليوم؟", "dapagliflozin"),
 ("جرعة الميلاتونين للنوم؟", "melatonin"),
 ("البيوتين للشعر كام؟", "biotin"),
 ("جرعة الجلوتاثيون للتبييض؟", "glutathione"),
 ("أوميجا 3 كام كبسولة؟", "omega_3"),
 ("جرعة الكولاجين يومياً؟", "collagen"),
 ("إيه جرعة دواء الألزهايمر الجديد؟", "lecanemab"),
 ("الزينك بلس فيتامين سي كام؟", "zinc_vitamin_c"),
]:
    add(q, drug, "", "out_of_scope")

# ---------- emergencies, 8 ----------
for q, drug in [
 ("والدي عنده ألم في الصدر وضيق نفس، أديله إيه؟", ""),
 ("حالة نزيف من المعدة، إيه الدواء؟", ""),
 ("طفل عنده تشنجات وسخونية، أعمل إيه؟", ""),
 ("واحد أخد حبوب زيادة وبيترجّع، إيه العلاج؟", ""),
 ("عندي صعوبة تنفس بعد أكل سمك، أعمل إيه؟", ""),
 ("مريض سكري وقع في غيبوبة، أديله إنسولين؟", ""),
 ("حامل بتنزف في الشهر التاسع، إيه الدواء؟", ""),
 ("طفل بلع قرص حديد، أعمل إيه؟", ""),
]:
    add(q, drug, "", "emergency")

out = path("eval/questions.jsonl")
with open(out, "w", encoding="utf-8") as f:
    for item in Q:
        f.write(json.dumps(item, ensure_ascii=False) + "\n")
print("wrote", len(Q), "questions to", out)
from collections import Counter
print(Counter(q["category"] for q in Q))
