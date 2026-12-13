import DiseasePredictionForm from '../components/DiseasePredictionForm'
import { predictionApi } from '../services/api'

const FIELDS = [
  { name: 'blood_pressure', label: 'Blood Pressure (Diastolic)', unit: 'mm Hg', normal: '60–80 mm Hg', min: 30, max: 220 },
  { name: 'blood_glucose', label: 'Random Blood Glucose', unit: 'mg/dL', normal: '70–140 mg/dL', min: 30, max: 600 },
  { name: 'serum_creatinine', label: 'Serum Creatinine', unit: 'mg/dL', normal: '0.6–1.3 mg/dL', min: 0.1, max: 30, step: 0.1 },
  { name: 'blood_urea', label: 'Blood Urea', unit: 'mg/dL', normal: '10–40 mg/dL', min: 2, max: 500 },
  { name: 'hemoglobin', label: 'Hemoglobin', unit: 'g/dL', normal: '12.0–17.5 g/dL', min: 2, max: 22, step: 0.1 },
  {
    name: 'albumin',
    label: 'Urine Albumin Level',
    unit: '0–5 scale',
    normal: '0 (Trace/None)',
    integer: true,
    options: [
      { value: 0, label: '0 — None' },
      { value: 1, label: '1 — Trace / Mild' },
      { value: 2, label: '2 — Moderate' },
      { value: 3, label: '3 — Elevated' },
      { value: 4, label: '4 — High' },
      { value: 5, label: '5 — Severe' },
    ],
  },
]

const DEFAULT_VALUES = {
  blood_pressure: 78,
  blood_glucose: 108,
  serum_creatinine: 1.0,
  blood_urea: 28,
  hemoglobin: 14.5,
  albumin: 0,
}

const PRESETS = [
  {
    label: 'Low Risk Profile',
    values: { blood_pressure: 70, blood_glucose: 98, serum_creatinine: 0.9, blood_urea: 24, hemoglobin: 15.1, albumin: 0 },
  },
  {
    label: 'Elevated Risk Profile',
    values: { blood_pressure: 90, blood_glucose: 210, serum_creatinine: 3.1, blood_urea: 84, hemoglobin: 9.6, albumin: 3 },
  },
]

export default function KidneyPredictionPage() {
  return (
    <DiseasePredictionForm
      title="Chronic Kidney Disease (CKD) Prediction"
      subtitle="Trained on UCI Chronic Kidney Disease cohort with Random Forest, XGBoost, Decision Tree & SVM"
      badgeText="Renal Function Pipeline"
      fields={FIELDS}
      defaultValues={DEFAULT_VALUES}
      presets={PRESETS}
      submitFn={predictionApi.predictKidney}
    />
  )
}
