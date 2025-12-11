import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense
from tensorflow.keras.optimizers import Adam 
import numpy as np
from PIL import Image, ImageChops
import io
import cv2
import base64 
from tf_keras_vis.gradcam import Gradcam 
from tf_keras_vis.utils.model_modifiers import ReplaceToLinear 
from tf_keras_vis.utils import normalize 

# الاستيراد من ملف تحليل الضوضاء
try:
    from prnu_analysis import extract_noise_pattern # ⚠️ يجب أن يكون اسم الدالة صحيحاً
except ImportError:
    print("WARNING: فشل استيراد prnu_analysis. التحليل سيعتمد على AI و ELA فقط.")
    # دالة محاكاة في حالة فشل الاستيراد
    def extract_noise_pattern(image_stream):
        return "❌ محاكاة: تحليل PRNU غير متوفر", 0.0, None


# حجم الصورة الذي يتطلبه النموذج 
IMG_SIZE = 128
MODEL_PATH = 'forensics_model.h5' # ⚠️ يجب توفير هذا الملف (نموذج الذكاء الاصطناعي)

# =========================================================
# 1. تعريف النموذج وتحميله
# =========================================================

def build_forensics_model():
    """بناء نموذج شبكة عصبية تلافيفية (CNN) للكشف عن التلاعب (لأغراض المحاكاة)."""
    model = Sequential([
        Conv2D(32, (3, 3), activation='relu', input_shape=(IMG_SIZE, IMG_SIZE, 3)),
        MaxPooling2D((2, 2)),
        
        Conv2D(64, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        
        Conv2D(128, (3, 3), activation='relu'),
        MaxPooling2D((2, 2)),
        
        Flatten(),
        Dense(64, activation='relu'),
        Dense(1, activation='sigmoid') 
    ])
    model.compile(optimizer=Adam(learning_rate=0.001), loss='binary_crossentropy', metrics=['accuracy'])
    return model

# محاولة تحميل النموذج المدرب أو بناء نموذج جديد فارغ
try:
    LOADED_MODEL = load_model(MODEL_PATH)
    print(f"✅ تم تحميل نموذج AI الجنائي بنجاح من: {MODEL_PATH}")
except (ImportError, OSError, ValueError):
    # إذا لم يكن النموذج موجوداً، نبني نموذجاً فارغاً (لضمان عمل العرض)
    LOADED_MODEL = build_forensics_model()
    print("⚠️ تم بناء نموذج AI فارغ (محاكاة). يرجى تدريبه وحفظه باسم forensics_model.h5 لتحليل دقيق.")

# =========================================================
# 2. الدوال المساعدة
# =========================================================

def calculate_ela_score(image_stream):
    """حساب درجة تحليل مستوى الخطأ (Error Level Analysis - ELA)."""
    
    image_stream.seek(0)
    img = Image.open(image_stream).convert('RGB')
    
    # 1. حفظ الصورة مؤقتاً بصيغة JPEG بجودة منخفضة (95)
    temp_buffer = io.BytesIO()
    img.save(temp_buffer, format='JPEG', quality=95)
    temp_buffer.seek(0)
    
    # 2. قراءة الصورة المعاد ضغطها
    recompressed_img = Image.open(temp_buffer)
    
    # 3. حساب الفرق المطلق (ELA Map)
    ela_map = ImageChops.difference(img, recompressed_img)
    
    # تحويل خريطة ELA إلى مصفوفة NumPy وحساب متوسط التباين
    ela_array = np.array(ela_map).astype(np.float64)
    mean_difference = np.mean(ela_array)
    
    # 4. بناء الدرجة والرسالة
    # كلما زاد متوسط الفرق، زاد احتمال التلاعب (لأن الأصلي يظهر اختلافاً منخفضاً)
    # نطاق طبيعي للفرق (محاكاة): 0 - 5.0 
    
    # حساب درجة الثقة في الأصالة (العكسية)
    # إذا كان الفرق 0، الدرجة 100%. إذا كان 10، الدرجة 0%.
    if mean_difference <= 2.0:
        ela_weight = 95.0
        ela_msg = f"✅ تباين منخفض جداً ({mean_difference:.2f}). يشير إلى أصالة عالية."
    elif 2.0 < mean_difference <= 6.0:
        ela_weight = 95.0 - ((mean_difference - 2.0) / 4.0) * 30.0
        ela_msg = f"🟡 تباين طبيعي ({mean_difference:.2f})."
    else:
        ela_weight = 40.0 - ((mean_difference - 6.0) / 10.0) * 40.0
        if ela_weight < 0: ela_weight = 0.0
        ela_msg = f"❌ تباين عالٍ ({mean_difference:.2f}). يشير إلى إعادة حفظ مكثفة أو تلاعب."

    # 5. توليد صورة خريطة ELA Base64
    ela_buffer = io.BytesIO()
    # يتم تكبير خريطة ELA لتكون أكثر وضوحاً في التقرير
    Image.fromarray(np.uint8(ela_array * 10)).convert('RGB').save(ela_buffer, format="JPEG")
    ela_base64_image = base64.b64encode(ela_buffer.getvalue()).decode('utf-8')

    return ela_msg, ela_weight, ela_base64_image


def generate_grad_cam_image(img_array, model):
    """توليد صورة Grad-CAM التفسيرية لتحديد مناطق التلاعب."""
    
    # 1. تحديد الهدف (الذي نريد تفسيره، وهو الأصالة=1)
    def loss(output):
        return (output[:, 0])

    # 2. إنشاء نموذج Gradcam
    gradcam = Gradcam(model, 
                     model_modifier=ReplaceToLinear(), 
                     clone=True)

    # 3. حساب الخريطة الحرارية (Heatmap)
    cam = gradcam(loss, img_array[np.newaxis, ...], penultimate_layer=-1) 
    
    # 4. تحويل الخريطة الحرارية إلى Base64
    heatmap = np.uint8(cam[0] * 255)
    heatmap_resized = cv2.resize(heatmap, (img_array.shape[1], img_array.shape[0]))
    
    # تطبيق الخريطة الحرارية على الصورة الأصلية (Heatmap Overlay)
    # نستخدم لون أحمر قوي لتحديد المناطق المشبوهة
    heatmap_colored = cv2.applyColorMap(heatmap_resized, cv2.COLORMAP_JET)
    superimposed_img = cv2.addWeighted(cv2.cvtColor(img_array.astype(np.uint8), cv2.COLOR_RGB2BGR), 0.5, heatmap_colored, 0.5, 0)

    # تحويل الناتج إلى Base64
    _, buffer = cv2.imencode('.jpg', superimposed_img)
    gradcam_base64_image = base64.b64encode(buffer).decode('utf-8')
    
    return gradcam_base64_image

# =========================================================
# 3. الدالة الرئيسية للتحليل الشامل
# =========================================================

def analyze_full_forensics(image_stream):
    """ينفذ التحليل الشامل (AI + ELA + PRNU) ويجمع النتائج."""
    
    # ----------------------------------------------------
    # أ. تحليل PRNU (ضوضاء المستشعر)
    # ----------------------------------------------------
    prnu_msg, prnu_score, prnu_base64 = extract_noise_pattern(image_stream)

    # ----------------------------------------------------
    # ب. تحليل ELA (مستوى الخطأ)
    # ----------------------------------------------------
    ela_msg, ela_weight, ela_base64 = calculate_ela_score(image_stream)
    
    # ----------------------------------------------------
    # ج. تحليل الذكاء الاصطناعي (AI)
    # ----------------------------------------------------
    ai_trust_score = 50.0 # قيمة افتراضية في حالة الفشل
    ai_msg = "❌ فشل حاد في التحليل بواسطة AI: لم يتم تحميل النموذج."
    gradcam_base64 = None
    
    try:
        if LOADED_MODEL:
            image_stream.seek(0)
            img = Image.open(image_stream).convert('RGB').resize((IMG_SIZE, IMG_SIZE))
            img_array = np.array(img)
            img_array_norm = img_array / 255.0 # التطبيع لنموذج AI
            
            # التنبؤ بالنموذج
            prediction = LOADED_MODEL.predict(np.expand_dims(img_array_norm, axis=0))
            
            # (1 - prediction) لتمثيل الثقة في الأصالة (0.01 = تلاعب, 1.0 = أصلي)
            ai_trust_score = (1.0 - prediction[0][0]) * 100.0
            
            # توليد خريطة Grad-CAM التفسيرية
            try:
                gradcam_base64 = generate_grad_cam_image(img_array, LOADED_MODEL)
                ai_msg = f"✅ التحليل الرقمي بالذكاء الاصطناعي اكتشف أصالة بنسبة: {ai_trust_score:.2f}%."
            except Exception as e:
                print(f"Error in Grad-CAM generation: {e}")
                ai_msg = f"🟡 التحليل الرقمي بالذكاء الاصناعي نجح ({ai_trust_score:.2f}%)، لكن فشل توليد خريطة Grad-CAM التفسيرية."
                
    except Exception as e:
        print(f"Critical error in AI analysis: {e}")
        ai_msg = f"❌ فشل حاد في التحليل بواسطة AI: {str(e)}"
        
    # ----------------------------------------------------
    # د. دمج النتائج وتقرير النتيجة النهائية
    # ----------------------------------------------------
    
    # الوزن: 40% لـ AI، 30% لـ PRNU، 30% لـ ELA
    final_score_unclamped = (0.4 * ai_trust_score) + (0.3 * prnu_score) + (0.3 * ela_weight)
    final_score = np.clip(final_score_unclamped, 0.0, 100.0) 

    # بناء رسالة القرار النهائي لـ أبشر
    if final_score < 30.0:
        abshr_verdict = 'FORGED'
    elif final_score < 70.0:
        abshr_verdict = 'CAUTION'
    else:
        abshr_verdict = 'CLEAN'
        
    # ----------------------------------------------------
    # هـ. إرجاع النتائج الكاملة
    # ----------------------------------------------------
    return {
        'ai_analysis': {'msg': ai_msg, 'score': ai_trust_score, 'gradcam_base64': gradcam_base64},
        'ela_analysis': {'msg': ela_msg, 'score': ela_weight, 'ela_base64': ela_base64},
        'prnu_analysis': {'msg': prnu_msg, 'score': prnu_score, 'prnu_base64': prnu_base64},
        'final_score': final_score,
        'abshr_verdict': abshr_verdict
    }