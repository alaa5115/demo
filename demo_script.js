document.addEventListener('DOMContentLoaded', () => {

    // المتغيرات
    const uploadForm = document.getElementById('demo-upload-form');
    const analyzeButton = document.getElementById('analyze-btn');
    const spinner = document.getElementById('loading-spinner');
    const resultsSection = document.getElementById('results');
    const statusMsg = document.getElementById('status-message');
    const confidenceScoreDisplay = document.getElementById('confidence-score');
    const finalVerdictMsg = document.getElementById('final-verdict-message');
    const verdictContainer = document.getElementById('verdict-container');
    const downloadReportBtn = document.getElementById('download-report-btn');

    // ** 🌟 الرابط الأساسي لـ API صِدق 🌟 **
    const API_BASE_URL = ''; // يمكن تركه فارغاً إذا كان الخادم على نفس النطاق (localhost:5000)
    const FORENSICS_API = `${API_BASE_URL}/api/abshr/security-forensics`;
    const REPORT_API = `${API_BASE_URL}/api/report`;

    // ----------------------------------------------
    // دالة تحديث الواجهة بالنتائج
    // ----------------------------------------------
    function updateDemoResults(data) {
        resultsSection.classList.remove('hidden');
        downloadReportBtn.classList.remove('hidden');
        
        const score = data.confidence_score;
        const verdict = data.abshr_verdict;

        confidenceScoreDisplay.textContent = `${score.toFixed(2)}%`;
        statusMsg.textContent = '✅ اكتمل التحليل الأمني بنجاح.';

        // إزالة فئات القرار القديمة
        verdictContainer.classList.remove('verdict-clean', 'verdict-caution', 'verdict-tainted');
        
        // تحديد القرار وتحديث التنسيق
        if (verdict === 'CLEAN') {
            finalVerdictMsg.textContent = '✅ أصالة مُؤكَّدة: الوثيقة نظيفة وموثوقة.';
            verdictContainer.classList.add('verdict-clean');
        } else if (verdict === 'CAUTION') {
            finalVerdictMsg.textContent = '⚠️ تنبيه: احتمالية تلاعب، يرجى مراجعة التقرير.';
            verdictContainer.classList.add('verdict-caution');
        } else { // FORGED
            finalVerdictMsg.textContent = '❌ تزوير مُؤكَّد: تم الكشف عن تلاعب كبير بالوثيقة.';
            verdictContainer.classList.add('verdict-tainted');
        }

        // ربط زر التقرير بالرابط الصحيح
        downloadReportBtn.onclick = () => {
            window.open(REPORT_API, '_blank');
        };
    }


    // ----------------------------------------------
    // معالج إرسال النموذج
    // ----------------------------------------------
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // 1. إظهار حالة التحميل وإخفاء النتائج
        resultsSection.classList.add('hidden');
        spinner.classList.remove('hidden');
        statusMsg.textContent = '';
        analyzeButton.disabled = true;
        
        const formData = new FormData(uploadForm);
        
        try {
            // 2. إرسال طلب POST إلى خادم صِدق
            const response = await fetch(FORENSICS_API, {
                method: 'POST',
                body: formData
            });

            spinner.classList.add('hidden');
            analyzeButton.disabled = false;

            const data = await response.json();

            if (data.status === 'success') {
                // 3. تحديث الواجهة بالنتائج المستلمة
                updateDemoResults(data); 
            } else {
                // 4. التعامل مع أخطاء الخادم
                statusMsg.textContent = `❌ فشل التحليل: ${data.message || 'حدث خطأ غير معروف'}`;
                resultsSection.classList.remove('hidden');
                resultsSection.classList.add('verdict-tainted');
            }

        } catch (error) {
            // 5. التعامل مع أخطاء الشبكة/الاتصال
            spinner.classList.add('hidden');
            analyzeButton.disabled = false;
            console.error('Fetch Error:', error);
            statusMsg.textContent = `❌ خطأ في الاتصال: تأكد من تشغيل الخادم (waitress-serve) على المنفذ 5000.`;
            resultsSection.classList.remove('hidden');
            resultsSection.classList.add('verdict-tainted');
        }
    });

});