import pandas as pd
from catboost import CatBoostClassifier


model = CatBoostClassifier()
model.load_model("model/catboost_anomaly_model.cbm")


new_data = {
    "CONSTITUENCY": "Udumbanchola",
    "DISTRICT": "Idukki",
    "%LDF": 61.79653248,
    "%UDF": 31.20612687,
    "%NDA": 5.756314936,
    "%NOTA": 0.548638785,
    "%POSTAL": 1.929419657,
    "%LEAD": 30.59040561
}

df_new = pd.DataFrame([new_data])


prediction = model.predict(df_new)[0]
probability = model.predict_proba(df_new)[0][1]

label = "ANOMALY" if prediction == 1 else "NORMAL"

print("Prediction :", label)
print("Anomaly Probability :", round(probability, 4))
