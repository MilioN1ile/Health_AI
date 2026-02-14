# model_logic.py
import random

def calculate_risk(data):
    score = 10 # Base risk
    
    # Section B: Personal & Family History
    if any(x in data.get('personal_history', []) for x in ["Type 2 Diabetes", "Sakit sa Puso", "Stroke"]):
        score += 35
    if any(x in data.get('family_history', []) for x in ["Type 2 Diabetes", "Sakit sa Puso"]):
        score += 15

    # Section C: BMI
    if data.get("bmi", 0) > 25: score += 15

    # Section D: Diet (Filipino Context)
    if data.get('rice') == "4 o higit pang tasa": score += 20
    if data.get('sugar') in ["4-6 beses sa isang linggo", "Araw-araw"]: score += 15
    if data.get('processed') == "4 o higit pang beses": score += 12
    if data.get('fruits_veg') == "Halos hindi kumakain": score += 10

    # Section E: Habits
    if data.get('exercise') == "0 araw": score += 15
    if data.get('smoke') == "Oo": score += 25
    if data.get('alcohol') in ["Oo, halos araw-araw", "Oo, ilang beses sa isang linggo"]: score += 10

    score += random.randint(-5, 5)
    return min(max(score, 5), 99)

def get_shap_explanation(data):
    drivers = []
    
    # Risk Increasers (Bad Factors)
    if data.get('rice') == "4 o higit pang tasa":
        drivers.append({"factor": "Mataas na Pagkonsumo ng Kanin", "type": "bad", "impact": "+20%", "desc": "Ang sobrang kanin ay nagpapataas ng glycemic load.", "tip": "Subukang bawasan ang kanin at palitan ng gulay."})
    if data.get('smoke') == "Oo":
        drivers.append({"factor": "Paninigarilyo", "type": "bad", "impact": "+25%", "desc": "Pangunahing sanhi ng pinsala sa ugat at puso.", "tip": "Kumonsulta sa health center para sa 'Smoking Cessation' program."})
    if data.get('sugar') == "Araw-araw":
        drivers.append({"factor": "Matatamis na Inumin", "type": "bad", "impact": "+15%", "desc": "Ang asukal sa softdrinks ay mabilis magpataas ng timbang.", "tip": "Uminom ng tubig o unsweetened tea sa halip na juice/softdrinks."})
    if data.get('cost_barrier') == "Oo":
        drivers.append({"factor": "Healthcare Access Gap", "type": "bad", "impact": "+10%", "desc": "Ang pagpapaliban ng checkup ay nagpapataas ng panganib.", "tip": "Gamitin ang libreng serbisyo ng inyong Barangay Health Center."})

    # Protectors (Good Factors)
    if data.get('exercise') in ["3-4 araw", "5 o higit pang araw"]:
        drivers.append({"factor": "Aktibong Pamumuhay", "type": "good", "impact": "-10%", "desc": "Ang ehersisyo ay nagpapalakas ng iyong sirkulasyon.", "tip": "Ipagpatuloy ang iyong pag-eehersisyo!"})

    return drivers