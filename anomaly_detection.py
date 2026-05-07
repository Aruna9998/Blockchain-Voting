import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt


df = pd.read_csv("data/kerala_votes.csv")


features = [
    "%LDF", "%UDF", "%NDA",
    "%NOTA", "%POSTAL", "%LEAD"
]

X = df[features]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)


model = IsolationForest(
    n_estimators=100,
    contamination=0.1,  
    random_state=42
)

df["anomaly"] = model.fit_predict(X_scaled)
df["anomaly_score"] = model.decision_function(X_scaled)

df["anomaly_label"] = df["anomaly"].apply(
    lambda x: "ANOMALY" if x == -1 else "NORMAL"
)


print("\n=== ANOMALY DETECTION RESULTS ===\n")
print(df[[
    "CONSTITUENCY",
    "DISTRICT",
    "WINNER",
    "%LEAD",
    "%POSTAL",
    "anomaly_label"
]])


df.to_csv("data/anomaly_results.csv", index=False)
print("\nResults saved to data/anomaly_results.csv")


output_columns = [
    "CONSTITUENCY",
    "DISTRICT",
    "%LDF", "%UDF", "%NDA",
    "%NOTA", "%POSTAL", "%LEAD",
    "anomaly_label"
]

df_output = df[output_columns]

df_output.to_csv(
    "data/training_features_with_labels.csv",
    index=False
)

print("\nCSV with features + constituency info saved as:")
print("data/training_features_with_labels.csv")


plt.figure(figsize=(8, 5))
colors = df["anomaly"].map({1: "blue", -1: "red"})

plt.scatter(df["%LEAD"], df["%POSTAL"], c=colors)
plt.xlabel("Lead Percentage")
plt.ylabel("Postal Vote Percentage")
plt.title("Voting Anomaly Detection (Red = Anomaly)")
plt.show()
