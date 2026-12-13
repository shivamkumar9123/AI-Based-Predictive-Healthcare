import DiseasePredictionForm from '../components/DiseasePredictionForm'
import { predictionApi } from '../services/api'

const FIELDS = [
  { name: 'age', label: 'Age', unit: 'years', normal: '18–115', min: 18, max: 115, integer: true },
  {
    name: 'gender',
    label: 'Biological Sex',
    unit: '',
    normal: 'Male / Female',
    integer: true,
    options: [
      { value: 1, label: 'Male (1)' },
      { value: 0, label: 'Female (0)' },
    ],
  },
  { name: 'cholesterol', label: 'Serum Cholesterol', unit: 'mg/dL', normal: '< 200 mg/dL', min: 60, max: 700 },
  { name: 'resting_bp', label: 'Resting Blood Pressure', unit: 'mm Hg', normal: '90–120 mm Hg', min: 60, max: 250 },
  { name: 'max_heart_rate', label: 'Maximum Heart Rate', unit: 'bpm', normal: '100–190 bpm', min: 40, max: 230 },
  {
    name: 'chest_pain_type',
    label: 'Chest Pain Classification',
    unit: '',
    normal: '0–3',
    integer: true,
    options: [
      { value: 0, label: '0 — Typical Angina' },
      { value: 1, label: '1 — Atypical Angina' },
      { value: 2, label: '2 — Non-anginal Pain' },
      { value: 3, label: '3 — Asymptomatic' },
    ],
  },
  {
    name: 'fasting_blood_sugar',
    label: 'Fasting Blood Sugar > 120 mg/dL',
    unit: '',
    normal: 'No (0)',
    integer: true,
    options: [
      { value: 0, label: 'No (<= 120 mg/dL)' },
      { value: 1, label: 'Yes (> 120 mg/dL)' },
    ],
  },
]

const DEFAULT_VALUES = {
  age: 48,
  gender: 1,
  cholesterol: 210,
  resting_bp: 124,
  max_heart_rate: 158,
  chest_pain_type: 1,
  fasting_blood_sugar: 0,
}

const PRESETS = [
  {
    label: 'Low Risk Profile',
    values: { age: 38, gender: 0, cholesterol: 185, resting_bp: 115, max_heart_rate: 174, chest_pain_type: 1, fasting_blood_sugar: 0 },
  },
  {
    label: 'Elevated Risk Profile',
    values: { age: 63, gender: 1, cholesterol: 282, resting_bp: 150, max_heart_rate: 118, chest_pain_type: 3, fasting_blood_sugar: 1 },
  },
]

export default function HeartPredictionPage() {
  return (
    <DiseasePredictionForm
      title="Heart Disease Risk Prediction"
      subtitle="Trained on UCI Cleveland Cardiovascular cohort with Random Forest, XGBoost, GB & LR"
      badgeText="Cardiovascular Risk Pipeline"
      fields={FIELDS}
      defaultValues={DEFAULT_VALUES}
      presets={PRESETS}
      submitFn={predictionApi.predictHeart}
    />
  )
}
