import DiseasePredictionForm from '../components/DiseasePredictionForm'
import { predictionApi } from '../services/api'

const FIELDS = [
  { name: 'glucose', label: 'Plasma Glucose', unit: 'mg/dL', normal: '70–139 mg/dL', min: 30, max: 500 },
  { name: 'blood_pressure', label: 'Diastolic Blood Pressure', unit: 'mm Hg', normal: '60–80 mm Hg', min: 20, max: 200 },
  { name: 'bmi', label: 'Body Mass Index (BMI)', unit: 'kg/m²', normal: '18.5–24.9', min: 10, max: 80, step: 0.1 },
  { name: 'age', label: 'Age', unit: 'years', normal: '18–115', min: 18, max: 115, integer: true },
  { name: 'insulin', label: '2-Hour Serum Insulin', unit: 'µU/mL', normal: '16–166 µU/mL', min: 1, max: 1000 },
  {
    name: 'diabetes_pedigree_function',
    label: 'Diabetes Pedigree Function',
    unit: 'score',
    normal: '< 0.50',
    min: 0.01,
    max: 3.5,
    step: 0.001,
  },
]

const DEFAULT_VALUES = {
  glucose: 112,
  blood_pressure: 74,
  bmi: 24.5,
  age: 35,
  insulin: 85,
  diabetes_pedigree_function: 0.35,
}

const PRESETS = [
  {
    label: 'Low Risk Profile',
    values: { glucose: 92, blood_pressure: 68, bmi: 22.1, age: 27, insulin: 68, diabetes_pedigree_function: 0.21 },
  },
  {
    label: 'Elevated Risk Profile',
    values: { glucose: 168, blood_pressure: 88, bmi: 34.2, age: 52, insulin: 210, diabetes_pedigree_function: 0.78 },
  },
]

export default function DiabetesPredictionPage() {
  return (
    <DiseasePredictionForm
      title="Diabetes Risk Prediction"
      subtitle="Trained on NIDDK Pima Indians Diabetes cohort with XGBoost, RF, LR & SVM comparison"
      badgeText="Metabolic Screening Pipeline"
      fields={FIELDS}
      defaultValues={DEFAULT_VALUES}
      presets={PRESETS}
      submitFn={predictionApi.predictDiabetes}
    />
  )
}
