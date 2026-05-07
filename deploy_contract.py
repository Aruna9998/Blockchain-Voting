from solcx import compile_standard, install_solc
from web3 import Web3
import json

install_solc("0.8.0")


with open("VoteAudit.sol", "r") as file:
    contract_source = file.read()


compiled_sol = compile_standard(
    {
        "language": "Solidity",
        "sources": {"VoteAudit.sol": {"content": contract_source}},
        "settings": {
            "outputSelection": {
                "*": {
                    "*": ["abi", "evm.bytecode"]
                }
            }
        },
    },
    solc_version="0.8.0",
)

abi = compiled_sol["contracts"]["VoteAudit.sol"]["VoteAudit"]["abi"]
bytecode = compiled_sol["contracts"]["VoteAudit.sol"]["VoteAudit"]["evm"]["bytecode"]["object"]


w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
account = w3.eth.accounts[0]

contract = w3.eth.contract(abi=abi, bytecode=bytecode)
tx_hash = contract.constructor().transact({"from": account})
tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

print("Contract deployed at:", tx_receipt.contractAddress)


with open("contract_details.json", "w") as f:
    json.dump(
        {
            "address": tx_receipt.contractAddress,
            "abi": abi
        },
        f
    )
