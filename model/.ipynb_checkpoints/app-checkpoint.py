from flask import Flask, render_template, request, flash
import pandas as pd
from catboost import CatBoostClassifier
from web3 import Web3
import json, hashlib, os

app = Flask(__name__)
app.secret_key = "voting_ai_blockchain"

# ------------------ Load AI Model ------------------
model = CatBoostClassifier()
model.load_model("model/catboost_anomaly_model.cbm")

# ------------------ Load Blockchain ------------------
if not os.path.exists("contract_details.json"):
    raise Exception("Contract not deployed yet!")

with open("contract_details.json", "r") as f:
    contract_data = json.load(f)

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
account = w3.eth.accounts[0]

contract = w3.eth.contract(
    address=contract_data["address"],
    abi=contract_data["abi"]
)

FIELDS = ["CONSTITUENCY", "DISTRICT", "%LDF", "%UDF", "%NDA", "%NOTA", "%POSTAL", "%LEAD"]

# ------------------ Routes ------------------
@app.route("/", methods=["GET", "POST"])
def index():
    decision = None

    if request.method == "POST":
        try:
            record_data = {f: request.form.get(f) for f in FIELDS}

            df_input = pd.DataFrame([{
                k: float(v) if k not in ["CONSTITUENCY", "DISTRICT"] else v
                for k, v in record_data.items()
            }])

            pred = model.predict(df_input)[0]
            decision = "ANOMALY" if pred == 1 else "NORMAL"

            vote_string = "|".join([record_data[f] for f in FIELDS])
            data_hash = hashlib.sha256(vote_string.encode()).hexdigest()

            tx = contract.functions.storeAudit(
                record_data["CONSTITUENCY"],
                record_data["DISTRICT"],
                decision,
                bytes.fromhex(data_hash)
            ).transact({"from": account})

            w3.eth.wait_for_transaction_receipt(tx)

            flash(f"Stored on blockchain | AI Decision: {decision}", "success")

        except Exception as e:
            flash(str(e), "danger")

    return render_template("index.html", fields=FIELDS, decision=decision)


@app.route("/verify", methods=["POST"])
def verify():
    try:
        total = contract.functions.totalRecords().call()
        if total == 0:
            flash("No records on blockchain yet!", "warning")
            return render_template("index.html", fields=FIELDS)

        record = contract.functions.getRecord(total - 1).call()
        b_const, b_dist, b_decision, b_hash, b_time = record

        record_data = {f: request.form.get(f) for f in FIELDS}
        vote_string = "|".join([record_data[f] for f in FIELDS])
        recomputed_hash = hashlib.sha256(vote_string.encode()).hexdigest()

        if recomputed_hash == b_hash.hex():
            flash(f"Blockchain verification SUCCESS | Stored Decision: {b_decision}", "success")
        else:
            flash(f"Blockchain verification FAILED | Stored Decision: {b_decision}", "danger")

    except Exception as e:
        flash(str(e), "danger")

    return render_template("index.html", fields=FIELDS)


if __name__ == "__main__":
    app.run(debug=True)
