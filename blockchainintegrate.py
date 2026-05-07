from web3 import Web3
import json
import hashlib

with open("contract_details.json", "r") as f:
    contract_data = json.load(f)

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))

contract = w3.eth.contract(
    address=contract_data["address"],
    abi=contract_data["abi"]
)


total = contract.functions.totalRecords().call()
print("Total records on blockchain:", total)

index = total - 1  


record = contract.functions.getRecord(index).call()

constituency, district, decision, stored_hash, timestamp = record

print("\n=== Blockchain Stored Data ===")
print("Constituency :", constituency)
print("District     :", district)
print("AI Decision  :", decision)
print("Hash         :", stored_hash.hex())
print("Timestamp    :", timestamp)


original_data = "Alappuzha|Alappuzha|48.5|30.2|18.1|0.4|3.1|18.3"
recomputed_hash = hashlib.sha256(original_data.encode()).hexdigest()

print("\nRecomputed Hash:", recomputed_hash)

if recomputed_hash == stored_hash.hex():
    print(" VERIFICATION SUCCESSFUL: Data is NOT tampered")
else:
    print(" VERIFICATION FAILED: Data TAMPERED")
