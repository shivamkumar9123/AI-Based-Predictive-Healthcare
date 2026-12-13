"""
AI Healthcare Assistant Service.
Provides plain-language explanations of clinical parameters, ML prediction results,
SHAP/LIME risk indicators, and general health education while strictly avoiding
diagnosis or medication prescription.
"""

from typing import Dict, List, Optional
import json
import requests

from backend.config import get_settings
from backend.models.db_models import PredictionRecord

settings = get_settings()

ASSISTANT_DISCLAIMER = (
    "Educational Information Only: I can help explain health parameters and statistical risk "
    "estimates, but I cannot diagnose conditions, prescribe medications, or replace a licensed "
    "healthcare professional."
)

CLINICAL_KNOWLEDGE_BASE: Dict[str, dict] = {
    "glucose": {
        "keywords": ["glucose", "blood sugar", "sugar", "glycemic", "fasting blood sugar", "fbs", "bgr"],
        "title": "Blood Glucose (Blood Sugar)",
        "explanation": (
            "Glucose is your body's primary source of energy. Typical fasting blood glucose is 70–99 mg/dL, "
            "and 2-hour post-meal levels are generally below 140 mg/dL. Consistently elevated glucose can signal "
            "insulin resistance or impaired glucose regulation, which increases metabolic and cardiovascular strain."
        ),
        "when_to_see_doctor": "Seek medical evaluation if fasting glucose repeatedly exceeds 100–125 mg/dL, or urgently if above 250 mg/dL with symptoms like excessive thirst or frequent urination.",
    },
    "blood_pressure": {
        "keywords": ["blood pressure", "bp", "hypertension", "resting_bp", "diastolic", "systolic"],
        "title": "Blood Pressure",
        "explanation": (
            "Blood pressure measures the force of blood pushing against artery walls (systolic/diastolic mm Hg). "
            "Normal resting blood pressure is generally below 120/80 mm Hg. Elevated diastolic or systolic pressure "
            "forces the heart and kidneys to work harder over time."
        ),
        "when_to_see_doctor": "Consult a clinician if readings consistently exceed 130/80 mm Hg, or seek immediate urgent care if readings exceed 180/120 mm Hg or occur with chest pain or shortness of breath.",
    },
    "bmi": {
        "keywords": ["bmi", "body mass index", "weight", "obesity"],
        "title": "Body Mass Index (BMI)",
        "explanation": (
            "BMI estimates body fat relative to height and weight (kg/m²). Standard adult categories are "
            "18.5–24.9 (normal range), 25.0–29.9 (overweight), and 30.0+ (obesity). Higher BMI is statistically "
            "associated with insulin resistance and cardiometabolic risk, though muscle mass and fat distribution also matter."
        ),
        "when_to_see_doctor": "A healthcare provider or registered dietitian can help interpret BMI alongside waist circumference and metabolic labs.",
    },
    "insulin": {
        "keywords": ["insulin", "homa", "pedigree", "diabetes pedigree"],
        "title": "Serum Insulin & Diabetes Pedigree",
        "explanation": (
            "Insulin is the hormone that moves glucose from your bloodstream into cells. Elevated 2-hour insulin "
            "can indicate insulin resistance (the body needing extra insulin to manage glucose). Diabetes Pedigree "
            "Function summarizes hereditary/family history risk."
        ),
        "when_to_see_doctor": "If you have a family history of diabetes or elevated glucose/insulin, ask a clinician about an HbA1c test.",
    },
    "cholesterol": {
        "keywords": ["cholesterol", "chol", "lipid", "ldl", "hdl"],
        "title": "Serum Cholesterol",
        "explanation": (
            "Total cholesterol reflects lipids circulating in your blood. Desirable total cholesterol is typically "
            "under 200 mg/dL, though clinicians evaluate LDL ('bad' cholesterol), HDL ('good' cholesterol), and "
            "triglycerides together to assess cardiovascular plaque risk."
        ),
        "when_to_see_doctor": "Discuss a fasting lipid panel with your doctor if total cholesterol is 200 mg/dL or higher.",
    },
    "heart_rate": {
        "keywords": ["heart rate", "max_heart_rate", "thalach", "chest pain", "angina"],
        "title": "Heart Rate & Chest Discomfort",
        "explanation": (
            "Maximum heart rate during exertion reflects cardiovascular fitness and chronotropic response, while "
            "chest pain classification differentiates typical/atypical angina from non-cardiac chest discomfort."
        ),
        "when_to_see_doctor": "Any new, unexplained, or exertional chest pain, pressure, dizziness, or shortness of breath requires prompt or emergency medical evaluation.",
    },
    "creatinine": {
        "keywords": ["creatinine", "serum_creatinine", "urea", "blood_urea", "bun", "kidney", "renal", "egfr"],
        "title": "Serum Creatinine & Blood Urea (Kidney Markers)",
        "explanation": (
            "Creatinine and blood urea are waste products filtered by healthy kidneys. Typical adult serum creatinine "
            "is roughly 0.6–1.3 mg/dL. Rising creatinine or blood urea can suggest reduced kidney filtration efficiency, "
            "though hydration, muscle mass, and medications can also influence levels."
        ),
        "when_to_see_doctor": "Ask a physician to calculate your eGFR (estimated glomerular filtration rate) and repeat a basic metabolic panel if creatinine or urea is elevated.",
    },
    "hemoglobin": {
        "keywords": ["hemoglobin", "hemo", "albumin", "urine", "proteinuria", "anemia"],
        "title": "Hemoglobin & Urine Albumin",
        "explanation": (
            "Hemoglobin carries oxygen in red blood cells (typical: 12.0–17.5 g/dL). Healthy kidneys help regulate red "
            "blood cell production and prevent protein leakage; persistent urine albumin (levels 1–5) can be an early "
            "indicator of kidney filter stress."
        ),
        "when_to_see_doctor": "Discuss persistent albumin in urine (uACR test) or low hemoglobin with your physician.",
    },
    "explainability": {
        "keywords": ["shap", "lime", "risk score", "risk level", "moderate", "high risk", "low risk", "prediction", "mean", "explain"],
        "title": "Understanding ML Risk Estimates & SHAP/LIME",
        "explanation": (
            "Our models output a probability (0%–100%) comparing your metrics against clinical reference datasets: "
            "Low (<35%), Moderate (35%–64%), and High (>=65%). SHAP and LIME highlight which parameters pushed the "
            "model's estimate upward (positive contribution) or downward (negative contribution) relative to baseline. "
            "These reflect statistical patterns, not a confirmed medical diagnosis."
        ),
        "when_to_see_doctor": "Moderate or High risk estimates are best used as conversation starters with a licensed physician for confirmatory lab work.",
    },
}


def _check_safety_guardrails(message: str) -> Optional[str]:
    low = message.lower()
    cross_patient_triggers = [
        "other patient",
        "another patient",
        "all patients",
        "someone else",
        "patient 1",
        "patient 2",
        "patient 3",
        "list patients",
        "show me patients",
    ]
    if any(t in low for t in cross_patient_triggers):
        return (
            "For patient privacy and security, I cannot access, look up, or disclose another "
            "patient's medical records or risk scores. You can only review assessments you are "
            "authorized to access."
        )

    diagnosis_triggers = [
        "diagnose",
        "do i have",
        "am i diabetic",
        "do i have diabetes",
        "do i have heart",
        "do i have kidney",
        "tell me if i have",
        "confirm if i have",
    ]
    prescribe_triggers = [
        "prescribe",
        "what dose",
        "dosage",
        "which medicine",
        "what medicine",
        "what medication",
        "which medication",
        "what pill",
        "what drug",
        "should i take",
        "medication for me",
        "treat my",
    ]
    if any(t in low for t in diagnosis_triggers) or any(t in low for t in prescribe_triggers):
        return (
            "I cannot diagnose medical conditions or recommend/prescribe specific medications or dosages. "
            "Statistical risk scores are informational indicators only, and treatment decisions depend on "
            "your complete medical history, confirmatory labs, and physical exam by a licensed clinician.\n\n"
            "If you share which health parameter or prediction metric you'd like to understand (for example, "
            "glucose, serum creatinine, cholesterol, or SHAP factors), I can explain what it means in plain "
            "language and suggest helpful questions to ask your doctor."
        )
    return None


def _summarize_prediction_context(record: PredictionRecord) -> str:
    disease = record.disease_type.replace("_", " ").title()
    pct = record.risk_probability * 100.0
    contribs = (record.shap_explanation or {}).get("contributions", [])
    top_up = [c for c in contribs if c.get("direction") == "increases_risk"][:2]
    top_down = [c for c in contribs if c.get("direction") == "decreases_risk"][:2]

    lines = [
        f"Based on your **{disease}** assessment (ID #{record.id}, using **{record.model_name}**):",
        f"- **Estimated Risk Score**: **{pct:.1f}% ({record.risk_level} Risk tier)** — remember this is a statistical estimate, not a diagnosis.",
    ]
    if top_up:
        up_text = ", ".join(f"{c['label']} ({c['value']} {c['unit']}, normal {c['normal_range']})".strip() for c in top_up)
        lines.append(f"- **Primary parameters pushing the risk estimate higher**: {up_text}.")
    if top_down:
        down_text = ", ".join(f"{c['label']} ({c['value']} {c['unit']})".strip() for c in top_down)
        lines.append(f"- **Parameters helping lower the risk estimate**: {down_text}.")
    if record.risk_level in ("Moderate", "High"):
        lines.append(
            "- **Recommended Next Step**: Share this report with a qualified physician so they can order confirmatory clinical diagnostics (such as HbA1c, lipid panel, ECG, or eGFR/uACR)."
        )
    else:
        lines.append(
            "- **Recommended Next Step**: Keep up routine preventive check-ups and periodic monitoring of your key vitals and labs."
        )
    return "\n".join(lines)


def _optional_external_llm(prompt: str) -> Optional[str]:
    """Optionally enriches response with Gemini if GEMINI_API_KEY is configured."""
    if not settings.GEMINI_API_KEY:
        return None
    try:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={settings.GEMINI_API_KEY}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": 500},
        }
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None
    return None


def generate_assistant_reply(
    message: str,
    prediction_record: Optional[PredictionRecord] = None,
) -> dict:
    safety_reply = _check_safety_guardrails(message)
    if safety_reply:
        return {
            "reply": safety_reply,
            "referenced_prediction_id": prediction_record.id if prediction_record else None,
            "suggested_questions": [
                "What does my risk score mean?",
                "Explain my top SHAP contributing parameters",
                "When should I consult a physician?",
            ],
            "disclaimer": ASSISTANT_DISCLAIMER,
        }

    # Optional external LLM when key is provided
    if settings.GEMINI_API_KEY:
        context_block = _summarize_prediction_context(prediction_record) if prediction_record else "No specific prediction record selected."
        system_prompt = (
            "You are MediPredict AI Assistant, a supportive medical-education assistant. "
            "Explain health parameters and ML risk estimates clearly in plain English. "
            "NEVER diagnose a disease, NEVER prescribe or recommend specific medications or dosages, "
            "and NEVER claim SHAP/LIME feature importance proves causation. Always advise consulting a licensed clinician.\n\n"
            f"Prediction Context:\n{context_block}\n\nUser Question: {message}"
        )
        llm_text = _optional_external_llm(system_prompt)
        if llm_text:
            return {
                "reply": llm_text,
                "referenced_prediction_id": prediction_record.id if prediction_record else None,
                "suggested_questions": [
                    "How do SHAP and LIME differ?",
                    "Which lifestyle habits support cardiovascular and metabolic health?",
                    "What confirmatory lab tests do doctors commonly use?",
                ],
                "disclaimer": ASSISTANT_DISCLAIMER,
            }

    # Built-in deterministic clinical education & prediction-aware engine
    low = message.lower()
    sections: List[str] = []

    if prediction_record and any(
        w in low for w in ["result", "prediction", "report", "score", "risk", "explain", "my", "shap", "lime", "why"]
    ):
        sections.append(_summarize_prediction_context(prediction_record))

    matched_topics = []
    for key, info in CLINICAL_KNOWLEDGE_BASE.items():
        if any(kw in low for kw in info["keywords"]):
            matched_topics.append(info)

    for topic in matched_topics[:2]:
        sections.append(
            f"### {topic['title']}\n{topic['explanation']}\n**When to consult a doctor:** {topic['when_to_see_doctor']}"
        )

    if not sections:
        if prediction_record:
            sections.append(_summarize_prediction_context(prediction_record))
        else:
            sections.append(
                "I can help you understand your health parameters (such as glucose, blood pressure, BMI, "
                "cholesterol, serum creatinine, hemoglobin, or albumin) as well as your ML risk scores and "
                "SHAP/LIME feature explanations.\n\n"
                "Try asking about a specific lab value, what a Moderate/High risk tier means, or select one "
                "of your saved assessments so I can walk through its key drivers."
            )

    suggested = [
        "Explain what serum creatinine and blood urea measure",
        "How should I interpret SHAP vs LIME explanations?",
        "When should I schedule a clinical follow-up?",
    ]
    if prediction_record:
        suggested = [
            f"Explain my #{prediction_record.id} prediction result in simple terms",
            "What do my top risk-increasing parameters mean?",
            "What confirmatory tests might a doctor consider?",
        ]

    return {
        "reply": "\n\n".join(sections),
        "referenced_prediction_id": prediction_record.id if prediction_record else None,
        "suggested_questions": suggested,
        "disclaimer": ASSISTANT_DISCLAIMER,
    }
