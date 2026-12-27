"""A short list of common generic medicines, used only to ask questions, never to correct.

strengths: tablet, capsule or per 5 ml strengths this demo accepts without a question.
weekly:    medicines that are normally taken once a week. A daily card for one of
           these is held back and sent to the chemist.
This list was put together for a demo. A pharmacist has to review it before real use.
"""
MEDICINES = {
    # name: (Hindi name, strengths in mg)
    "paracetamol": ("पैरासिटामोल", {125, 250, 500, 650, 1000}),
    "ibuprofen": ("आइबुप्रोफेन", {100, 200, 400, 600}),
    "amoxicillin": ("एमोक्सिसिलिन", {125, 250, 500}),
    "azithromycin": ("एज़िथ्रोमाइसिन", {100, 200, 250, 500}),
    "cefixime": ("सेफिक्सिम", {50, 100, 200, 400}),
    "doxycycline": ("डॉक्सीसाइक्लिन", {100}),
    "metronidazole": ("मेट्रोनिडाज़ोल", {200, 400}),
    "ciprofloxacin": ("सिप्रोफ्लॉक्सासिन", {250, 500}),
    "albendazole": ("एल्बेंडाज़ोल", {200, 400}),
    "cetirizine": ("सेटिरिज़िन", {5, 10}),
    "levocetirizine": ("लेवोसेटिरिज़िन", {2.5, 5}),
    "montelukast": ("मोंटेलुकास्ट", {4, 5, 10}),
    "pantoprazole": ("पैंटोप्राज़ोल", {20, 40}),
    "omeprazole": ("ओमेप्राज़ोल", {10, 20, 40}),
    "domperidone": ("डोमपेरिडोन", {5, 10}),
    "ondansetron": ("ओनडानसेट्रॉन", {2, 4, 8}),
    "metformin": ("मेटफॉर्मिन", {250, 500, 850, 1000}),
    "glimepiride": ("ग्लिमेपिराइड", {1, 2, 3, 4}),
    "amlodipine": ("एम्लोडिपिन", {2.5, 5, 10}),
    "telmisartan": ("टेल्मिसार्टन", {20, 40, 80}),
    "losartan": ("लोसार्टन", {25, 50, 100}),
    "atenolol": ("एटेनोलोल", {25, 50, 100}),
    "atorvastatin": ("एटोरवास्टेटिन", {10, 20, 40, 80}),
    "levothyroxine": ("लेवोथायरोक्सिन", {25, 50, 75, 100, 125}),
    "prednisolone": ("प्रेडनिसोलोन", {5, 10, 20, 40}),
    "folic acid": ("फोलिक एसिड", {5}),
    "methotrexate": ("मेथोट्रेक्सेट", {2.5, 5, 7.5, 10}),
    "alendronate": ("एलेंड्रोनेट", {35, 70}),
    "salbutamol": ("साल्बुटामोल", {2, 4}),
}
WEEKLY = {"methotrexate", "alendronate"}
