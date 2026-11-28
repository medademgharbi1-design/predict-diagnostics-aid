export type Language = 'en' | 'fr';
export type PredictionResponse = { predicted_class: string; confidence: number; probabilities: Record<string, number>; anomalous_features: string[] };
export type Source = { document: string; section: string; excerpt: string; score?: number };
export type RagResponse = { answer: string; sources: Source[] };
export type HistoryItem = { role: 'user' | 'assistant'; content: string };
export type RagRequest = { question: string; language: Language; history: HistoryItem[]; active_prediction: PredictionResponse | null };
export const classes = ['sain', 'usure_roulements', 'surchauffe', 'desequilibre', 'surcharge'] as const;
export const classLabels: Record<string, [string, string]> = { sain: ['Healthy', 'Sain'], usure_roulements: ['Bearing wear', 'Usure roulements'], surchauffe: ['Overheating', 'Surchauffe'], desequilibre: ['Unbalance', 'Déséquilibre'], surcharge: ['Overload', 'Surcharge'] };
export function classLabel(key: string, language: Language) { return classLabels[key]?.[language === 'en' ? 0 : 1] ?? key.replaceAll('_', ' '); }
export const groups = [
 { en: 'Operating context', fr: 'Contexte de fonctionnement', icon: 'context', fields: [ ['temps_s','Elapsed time','Temps écoulé','s'] ] },
 { en: 'Electrical', fr: 'Électrique', icon: 'electric', fields: [ ['couple_charge_Nm','Load torque','Couple de charge','N·m'], ['tension_V','Voltage','Tension','V'], ['courant_A','Current','Courant','A'], ['puissance_W','Power','Puissance','W'] ] },
 { en: 'Kinematics & encoder', fr: 'Cinématique et encodeur', icon: 'encoder', fields: [ ['vitesse_encodeur_brute_RPM','Raw speed','Vitesse brute','RPM'], ['vitesse_encodeur_filtree_RPM','Filtered speed','Vitesse filtrée','RPM'], ['counts','Encoder counts','Impulsions encodeur','cts'], ['position_deg','Angular position','Position angulaire','°'] ] },
 { en: 'Thermal', fr: 'Thermique', icon: 'thermal', fields: [ ['temperature_mesuree_C','Measured temperature','Température mesurée','°C'], ['temperature_filtree_C','Filtered temperature','Température filtrée','°C'] ] },
 { en: 'Vibration', fr: 'Vibrations', icon: 'vibration', fields: [ ['ax_g','X-axis acceleration','Accélération axe X','g'], ['ay_g','Y-axis acceleration','Accélération axe Y','g'], ['az_g','Z-axis acceleration','Accélération axe Z','g'], ['az_dynamique_g','Dynamic Z-axis','Axe Z dynamique','g'], ['vibration_rms_g','RMS vibration','Vibration RMS','g'] ] },
] as const;
export const healthy = { phase: 'regime', temps_s: 12.5, couple_charge_Nm: 0, tension_V: 12, courant_A: .05, puissance_W: .6, vitesse_encodeur_brute_RPM: 123, vitesse_encodeur_filtree_RPM: 123, counts: 1500, position_deg: 180, temperature_mesuree_C: 25.1, temperature_filtree_C: 25.08, ax_g: 0, ay_g: .01, az_g: 1, az_dynamique_g: 0, vibration_rms_g: .025 };
export type Telemetry = Omit<typeof healthy, 'phase'> & { phase: 'demarrage' | 'regime' };
export type FormValues = Record<string, string>;
export function presetValues(key: string): FormValues {
 const values = { ...healthy };
 if (key === 'usure_roulements') Object.assign(values, { vibration_rms_g: .38, ax_g: .12, ay_g: .18, az_dynamique_g: .31, temperature_mesuree_C: 48.2, temperature_filtree_C: 47.8 });
 if (key === 'surchauffe') Object.assign(values, { temperature_mesuree_C: 89.6, temperature_filtree_C: 88.9, courant_A: .38, puissance_W: 4.56 });
 if (key === 'desequilibre') Object.assign(values, { vibration_rms_g: .22, ax_g: .42, ay_g: .35, az_dynamique_g: .19, vitesse_encodeur_brute_RPM: 138, vitesse_encodeur_filtree_RPM: 123 });
 if (key === 'surcharge') Object.assign(values, { couple_charge_Nm: 2.8, courant_A: 1.6, puissance_W: 19.2, vitesse_encodeur_brute_RPM: 85, vitesse_encodeur_filtree_RPM: 86 });
 return Object.fromEntries(Object.entries(values).map(([k,v]) => [k, String(v)]));
}
export function coerceTelemetry(values: FormValues): Telemetry {
 const result: Record<string, string | number> = { phase: values['phase'] ?? 'regime' };
 if (!['regime', 'demarrage'].includes(String(result['phase']))) throw new Error('phase');
 for (const group of groups) for (const [key] of group.fields) {
  const value = Number(values[key]);
  if (!Number.isFinite(value) || values[key]?.trim() === '') throw new Error(key);
  result[key] = key === 'counts' ? Math.round(value) : value;
 }
 return result as Telemetry;
}
export function mockPrediction(values: Telemetry): PredictionResponse {
 let key = 'sain'; let anomalies: string[] = [];
 if (values.temperature_mesuree_C > 70) { key = 'surchauffe'; anomalies = ['temperature_mesuree_C', 'temperature_filtree_C']; }
 else if (values.courant_A > 1) { key = 'surcharge'; anomalies = ['courant_A', 'couple_charge_Nm', 'vitesse_encodeur_filtree_RPM']; }
 else if (Math.abs(values.ax_g) > .3) { key = 'desequilibre'; anomalies = ['ax_g', 'ay_g', 'vibration_rms_g']; }
 else if (values.vibration_rms_g > .15) { key = 'usure_roulements'; anomalies = ['vibration_rms_g', 'az_dynamique_g']; }
 return { predicted_class: key, confidence: .972, probabilities: Object.fromEntries(classes.map(c => [c, c === key ? .972 : .007])), anomalous_features: anomalies };
}
export function mockRag(request: RagRequest): RagResponse {
 const fr = request.language === 'fr'; const prediction = request.active_prediction;
 const state = prediction ? classLabel(prediction.predicted_class, request.language) : (fr ? 'non évalué' : 'not evaluated');
 const fault = prediction && prediction.predicted_class !== 'sain';
 return { answer: fr ? `### Évaluation technique\nÉtat du moteur : **${state}**. ${fault ? 'Une anomalie est présente dans les mesures jointes.' : 'Les mesures disponibles ne signalent pas de défaut critique.'}\n\n1. ${fault ? 'Arrêter le moteur en toute sécurité avant toute inspection.' : 'Continuer la surveillance des tendances de température et de vibration.'}\n2. Vérifier les roulements, les fixations et l’alignement de l’arbre.\n3. Comparer le courant et la température aux limites du fabricant.\n\n**Simulation hors ligne** — recommandations illustratives, à confirmer avec la documentation du fabricant.` : `### Technical assessment\nMotor condition: **${state}**. ${fault ? 'The attached telemetry indicates an abnormal operating condition.' : 'The available readings do not indicate a critical fault.'}\n\n1. ${fault ? 'Safely stop and isolate the motor before inspection.' : 'Continue monitoring temperature and vibration trends.'}\n2. Inspect bearings, mounting bolts, and shaft alignment.\n3. Compare current draw and temperature against manufacturer limits.\n\n**Offline simulation** — illustrative guidance; verify against manufacturer documentation.`, sources: [{ document: fr ? 'Guide de maintenance — exemple simulé' : 'Maintenance handbook — simulated example', section: fr ? '4.2 · Inspection du moteur' : '4.2 · Motor inspection', excerpt: fr ? 'Isoler l’alimentation avant toute intervention. Contrôler les roulements et l’alignement.' : 'Isolate the power supply before maintenance. Inspect bearing condition and shaft alignment.', score: .94 }] };
}
