import tkinter as tk
from tkinter import messagebox
import pandas as pd
from catboost import CatBoostClassifier
from web3 import Web3
import json
import hashlib
import os


model = CatBoostClassifier()
model.load_model("model/catboost_anomaly_model.cbm")


if not os.path.exists("contract_details.json"):
    messagebox.showerror("Error", "Contract not deployed yet!")
    exit()

with open("contract_details.json", "r") as f:
    contract_data = json.load(f)

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
account = w3.eth.accounts[0]

contract = w3.eth.contract(
    address=contract_data["address"],
    abi=contract_data["abi"]
)


root = tk.Tk()
root.title("Voting AI + Blockchain System")
root.geometry("550x450")

fields = ["CONSTITUENCY", "DISTRICT", "%LDF", "%UDF", "%NDA", "%NOTA", "%POSTAL", "%LEAD"]
entries = {}

for i, field in enumerate(fields):
    tk.Label(root, text=field).grid(row=i, column=0, padx=10, pady=5, sticky='w')
    entry = tk.Entry(root, width=20)
    entry.grid(row=i, column=1, padx=10, pady=5)
    entries[field] = entry


def store_record():
    try:

        record_data = {f: entries[f].get() for f in fields}
        df_input = pd.DataFrame([{
            k: float(v) if k not in ["CONSTITUENCY","DISTRICT"] else v
            for k,v in record_data.items()
        }])

        pred = model.predict(df_input)[0]
        decision = "ANOMALY" if pred == 1 else "NORMAL"


        vote_string = "|".join([record_data[f] for f in fields])
        data_hash = hashlib.sha256(vote_string.encode()).hexdigest()

        tx = contract.functions.storeAudit(
            record_data["CONSTITUENCY"],
            record_data["DISTRICT"],
            decision,
            bytes.fromhex(data_hash)
        ).transact({"from": account})

        w3.eth.wait_for_transaction_receipt(tx)

        messagebox.showinfo("Success", f" Stored on blockchain\nAI Decision: {decision}")

    except Exception as e:
        messagebox.showerror("Error", str(e))


def verify_record():
    try:

        total = contract.functions.totalRecords().call()
        if total == 0:
            messagebox.showinfo("Info", "No records on blockchain yet!")
            return

        record = contract.functions.getRecord(total-1).call()
        b_const, b_dist, b_decision, b_hash, b_time = record


        record_data = {f: entries[f].get() for f in fields}
        vote_string = "|".join([record_data[f] for f in fields])
        recomputed_hash = hashlib.sha256(vote_string.encode()).hexdigest()

        if recomputed_hash == b_hash.hex():
            msg = f" Blockchain Verification SUCCESSFUL\nStored Decision: {b_decision}"
        else:
            msg = f" Blockchain Verification FAILED\nStored Decision: {b_decision}"

        messagebox.showinfo("Verification Result", msg)

    except Exception as e:
        messagebox.showerror("Error", str(e))


tk.Button(root, text="Store AI Prediction", command=store_record, bg="green", fg="white").grid(
    row=len(fields), column=0, pady=20, padx=10
)
tk.Button(root, text="Verify Blockchain Record", command=verify_record, bg="blue", fg="white").grid(
    row=len(fields), column=1, pady=20, padx=10
)

root.mainloop()
