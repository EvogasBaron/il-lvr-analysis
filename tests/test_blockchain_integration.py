"""Integration tests for AES-256/RSA-2048 crypto, IPFS (PDF/PNG/JSON), and Web3.py client."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from web3 import EthereumTesterProvider, Web3

from src.blockchain.crypto_utils import (
    decrypt_payload_hybrid,
    encrypt_payload_hybrid,
    generate_rsa_keypair,
)
from src.blockchain.ipfs_client import IPFSClient
from src.blockchain.web3_client import ILRiskWeb3Client

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_hybrid_aes_rsa_roundtrip():
    priv_pem, pub_pem = generate_rsa_keypair(2048)
    sample_data = b"%PDF-1.4\nSample Uniswap v3 IL/LVR sensitive report\n"

    encrypted = encrypt_payload_hybrid(
        sample_data, pub_pem, filename="report.pdf", content_type="application/pdf"
    )
    assert sample_data not in encrypted

    decrypted, meta = decrypt_payload_hybrid(encrypted, priv_pem)
    assert decrypted == sample_data
    assert meta["scheme"] == "AES-256-GCM+RSA-2048-OAEP"
    assert meta["filename"] == "report.pdf"


def test_ipfs_three_data_types_upload_and_retrieve(tmp_path: Path):
    client = IPFSClient(local_store_dir=tmp_path / "ipfs", pinata_jwt="")
    assert client.mode == "local_ipfs"

    pdf_bytes = (ROOT_DIR / "reports" / "summary_report_sample.pdf").read_bytes()
    png_bytes = next((ROOT_DIR / "reports" / "figures").glob("*.png")).read_bytes()
    json_bytes = json.dumps({"pool": "WETH/USDC 0.05%", "horizon": 7}).encode("utf-8")

    res_pdf = client.upload_bytes(pdf_bytes, "summary.pdf", "pdf")
    res_png = client.upload_bytes(png_bytes, "chart.png", "png")
    res_json = client.upload_bytes(json_bytes, "meta.json", "json")

    assert res_pdf.cid.startswith("QmLocal")
    assert res_png.cid.startswith("QmLocal")
    assert res_json.cid.startswith("QmLocal")

    got_pdf, _ = client.retrieve_bytes(res_pdf.cid)
    got_png, _ = client.retrieve_bytes(res_png.cid)
    got_json, _ = client.retrieve_bytes(res_json.cid)

    assert got_pdf == pdf_bytes
    assert got_png == png_bytes
    assert got_json == json_bytes


def test_web3_client_end_to_end_with_eth_tester(tmp_path: Path):
    token_artifact_path = (
        ROOT_DIR
        / "blockchain"
        / "artifacts"
        / "contracts"
        / "ILCreditToken.sol"
        / "ILCreditToken.json"
    )
    registry_artifact_path = (
        ROOT_DIR
        / "blockchain"
        / "artifacts"
        / "contracts"
        / "ILRiskRegistry.sol"
        / "ILRiskRegistry.json"
    )
    if not (token_artifact_path.exists() and registry_artifact_path.exists()):
        pytest.skip("Hardhat artifacts not found; run `npx hardhat test` first.")

    token_art = json.loads(token_artifact_path.read_text(encoding="utf-8"))
    reg_art = json.loads(registry_artifact_path.read_text(encoding="utf-8"))

    w3 = Web3(EthereumTesterProvider())
    admin, analyst, viewer = w3.eth.accounts[:3]

    # Deploy ILCreditToken
    Token = w3.eth.contract(abi=token_art["abi"], bytecode=token_art["bytecode"])
    tx_t = Token.constructor(admin).transact({"from": admin})
    token_addr = w3.eth.wait_for_transaction_receipt(tx_t).contractAddress

    # Deploy ILRiskRegistry (10 ILC fee)
    Reg = w3.eth.contract(abi=reg_art["abi"], bytecode=reg_art["bytecode"])
    tx_r = Reg.constructor(admin, token_addr, Web3.to_wei(10, "ether")).transact({"from": admin})
    reg_addr = w3.eth.wait_for_transaction_receipt(tx_r).contractAddress

    token_contract = w3.eth.contract(address=token_addr, abi=token_art["abi"])
    burner_role = token_contract.functions.BURNER_ROLE().call()
    w3.eth.wait_for_transaction_receipt(
        token_contract.functions.grantRole(burner_role, reg_addr).transact({"from": admin})
    )

    deploy_file = tmp_path / "latest.json"
    deploy_file.write_text(
        json.dumps(
            {
                "contracts": {
                    "ILCreditToken": {"address": token_addr, "abi": token_art["abi"]},
                    "ILRiskRegistry": {"address": reg_addr, "abi": reg_art["abi"]},
                }
            }
        ),
        encoding="utf-8",
    )

    client = ILRiskWeb3Client(deployment_path=deploy_file, web3_instance=w3)
    assert client.is_connected()

    # Assign RBAC roles & mint tokens
    client.assign_role(admin, analyst, "ANALYST")
    client.assign_role(admin, viewer, "VIEWER")
    client.mint_tokens(admin, viewer, 50.0)
    assert client.get_user_role(analyst) == "ANALYST"
    assert client.get_user_role(viewer) == "VIEWER"
    assert client.get_token_balance(viewer) == pytest.approx(50.0)

    # Register & Verify report via Web3.py
    client.register_risk_report(
        sender=analyst,
        pool_name="WETH/USDC 0.05%",
        tick_lower=-1000,
        tick_upper=1000,
        horizon_days=7,
        predicted_il_bps=245,
        pdf_cid="QmPdf123",
        image_cid="QmPng456",
        metadata_cid="QmJson789",
        is_encrypted=True,
    )
    client.verify_risk_threshold(analyst, 1, 300)
    report = client.get_report(1)
    assert report["status"] == "WARNING"

    # Viewer cannot access before paying 10 ILC; after unlock, access granted and balance = 40 ILC
    assert client.can_access_report(1, viewer) is False
    client.unlock_report_with_token(viewer, 1)
    assert client.can_access_report(1, viewer) is True
    assert client.get_token_balance(viewer) == pytest.approx(40.0)
