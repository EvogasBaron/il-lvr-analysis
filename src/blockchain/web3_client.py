"""Web3.py client for ILCreditToken (ERC-20) and ILRiskRegistry (RBAC + IPFS)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from web3 import Web3

RISK_STATUS_LABELS = {0: "PENDING", 1: "SAFE", 2: "WARNING", 3: "CRITICAL"}


class ILRiskWeb3Client:
    """High-level Web3.py wrapper for interacting with deployed IL-LVR contracts."""

    def __init__(
        self,
        rpc_url: str | None = None,
        deployment_path: Path | str | None = None,
        web3_instance: Web3 | None = None,
    ) -> None:
        root_dir = Path(__file__).resolve().parent.parent.parent
        self.deployment_path = (
            Path(deployment_path)
            if deployment_path
            else root_dir / "blockchain" / "deployments" / "latest.json"
        )
        self.rpc_url = (rpc_url or os.getenv("RPC_URL", "http://127.0.0.1:8545")).strip()
        self.w3 = web3_instance or Web3(Web3.HTTPProvider(self.rpc_url))

        self.deployment: dict[str, Any] = {}
        self.token_contract = None
        self.registry_contract = None
        if self.deployment_path.exists():
            self._load_deployment()

    def _load_deployment(self) -> None:
        self.deployment = json.loads(self.deployment_path.read_text(encoding="utf-8"))
        contracts = self.deployment.get("contracts", {})
        token_info = contracts.get("ILCreditToken", {})
        registry_info = contracts.get("ILRiskRegistry", {})
        if token_info.get("address") and token_info.get("abi"):
            self.token_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(token_info["address"]),
                abi=token_info["abi"],
            )
        if registry_info.get("address") and registry_info.get("abi"):
            self.registry_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(registry_info["address"]),
                abi=registry_info["abi"],
            )

    def is_connected(self) -> bool:
        try:
            return bool(self.w3.is_connected())
        except Exception:
            return False

    def get_connection_status(self) -> dict[str, Any]:
        connected = self.is_connected()
        accounts: list[str] = []
        chain_id = None
        block_number = None
        if connected:
            try:
                chain_id = self.w3.eth.chain_id
                block_number = self.w3.eth.block_number
                accounts = list(self.w3.eth.accounts)
            except Exception:
                pass
        return {
            "connected": connected,
            "rpc_url": self.rpc_url,
            "chain_id": chain_id,
            "block_number": block_number,
            "accounts": accounts,
            "has_deployment": self.token_contract is not None and self.registry_contract is not None,
            "token_address": self.token_contract.address if self.token_contract else None,
            "registry_address": self.registry_contract.address if self.registry_contract else None,
        }

    def _send_tx(self, fn_call: Any, sender: str, private_key: str | None = None) -> dict[str, Any]:
        checksum_sender = Web3.to_checksum_address(sender)
        if private_key:
            nonce = self.w3.eth.get_transaction_count(checksum_sender)
            tx = fn_call.build_transaction(
                {
                    "from": checksum_sender,
                    "nonce": nonce,
                    "gas": 1_500_000,
                    "gasPrice": self.w3.eth.gas_price,
                }
            )
            signed = self.w3.eth.account.sign_transaction(tx, private_key=private_key)
            tx_hash = self.w3.eth.send_raw_transaction(signed.raw_transaction)
        else:
            tx_hash = fn_call.transact({"from": checksum_sender})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        return {
            "tx_hash": receipt.transactionHash.hex(),
            "status": int(receipt.status),
            "gas_used": int(receipt.gasUsed),
            "block_number": int(receipt.blockNumber),
        }

    def get_eth_balance(self, address: str) -> float:
        wei = self.w3.eth.get_balance(Web3.to_checksum_address(address))
        return float(Web3.from_wei(wei, "ether"))

    def get_token_balance(self, address: str) -> float:
        if not self.token_contract:
            raise RuntimeError("ILCreditToken contract is not loaded.")
        raw = self.token_contract.functions.balanceOf(Web3.to_checksum_address(address)).call()
        return float(Web3.from_wei(raw, "ether"))

    def get_user_role(self, address: str) -> str:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        return str(self.registry_contract.functions.getUserRole(Web3.to_checksum_address(address)).call())

    def get_access_fee(self) -> float:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        raw = self.registry_contract.functions.accessFee().call()
        return float(Web3.from_wei(raw, "ether"))

    def register_risk_report(
        self,
        sender: str,
        pool_name: str,
        tick_lower: int,
        tick_upper: int,
        horizon_days: int,
        predicted_il_bps: int,
        pdf_cid: str,
        image_cid: str,
        metadata_cid: str,
        is_encrypted: bool = True,
        private_key: str | None = None,
    ) -> dict[str, Any]:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        fn = self.registry_contract.functions.registerRiskReport(
            pool_name,
            int(tick_lower),
            int(tick_upper),
            int(horizon_days),
            int(predicted_il_bps),
            pdf_cid,
            image_cid,
            metadata_cid,
            bool(is_encrypted),
        )
        return self._send_tx(fn, sender, private_key=private_key)

    def verify_risk_threshold(
        self,
        sender: str,
        report_id: int,
        max_allowed_il_bps: int,
        private_key: str | None = None,
    ) -> dict[str, Any]:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        fn = self.registry_contract.functions.verifyRiskThreshold(
            int(report_id), int(max_allowed_il_bps)
        )
        return self._send_tx(fn, sender, private_key=private_key)

    def unlock_report_with_token(
        self,
        sender: str,
        report_id: int,
        private_key: str | None = None,
    ) -> dict[str, Any]:
        if not self.registry_contract or not self.token_contract:
            raise RuntimeError("Contracts are not loaded.")
        fee_wei = self.registry_contract.functions.accessFee().call()
        approve_receipt = None
        if fee_wei > 0:
            approve_fn = self.token_contract.functions.approve(
                self.registry_contract.address, fee_wei
            )
            approve_receipt = self._send_tx(approve_fn, sender, private_key=private_key)
        unlock_fn = self.registry_contract.functions.unlockReportWithToken(int(report_id))
        unlock_receipt = self._send_tx(unlock_fn, sender, private_key=private_key)
        return {"approve": approve_receipt, "unlock": unlock_receipt}

    def can_access_report(self, report_id: int, user_address: str) -> bool:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        return bool(
            self.registry_contract.functions.canAccessEncryptedCids(
                int(report_id), Web3.to_checksum_address(user_address)
            ).call()
        )

    def get_report(self, report_id: int) -> dict[str, Any]:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        row = self.registry_contract.functions.getReport(int(report_id)).call()
        return {
            "id": int(row[0]),
            "pool_name": str(row[1]),
            "tick_lower": int(row[2]),
            "tick_upper": int(row[3]),
            "horizon_days": int(row[4]),
            "predicted_il_bps": int(row[5]),
            "pdf_cid": str(row[6]),
            "image_cid": str(row[7]),
            "metadata_cid": str(row[8]),
            "is_encrypted": bool(row[9]),
            "locked": bool(row[10]),
            "status_code": int(row[11]),
            "status": RISK_STATUS_LABELS.get(int(row[11]), "UNKNOWN"),
            "analyst": str(row[12]),
            "created_at": int(row[13]),
        }

    def list_reports(self) -> list[dict[str, Any]]:
        if not self.registry_contract:
            return []
        total = int(self.registry_contract.functions.getReportCount().call())
        return [self.get_report(i) for i in range(1, total + 1)]

    def mint_tokens(
        self, sender: str, to_address: str, amount_ilc: float, private_key: str | None = None
    ) -> dict[str, Any]:
        if not self.token_contract:
            raise RuntimeError("ILCreditToken contract is not loaded.")
        amount_wei = Web3.to_wei(amount_ilc, "ether")
        fn = self.token_contract.functions.mint(Web3.to_checksum_address(to_address), amount_wei)
        return self._send_tx(fn, sender, private_key=private_key)

    def transfer_tokens(
        self, sender: str, to_address: str, amount_ilc: float, private_key: str | None = None
    ) -> dict[str, Any]:
        if not self.token_contract:
            raise RuntimeError("ILCreditToken contract is not loaded.")
        amount_wei = Web3.to_wei(amount_ilc, "ether")
        fn = self.token_contract.functions.transfer(Web3.to_checksum_address(to_address), amount_wei)
        return self._send_tx(fn, sender, private_key=private_key)

    def assign_role(
        self, sender: str, target_address: str, role_name: str, private_key: str | None = None
    ) -> dict[str, Any]:
        if not self.registry_contract:
            raise RuntimeError("ILRiskRegistry contract is not loaded.")
        target = Web3.to_checksum_address(target_address)
        role_upper = role_name.upper().strip()
        if role_upper == "ANALYST":
            fn = self.registry_contract.functions.assignAnalyst(target)
        elif role_upper == "VIEWER":
            fn = self.registry_contract.functions.assignViewer(target)
        else:
            raise ValueError("Role must be ANALYST or VIEWER.")
        return self._send_tx(fn, sender, private_key=private_key)
