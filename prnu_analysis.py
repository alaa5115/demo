import numpy as np
from PIL import Image
import cv2
import io
import base64 

# الاستيراد الضروري لـ Wiener filter
try:
    # ⚠️ هذا الاستيراد هو مصدر الخطأ السابق في حال عدم توافقه
    from skimage.restoration import wiener 
    WIENER_AVAILABLE = True
except ImportError:
    WIENER_AVAILABLE = False
    print("WARNING: مكتبة scikit-image غير متوفرة. تحليل PRNU سيكون غير متاح.")

# دالة تحويل NumPy array إلى صورة Base64
def array_to_base64_image(arr):
    # تحجيم وتطبيع المصفوفة (Scaling and Normalization)
    arr_scaled = ((arr - arr.min()) / (arr.max() - arr.min())) * 255
    arr_scaled = arr_scaled.astype(np.uint8)
    
    img = Image.fromarray(arr_scaled)
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG")
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def extract_noise_pattern(image_stream):
    """
    محاكاة استخلاص نمط الضوضاء (Noise Pattern) من الصورة (PRNU Approximation).
    """
    
    prnu_base64_image = None
    prnu_trust_score = 0.0
    prnu_verdict = f"❌ خطأ: فشل استخلاص PRNU (مكتبة scikit-image مفقودة/غير متوافقة)." # رسالة افتراضية
    
    # 1. التحقق من توفر Wiener Filter
    if not WIENER_AVAILABLE:
        image_stream.seek(0)
        return prnu_verdict, prnu_trust_score, prnu_base64_image

    try:
        # **خطوة حاسمة:** إعادة تعيين مؤشر الدفق إلى البداية.
        image_stream.seek(0) 
        
        # قراءة الصورة وتحويلها للرمادي للتبسيط
        img = Image.open(image_stream).convert('L') 
        
        # تحجيم الصورة لتسريع عملية Wiener Filter
        if img.width > 500 or img.height > 500:
            img = img.resize((500, int(500 * img.height / img.width)))
            
        img_array = np.array(img).astype(np.float64)

        # 2. تطبيق Wiener filter لاستخلاص الضوضاء (PRNU Approximation)
        # يستخدم عامل تحويل (N=7, T=5) لفلتر Wiener
        # Note: هذه عملية مكلفة حسابيًا
        noise_pattern = img_array - wiener(img_array, (7, 7)) 

        # 3. حساب تباين الضوضاء وتحديد الدرجة
        noise_variance = np.var(noise_pattern)
        
        # معايير تقريبية لتباين الضوضاء (تعتمد على التدريب)
        LOW_VAR_THRESHOLD = 50.0 
        HIGH_VAR_THRESHOLD = 150.0 
        
        prnu_trust_score = 0.0 

        if noise_variance < LOW_VAR_THRESHOLD:
            # ضوضاء منخفضة جداً (فلترة قوية أو توليد آلي)
            prnu_trust_score = 10.0 + 30.0 * (noise_variance / LOW_VAR_THRESHOLD)
            prnu_verdict = f"⚠️ تباين ضوضاء منخفض جداً ({noise_variance:.2f}). يشير إلى فلترة قوية/توليد آلي."
        elif noise_variance > HIGH_VAR_THRESHOLD:
            # ضوضاء عالية (طبيعية)
            prnu_trust_score = 85.0
            prnu_verdict = f"✅ تباين ضوضاء طبيعي مرتفع ({noise_variance:.2f})."
        else:
            # ضوضاء طبيعية ضمن النطاق
            range_var = HIGH_VAR_THRESHOLD - LOW_VAR_THRESHOLD
            range_score = 85.0 - 40.0
            prnu_trust_score = 40.0 + range_score * ((noise_variance - LOW_VAR_THRESHOLD) / range_var)
            prnu_verdict = f"✅ تباين ضوضاء طبيعي ({noise_variance:.2f})."


        # 4. توليد صورة الضوضاء Base64
        prnu_base64_image = array_to_base64_image(noise_pattern)
        
        return prnu_verdict, prnu_trust_score, prnu_base64_image
        
    except Exception as e:
        print(f"Error in PRNU analysis: {e}")
        image_stream.seek(0)
        prnu_verdict = f"❌ خطأ داخلي في تحليل PRNU: {str(e)}"
        return prnu_verdict, 0.0, None