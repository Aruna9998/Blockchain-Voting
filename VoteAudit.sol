// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract VoteAudit {

    struct AuditRecord {
        string constituency;
        string district;
        string aiDecision;
        bytes32 dataHash;
        uint256 timestamp;
    }

    AuditRecord[] public records;

    function storeAudit(
        string memory _constituency,
        string memory _district,
        string memory _aiDecision,
        bytes32 _dataHash
    ) public {
        records.push(
            AuditRecord(
                _constituency,
                _district,
                _aiDecision,
                _dataHash,
                block.timestamp
            )
        );
    }

    function getRecord(uint index) public view returns (
        string memory,
        string memory,
        string memory,
        bytes32,
        uint256
    ) {
        AuditRecord memory r = records[index];
        return (
            r.constituency,
            r.district,
            r.aiDecision,
            r.dataHash,
            r.timestamp
        );
    }

    function totalRecords() public view returns (uint) {
        return records.length;
    }
}
