# from flask import Flask, render_template, request, flash
# import pandas as pd
# from catboost import CatBoostClassifier
# from web3 import Web3
# import json, hashlib, os

# app = Flask(__name__)
# app.secret_key = "voting_ai_blockchain"

# # ------------------ Load AI Model ------------------
# model = CatBoostClassifier()
# model.load_model("model/catboost_anomaly_model.cbm")

# # ------------------ Load Blockchain ------------------
# if not os.path.exists("contract_details.json"):
#     raise Exception("Contract not deployed yet!")

# with open("contract_details.json", "r") as f:
#     contract_data = json.load(f)

# w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
# account = w3.eth.accounts[0]

# contract = w3.eth.contract(
#     address=contract_data["address"],
#     abi=contract_data["abi"]
# )

# FIELDS = ["CONSTITUENCY", "DISTRICT", "%LDF", "%UDF", "%NDA", "%NOTA", "%POSTAL", "%LEAD"]

# # ------------------ Routes ------------------
# @app.route("/", methods=["GET", "POST"])
# def index():
#     decision = None

#     if request.method == "POST":
#         try:
#             record_data = {f: request.form.get(f) for f in FIELDS}

#             df_input = pd.DataFrame([{
#                 k: float(v) if k not in ["CONSTITUENCY", "DISTRICT"] else v
#                 for k, v in record_data.items()
#             }])

#             pred = model.predict(df_input)[0]
#             decision = "ANOMALY" if pred == 1 else "NORMAL"

#             vote_string = "|".join([record_data[f] for f in FIELDS])
#             data_hash = hashlib.sha256(vote_string.encode()).hexdigest()

#             tx = contract.functions.storeAudit(
#                 record_data["CONSTITUENCY"],
#                 record_data["DISTRICT"],
#                 decision,
#                 bytes.fromhex(data_hash)
#             ).transact({"from": account})

#             w3.eth.wait_for_transaction_receipt(tx)

#             flash(f"Stored on blockchain | AI Decision: {decision}", "success")

#         except Exception as e:
#             flash(str(e), "danger")

#     return render_template("index.html", fields=FIELDS, decision=decision)


# @app.route("/verify", methods=["POST"])
# def verify():
#     try:
#         total = contract.functions.totalRecords().call()
#         if total == 0:
#             flash("No records on blockchain yet!", "warning")
#             return render_template("index.html", fields=FIELDS)

#         record = contract.functions.getRecord(total - 1).call()
#         b_const, b_dist, b_decision, b_hash, b_time = record

#         record_data = {f: request.form.get(f) for f in FIELDS}
#         vote_string = "|".join([record_data[f] for f in FIELDS])
#         recomputed_hash = hashlib.sha256(vote_string.encode()).hexdigest()

#         if recomputed_hash == b_hash.hex():
#             flash(f"Blockchain verification SUCCESS | Stored Decision: {b_decision}", "success")
#         else:
#             flash(f"Blockchain verification FAILED | Stored Decision: {b_decision}", "danger")

#     except Exception as e:
#         flash(str(e), "danger")

#     return render_template("index.html", fields=FIELDS)


# if __name__ == "__main__":
#     app.run(debug=True)





from flask import Flask, render_template, request, flash
import pandas as pd
from catboost import CatBoostClassifier
from web3 import Web3
import json
import hashlib
import os

app = Flask(__name__)

# ------------------ Secret Key ------------------
app.secret_key = os.getenv("SECRET_KEY", "voting_ai_blockchain")

# ------------------ Load AI Model ------------------
model = CatBoostClassifier()
model.load_model("model/catboost_anomaly_model.cbm")

# ------------------ Load Blockchain ------------------

# Check contract file exists
if not os.path.exists("contract_details.json"):
    raise Exception("contract_details.json not found! Deploy contract first.")

# Load contract details
with open("contract_details.json", "r") as f:
    contract_data = json.load(f)

# Connect to Ganache
w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))

# Verify connection
if not w3.is_connected():
    raise Exception("Failed to connect to Ganache!")

print("Connected to Ganache")

# Load accounts
accounts = w3.eth.accounts

if len(accounts) == 0:
    raise Exception("No Ganache accounts found!")

account = accounts[0]

print("Using account:", account)

# Convert address to checksum address
contract_address = Web3.to_checksum_address(contract_data["address"])

# Verify contract deployed
code = w3.eth.get_code(contract_address)

if code == b'':
    raise Exception("No contract deployed at this address!")

print("Contract found at:", contract_address)

# Load contract
contract = w3.eth.contract(
    address=contract_address,
    abi=contract_data["abi"]
)

# Test contract connection
try:
    total = contract.functions.totalRecords().call()
    print("Contract connected successfully")
    print("Current total records:", total)

except Exception as e:
    raise Exception(f"Contract connection failed: {str(e)}")

# ------------------ Fields ------------------
FIELDS = [
    "CONSTITUENCY",
    "DISTRICT",
    "%LDF",
    "%UDF",
    "%NDA",
    "%NOTA",
    "%POSTAL",
    "%LEAD"
]

NUMERIC_FIELDS = [
    "%LDF",
    "%UDF",
    "%NDA",
    "%NOTA",
    "%POSTAL",
    "%LEAD"
]

# ------------------ Home Route ------------------
@app.route("/", methods=["GET", "POST"])
def index():

    decision = None

    if request.method == "POST":

        try:
            # ------------------ Read Form Data ------------------
            record_data = {}

            for field in FIELDS:
                value = request.form.get(field)

                if value is None or value.strip() == "":
                    raise ValueError(f"{field} cannot be empty")

                record_data[field] = value.strip()

            # ------------------ Validate Numeric Fields ------------------
            for field in NUMERIC_FIELDS:

                try:
                    value = float(record_data[field])

                except:
                    raise ValueError(f"{field} must be numeric")

                if value < 0:
                    raise ValueError(f"{field} cannot be negative")

            # ------------------ Prepare DataFrame ------------------
            df_input = pd.DataFrame([{
                k: float(v) if k in NUMERIC_FIELDS else v
                for k, v in record_data.items()
            }])

            # Ensure correct feature order
            df_input = df_input[FIELDS]

            # ------------------ AI Prediction ------------------
            pred = model.predict(df_input)[0]

            decision = "ANOMALY" if pred == 1 else "NORMAL"

            # Optional confidence score
            try:
                prob = model.predict_proba(df_input)[0][1]
                confidence = round(prob * 100, 2)

            except:
                confidence = None

            # ------------------ Generate Hash ------------------
            vote_string = "|".join([
                str(record_data.get(f, ""))
                for f in FIELDS
            ])

            data_hash = hashlib.sha256(
                vote_string.encode()
            ).hexdigest()

            # ------------------ Store on Blockchain ------------------
            tx = contract.functions.storeAudit(
                record_data["CONSTITUENCY"],
                record_data["DISTRICT"],
                decision,
                Web3.to_bytes(hexstr=data_hash)
            ).transact({
                "from": account,
                "gas": 3000000
            })

            receipt = w3.eth.wait_for_transaction_receipt(tx)

            print("Transaction successful")
            print("TX Hash:", receipt.transactionHash.hex())

            # ------------------ Flash Message ------------------
            if confidence is not None:

                flash(
                    f"Stored on blockchain | "
                    f"AI Decision: {decision} | "
                    f"Confidence: {confidence}%",
                    "success"
                )

            else:

                flash(
                    f"Stored on blockchain | AI Decision: {decision}",
                    "success"
                )

        except Exception as e:

            print("ERROR:", str(e))

            flash(str(e), "danger")

    return render_template(
        "index.html",
        fields=FIELDS,
        decision=decision
    )

# ------------------ Verify Route ------------------
@app.route("/verify", methods=["POST"])
def verify():

    try:
        # ------------------ Check Records ------------------
        total = contract.functions.totalRecords().call()

        if total == 0:

            flash(
                "No blockchain records found!",
                "warning"
            )

            return render_template(
                "index.html",
                fields=FIELDS
            )

        # ------------------ Get Latest Record ------------------
        record = contract.functions.getRecord(total - 1).call()

        b_const, b_dist, b_decision, b_hash, b_time = record

        # ------------------ Read Current Form ------------------
        record_data = {}

        for field in FIELDS:
            value = request.form.get(field, "")
            record_data[field] = value.strip()

        # ------------------ Recompute Hash ------------------
        vote_string = "|".join([
            str(record_data.get(f, ""))
            for f in FIELDS
        ])

        recomputed_hash = hashlib.sha256(
            vote_string.encode()
        ).hexdigest()

        blockchain_hash = b_hash.hex()

        # ------------------ Compare ------------------
        if recomputed_hash == blockchain_hash:

            flash(
                f"Blockchain verification SUCCESS | "
                f"Stored Decision: {b_decision}",
                "success"
            )

        else:

            flash(
                f"Blockchain verification FAILED | "
                f"Stored Decision: {b_decision}",
                "danger"
            )

    except Exception as e:

        print("VERIFY ERROR:", str(e))

        flash(str(e), "danger")

    return render_template(
        "index.html",
        fields=FIELDS
    )

# ------------------ Run App ------------------
if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
