from flask import Flask, request, jsonify, send_file, session 
from flask_cors import CORS 
from werkzeug.exceptions import RequestEntityTooLarge 
import io
import os
import datetime
import base64
from PIL import Image, ImageChops 
from PIL.ExifTags import TAGS
import numpy as np

# =========================================================
# 2. الاستيرادات الإضافية لتقرير احترافي (ReportLab)
# =========================================================
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, Image 
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate


# استيراد دالة التحليل من ملف ai_forensics.py
try:
    from ai_forensics import run_full_forensics_analysis
except ImportError:
    print("❌ خطأ: فشل استيراد run_full_forensics_analysis. لن يعمل التحليل.")
    # دالة محاكاة في حال فشل الاستيراد
    def run_full_forensics_analysis(file_stream, ela_weight):
        # محاكاة لنتيجة تزوير مؤكد (لتسليط الضوء على التقرير الأحمر)
        try:
            # محاكاة لوجود صورة Grad-CAM افتراضية
            gradcam_image_base64 = base64.b64encode(open("mock_gradcam.png", "rb").read()).decode('utf-8') if os.path.exists("mock_gradcam.png") else None 
        except Exception:
            gradcam_image_base64 = None
            
        return {
            'final_score': 15.45, 
            'final_verdict': 'FORGED',
            'ai_trust_score': 10.0,
            'prnu_score': 20.0,
            'ela_score': 10.0,
            'ai_msg': 'محاكاة: فشل استيراد ملف التحليل.',
            'prnu_verdict': 'محاكاة: فشل استيراد ملف التحليل.',
            'ela_msg': 'محاكاة: فشل استيراد ملف التحليل.',
            'gradcam_base64_image': gradcam_image_base64
        }


# =========================================================
# 1. إعدادات وتكوين التطبيق
# =========================================================

app = Flask(__name__) 
CORS(app) 
app.secret_key = os.environ.get("SECRET_KEY", 'a_secure_secret_key_for_sidq') 
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024 # حد أقصى للحجم (5 ميجابايت)

# تسجيل الخط العربي (يجب أن يكون ملف 'Tajawal-Bold.ttf' و 'Tajawal-Regular.ttf' موجوداً في نفس المجلد)
try:
    pdfmetrics.registerFont(TTFont('Tajawal', 'Tajawal-Regular.ttf'))
    pdfmetrics.registerFont(TTFont('Tajawal-Bold', 'Tajawal-Bold.ttf'))
except Exception as e:
    print(f"⚠️ خطأ في تسجيل الخطوط العربية: {e}. قد لا يظهر النص العربي بشكل صحيح في التقرير.")


# =========================================================
# 2. دالة توليد تقرير الأدلة الجنائية الاحترافي
# =========================================================

def generate_forensics_report(results):
    """
    تنشئ تقرير PDF احترافي ومفصل باستخدام ReportLab بناءً على نتائج التحليل.
    """
    
    buffer = io.BytesIO()
    # إعداد المستند
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=60, bottomMargin=40)
    
    # إعداد الأنماط (Styles)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='HeaderTitle', fontName='Tajawal-Bold', fontSize=24, alignment=TA_CENTER, textColor=colors.HexColor('#004b93')))
    
    # **⚠️ تم تصحيح الخطأ هنا: إزالة تكرار borderPadding**
    styles.add(ParagraphStyle(name='SectionTitle', fontName='Tajawal-Bold', fontSize=16, alignment=TA_RIGHT, spaceBefore=20, spaceAfter=8, textColor=colors.HexColor('#004b93'), borderPadding=(0,0,5,0), borderWidth=2, borderColor=colors.HexColor('#ffc107')))
    
    styles.add(ParagraphStyle(name='NormalRight', fontName='Tajawal', fontSize=12, alignment=TA_RIGHT, textColor=colors.black))
    styles.add(ParagraphStyle(name='CenterBold', fontName='Tajawal-Bold', fontSize=12, alignment=TA_CENTER, textColor=colors.black))
    styles.add(ParagraphStyle(name='CenterSmall', fontName='Tajawal', fontSize=10, alignment=TA_CENTER, textColor=colors.black))
    
    story = []

    # 1. العنوان الرئيسي والهوية (مطابقة لمظهر أبشر)
    logo_text = f"<font color='#004b93'>أبشر</font> | تقرير الأدلة الجنائية الموثق (خدمة صِدق)"
    story.append(Paragraph(logo_text, styles['HeaderTitle']))
    story.append(Spacer(1, 0.4 * inch))
    
    # 2. ملخص القرار الأمني (جدول أنيق)
    
    final_score = results.get('final_score', 0.0)
    final_verdict = results.get('final_verdict', 'CAUTION')
    
    verdict_colors = {'CLEAN': colors.HexColor('#70AD47'), 'CAUTION': colors.HexColor('#FFA500'), 'FORGED': colors.HexColor('#D65A5A')}
    verdict_text_map = {'CLEAN': "✅ أصالة مُؤكَّدة (CLEAN)", 'CAUTION': "⚠️ تنبيه/اشتباه (CAUTION)", 'FORGED': "❌ تزوير مؤكد (FORGED)"}
    
    summary_data = [
        [
            Paragraph("القرار الأمني النهائي", styles['CenterBold']),
            Paragraph("درجة الثقة في الأصالة (Sidq Score)", styles['CenterBold']),
            Paragraph("تاريخ ووقت التحليل", styles['CenterBold']),
        ],
        [
            Paragraph(f"<font color='white' size=16>{verdict_text_map[final_verdict]}</font>", styles['CenterBold']),
            Paragraph(f"<font size=16 color='#004b93'>{final_score:.2f}%</font>", styles['CenterBold']),
            Paragraph(f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['CenterBold']),
        ]
    ]
    
    tbl_style = TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,-1), 'Tajawal'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e9eff5')), # خلفية هيدر فاتحة
        ('BACKGROUND', (0,1), (0,1), verdict_colors.get(final_verdict, colors.lightgrey)), # لون عمود القرار بناءً على النتيجة
        ('TEXTCOLOR', (0,1), (0,1), colors.white), # لون خط القرار
        ('TEXTCOLOR', (1,1), (1,1), colors.HexColor('#004b93')), # لون خط النتيجة
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#ddd')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#004b93')),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ])
    
    summary_table = Table(summary_data, colWidths=[2.2*inch, 2.5*inch, 1.8*inch])
    summary_table.setStyle(tbl_style)
    story.append(summary_table)
    story.append(Spacer(1, 0.5 * inch))

    # 3. تحليل المحركات الجنائية
    story.append(Paragraph("التحليل المفصل بواسطة المحركات الجنائية", styles['SectionTitle']))
    story.append(Spacer(1, 0.1 * inch))
    
    # بيانات المحركات
    data_engines = [
        [
            Paragraph("المحرك الجنائي", styles['CenterBold']),
            Paragraph("النتيجة (%)", styles['CenterBold']),
            Paragraph("التحليل والرسالة", styles['CenterBold'])
        ],
        [
            Paragraph("الذكاء الاصطناعي (AI/CNN)", styles['NormalRight']),
            Paragraph(f"{results.get('ai_trust_score', 0.0):.2f}%", styles['CenterBold']),
            Paragraph(results.get('ai_msg', 'غير متوفر'), styles['NormalRight'])
        ],
        [
            Paragraph("بصمة الكاميرا (PRNU)", styles['NormalRight']),
            Paragraph(f"{results.get('prnu_score', 0.0):.2f}%", styles['CenterBold']),
            Paragraph(results.get('prnu_verdict', 'غير متوفر'), styles['NormalRight'])
        ],
        [
            Paragraph("مستوى الخطأ (ELA)", styles['NormalRight']),
            Paragraph(f"{results.get('ela_score', 0.0):.2f}%", styles['CenterBold']),
            Paragraph(results.get('ela_msg', 'غير متوفر'), styles['NormalRight'])
        ]
    ]

    tbl_engines_style = TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'RIGHT'),
        ('FONTNAME', (0,0), (-1,0), 'Tajawal-Bold'),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f7f7f7')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('INNERGRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
        ('BOX', (0,0), (-1,-1), 0.5, colors.grey),
        ('FONTNAME', (2,1), (2,-1), 'Tajawal'),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ])
    
    tbl_engines = Table(data_engines, colWidths=[1.5*inch, 1*inch, 4*inch])
    tbl_engines.setStyle(tbl_engines_style)
    story.append(tbl_engines)
    story.append(Spacer(1, 0.5 * inch))


    # 4. خريطة Grad-CAM (الدليل الجنائي البصري)
    story.append(Paragraph("الدليل الجنائي البصري: خريطة Grad-CAM لتحديد التلاعب", styles['SectionTitle']))
    story.append(Spacer(1, 0.1 * inch))

    gradcam_base64 = results.get('gradcam_base64_image')
    temp_image_path = "temp_gradcam_report.png"
    
    if gradcam_base64:
        try:
            # تحويل Base64 إلى صورة 
            gradcam_bytes = base64.b64decode(gradcam_base64)
            image = Image.open(io.BytesIO(gradcam_bytes))
            
            # حفظ الصورة مؤقتاً لتتمكن ReportLab من قراءتها
            image.save(temp_image_path)
            
            # رسم الصورة في التقرير
            story.append(Image(temp_image_path, width=4*inch, height=4*inch, hAlign='CENTER'))
            story.append(Paragraph("تشير المناطق ذات الألوان الدافئة (الأحمر/الأصفر) إلى الأجزاء التي شكّت فيها الخوارزمية بوجود تلاعب أو توليد آلي.", styles['CenterSmall']))
            
            # إزالة الملف المؤقت
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)
                
        except Exception as e:
            if os.path.exists(temp_image_path):
                os.remove(temp_image_path)
            story.append(Paragraph(f"❌ خطأ في عرض خريطة Grad-CAM: فشل معالجة الصورة ({str(e)}).", styles['NormalRight']))
    else:
        story.append(Paragraph("⚠️ لم يتم توليد خريطة Grad-CAM. قد يكون السبب أصالة مؤكدة أو فشلاً فنياً في التحليل.", styles['NormalRight']))
    
    
    # 5. التذييل الختامي (الختم)
    story.append(Spacer(1, 1.5 * inch))
    story.append(Paragraph("<font color='#004b93' size=14>هذا التقرير مُوثَّق إلكترونياً بواسطة منصة صِدق المعتمدة لدى نظام أبشر الأمني، ولا يتطلب توقيعاً يدوياً.</font>", styles['CenterBold']))
    
    doc.build(story)

    buffer.seek(0)
    return buffer

# ---------------------------------------------------------
# 3. نقاط نهاية التحليل والتوليد
# ---------------------------------------------------------

@app.route('/api/abshr/security-forensics', methods=['POST'])
def abshr_security_check():
    """
    نقطة نهاية تحليل أبشر: تستدعي التحليل الجنائي وتخزن النتيجة في الجلسة (session).
    """
    if 'image-upload' not in request.files:
        return jsonify({'status': 'error', 'message': 'لم يتم العثور على ملف مرفوع.'}), 400

    file = request.files['image-upload']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'لم يتم اختيار ملف.'}), 400

    # قراءة الملف كدفق (Stream) لإرساله لدوال التحليل
    file_stream = io.BytesIO(file.read())
    
    # وزن ELA في عملية الدمج 
    ela_weight = 100.0 
    
    try:
        # استدعاء دالة التحليل الرئيسية (من ai_forensics.py)
        full_results_dictionary = run_full_forensics_analysis(file_stream, ela_weight)
        
        # ⚠️ **الخطوة الحاسمة:** تخزين النتائج الكاملة في الجلسة لإنشاء التقرير لاحقاً
        session['last_analysis_results'] = full_results_dictionary
        
        # استخلاص البيانات للواجهة
        return jsonify({
            'status': 'success',
            'confidence_score': full_results_dictionary.get('final_score', 0.0),
            'abshr_verdict': full_results_dictionary.get('final_verdict', 'CAUTION')
        })

    except Exception as e:
        print(f"Error during forensics analysis: {e}")
        return jsonify({'status': 'error', 'message': f'فشل في عملية التحليل: {str(e)}'}), 500


@app.route('/api/report')
def download_forensics_report():
    """
    يقوم بإنشاء تقرير PDF بناءً على آخر نتائج تحليل مخزنة في الجلسة.
    """
    
    # 1. التحقق من وجود النتائج في الجلسة
    if 'last_analysis_results' not in session:
        return "❌ خطأ: لا توجد نتائج تحليل سابقة لإنشاء تقرير. الرجاء إجراء تحليل أولاً.", 404

    results = session['last_analysis_results']
    
    # 2. توليد التقرير
    pdf_buffer = generate_forensics_report(results)
    
    # 3. إرسال التقرير كملف
    return send_file(
        pdf_buffer,
        as_attachment=True,
        download_name='تقرير_التحقق_الجنائي_صِدق.pdf',
        mimetype='application/pdf'
    )

# ---------------------------------------------------------
# 4. نقاط نهاية الخدمات الأخرى
# ---------------------------------------------------------

@app.route('/')
def index():
    return send_file('index.html')

@app.route('/abshr_security_demo.html')
def abshr_demo_page():
    return send_file('abshr_security_demo.html')

@app.route('/<path:filename>')
def serve_static(filename):
    if os.path.exists(filename):
        return send_file(filename)
    else:
        return "404 Not Found", 404


if __name__ == '__main__':
    app.run(debug=True)