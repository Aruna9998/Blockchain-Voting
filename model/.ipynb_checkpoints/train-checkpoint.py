import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from catboost import CatBoostClassifier
import os

df = pd.read_csv("data/dataset.csv")


X = df.drop(columns=["anomaly_label"])
y = df["anomaly_label"].map({"NORMAL": 0, "ANOMALY": 1})

categorical_features = [
    X.columns.get_loc(col)
    for col in ["CONSTITUENCY", "DISTRICT"]
]


X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


model = CatBoostClassifier(
    iterations=500,
    learning_rate=0.05,
    depth=6,
    loss_function="Logloss",
    eval_metric="F1",
    auto_class_weights="Balanced",
    verbose=100,
    random_seed=42
)

model.fit(
    X_train,
    y_train,
    cat_features=categorical_features,
    eval_set=(X_test, y_test)
)

y_pred = model.predict(X_test)

print("\n=== Classification Report ===\n")
print(classification_report(y_test, y_pred))

print("\n=== Confusion Matrix ===\n")
print(confusion_matrix(y_test, y_pred))


os.makedirs("model", exist_ok=True)
model.save_model("model/catboost_anomaly_model.cbm")

print("\n CatBoost model saved successfully!")
