document.addEventListener('DOMContentLoaded', () => {
    // ----------------------------------------------
    // 1. المتغيرات الرئيسية لصفحة محاكاة أبشر
    // ----------------------------------------------
    const abshrForm = document.getElementById('abshr-upload-form');
    const checkBtn = document.getElementById('check-btn');
    const abshrSpinner = document.getElementById('loading-spinner');
    const abshrResultsSection = document.getElementById('abshr-results');
    const confidenceScoreDisplay = document.getElementById('confidence-score');
    const finalVerdictTitle = document.getElementById('final-verdict-title');
    const finalVerdictMsg = document.getElementById('final-verdict-message');
    const verdictContainer = document.getElementById('verdict-container');
    const downloadReportBtn = document.getElementById('download-report-btn');
    const fileReportBtn = document.getElementById('file-report-btn'); // 🌟 زر البلاغ الأمني

    // روابط الـ API
    const FORENSICS_API = '/api/abshr/security-forensics';
    const REPORT_API = '/api/report';

    // ----------------------------------------------
    // 2. دالة تحديث واجهة أبشر بالنتائج
    // ----------------------------------------------
    function updateAbshrResults(data) {
        abshrResultsSection.classList.remove('hidden');
        downloadReportBtn.classList.remove('hidden');
        
        const score = data.confidence_score;
        const verdict = data.abshr_verdict;
        
        confidenceScoreDisplay.textContent = `${score.toFixed(2)}%`;
        
        // تنظيف فئات القرار القديمة
        verdictContainer.classList.remove('verdict-clean', 'verdict-caution', 'verdict-tainted');
        
        // تحديد القرار وتحديث التنسيق
        if (verdict === 'CLEAN') {
            finalVerdictTitle.textContent = '✅ أصالة مُؤكَّدة';
            finalVerdictMsg.textContent = 'الوثيقة نظيفة وتم قبولها في نظام أبشر.';
            verdictContainer.classList.add('verdict-clean');
            fileReportBtn.classList.add('hidden'); // إخفاء زر البلاغ في حالة الأصالة
        } else if (verdict === 'CAUTION') {
            finalVerdictTitle.textContent = '⚠️ تنبيه: مطلوب مراجعة بشرية';
            finalVerdictMsg.textContent = 'اكتشف صِدق مؤشرات تلاعب بسيطة. يرجى مراجعة التقرير قبل اتخاذ القرار.';
            verdictContainer.classList.add('verdict-caution');
            fileReportBtn.classList.remove('hidden'); // إظهار زر البلاغ في حالة الاشتباه
        } else { // FORGED
            finalVerdictTitle.textContent = '❌ تزوير مؤكد';
            finalVerdictMsg.textContent = 'تم الكشف عن تلاعب كبير بالوثيقة. سيتم رفض المعاملة آلياً.';
            verdictContainer.classList.add('verdict-tainted');
            fileReportBtn.classList.remove('hidden'); // إظهار زر البلاغ في حالة التزوير
        }

        // ربط زر التقرير
        downloadReportBtn.onclick = () => {
            // هذا الرابط يستدعي نقطة نهاية /api/report في الخادم لتوليد التقرير
            window.open(REPORT_API, '_blank'); 
        };
        
        // 🌟 ربط زر البلاغ الأمني (محاكاة)
        fileReportBtn.onclick = () => {
            alert('✅ تم تقديم بلاغ أمني فوري بنجاح. سيتم إرسال التقرير المختوم تلقائياً إلى الجهات المختصة.');
            // يمكن إضافة منطق لإخفاء الزر بعد الضغط عليه
            fileReportBtn.disabled = true;
            fileReportBtn.textContent = 'تم إرسال البلاغ';
        };
    }

    // ----------------------------------------------
    // 3. معالج إرسال نموذج أبشر
    // ----------------------------------------------
    if (abshrForm) {
        abshrForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            // إخفاء النتائج القديمة وإظهار شريط التحميل
            abshrResultsSection.classList.add('hidden');
            abshrSpinner.classList.remove('hidden');
            checkBtn.disabled = true;
            
            const formData = new FormData(abshrForm);

            try {
                // الاستدعاء لـ API صِدق
                const response = await fetch(FORENSICS_API, {
                    method: 'POST',
                    body: formData
                });

                abshrSpinner.classList.add('hidden');
                checkBtn.disabled = false;

                const data = await response.json();

                if (response.ok && data.status === 'success') {
                    updateAbshrResults(data); 
                } else {
                    // التعامل مع أخطاء الخادم
                    finalVerdictTitle.textContent = '❌ خطأ في النظام الأمني';
                    finalVerdictMsg.textContent = data.message || 'فشل الاتصال بخدمة صِدق: تأكد من تشغيل الخادم.';
                    abshrResultsSection.classList.remove('hidden');
                    verdictContainer.classList.add('verdict-tainted');
                    downloadReportBtn.classList.add('hidden');
                    fileReportBtn.classList.add('hidden');
                }

            } catch (error) {
                // التعامل مع أخطاء الشبكة/الاتصال
                abshrSpinner.classList.add('hidden');
                checkBtn.disabled = false;
                finalVerdictTitle.textContent = '❌ خطأ حرج';
                finalVerdictMsg.textContent = 'خطأ في الاتصال بالخدمة. تأكد من تشغيل الخادم (waitress-serve) على المنفذ 5000.';
                abshrResultsSection.classList.remove('hidden');
                verdictContainer.classList.add('verdict-tainted');
                downloadReportBtn.classList.add('hidden');
                fileReportBtn.classList.add('hidden');
            }
        });
    }
    
    // ... يمكن إضافة منطق الرسوم المتحركة والـ index.html هنا إذا كان الملف مدمجاً ...
});