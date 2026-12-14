"""DApp Web3.py (Streamlit) cho hệ thống Phân tích & Dự báo Rủi ro IL/LVR trên Uniswap v3.

Tích hợp:
1. Smart Contract (ILRiskRegistry & ILCreditToken) trên Local Hardhat / Sepolia Testnet
2. Tương tác on-chain qua Web3.py (gửi giao dịch, đọc dữ liệu, hiển thị trạng thái)
3. Mã hóa lai AES-256-GCM + RSA-2048-OAEP cho dữ liệu đầu vào/ra nhạy cảm
4. Lưu trữ phi tập trung IPFS (PDF, PNG, JSON) kèm kiểm soát truy cập RBAC
5. Quản trị & giao dịch Token ERC-20 (ILCreditToken - ILC)
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from src.blockchain.crypto_utils import (
    decrypt_payload_hybrid,
    encrypt_payload_hybrid,
    generate_rsa_keypair,
)
from src.blockchain.ipfs_client import IPFSClient
from src.blockchain.web3_client import ILRiskWeb3Client

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")

REPORTS_DIR = ROOT_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
TABLES_DIR = REPORTS_DIR / "tables"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

st.set_page_config(
    page_title="Uniswap v3 IL/LVR Risk DApp",
    page_icon="🛡️",
    layout="wide",
)


def init_rsa_keys() -> tuple[bytes, bytes]:
    """Khởi tạo hoặc lấy cặp khóa RSA-2048 trong session để mã hóa/giải mã AES key."""
    if "rsa_private_pem" not in st.session_state or "rsa_public_pem" not in st.session_state:
        priv_pem, pub_pem = generate_rsa_keypair(2048)
        st.session_state["rsa_private_pem"] = priv_pem
        st.session_state["rsa_public_pem"] = pub_pem
    return st.session_state["rsa_private_pem"], st.session_state["rsa_public_pem"]


def get_pool_presets() -> dict[str, dict]:
    return {
        "WETH/USDC 0.05%": {
            "tick_lower": -1000,
            "tick_upper": 1000,
            "default_il_bps": 245,
            "figure": FIGURES_DIR / "rq2_quantile_forecast_weth_usdc_005.png",
            "metadata": PROCESSED_DIR / "merged_weth_usdc_005_metadata.json",
        },
        "WETH/USDC 0.30%": {
            "tick_lower": -2000,
            "tick_upper": 2000,
            "default_il_bps": 190,
            "figure": FIGURES_DIR / "rq2_quantile_forecast_weth_usdc_030.png",
            "metadata": PROCESSED_DIR / "merged_weth_usdc_030_metadata.json",
        },
        "wstETH/ETH 0.01%": {
            "tick_lower": -50,
            "tick_upper": 50,
            "default_il_bps": 18,
            "figure": FIGURES_DIR / "rq2_quantile_forecast_wsteth_eth_001.png",
            "metadata": PROCESSED_DIR / "merged_wsteth_eth_001_metadata.json",
        },
        "USDC/USDT 0.01%": {
            "tick_lower": -20,
            "tick_upper": 20,
            "default_il_bps": 6,
            "figure": FIGURES_DIR / "rq2_quantile_forecast_usdc_usdt_001.png",
            "metadata": PROCESSED_DIR / "merged_usdc_usdt_001_metadata.json",
        },
    }


def main() -> None:
    st.title("🛡️ Uniswap v3 IL/LVR Risk Registry & Forecasting DApp")
    st.caption(
        "Hệ thống lai Off-chain Quant/ML + On-chain Smart Contract (Web3.py, IPFS + RBAC, AES-256/RSA-2048, ERC-20 ILC)"
    )

    priv_pem, pub_pem = init_rsa_keys()
    ipfs_client = IPFSClient()

    # Sidebar: Cấu hình mạng & tài khoản
    with st.sidebar:
        st.header("⚙️ Cấu hình Mạng & Ví")
        network_choice = st.radio(
            "Mạng Blockchain",
            ["Local Hardhat Node (127.0.0.1:8545)", "Ethereum Sepolia Testnet (.env)"],
        )
        default_rpc = (
            os.getenv("RPC_URL", "http://127.0.0.1:8545")
            if "Local" in network_choice
            else os.getenv("SEPOLIA_RPC_URL", "")
        )
        rpc_url = st.text_input("RPC URL", value=default_rpc)
        client = ILRiskWeb3Client(rpc_url=rpc_url)
        status = client.get_connection_status()

        if status["connected"]:
            st.success(f"Đã kết nối (Chain ID: {status['chain_id']}, Block #{status['block_number']})")
        else:
            st.error("Chưa kết nối được RPC Node. Hãy chạy `npx hardhat node` và `deploy:local`.")

        active_account = ""
        private_key_input = ""
        if status["accounts"]:
            active_account = st.selectbox("Chọn tài khoản thử nghiệm", status["accounts"])
        else:
            active_account = st.text_input("Địa chỉ ví (0x...)", value="")
            private_key_input = st.text_input(
                "Private Key (dùng cho Sepolia)", value=os.getenv("DEPLOYER_PRIVATE_KEY", ""), type="password"
            )

        st.divider()
        st.markdown(f"**IPFS Backend:** `{ipfs_client.mode}`")
        if st.button("🔄 Tạo cặp khóa RSA-2048 mới"):
            new_priv, new_pub = generate_rsa_keypair(2048)
            st.session_state["rsa_private_pem"] = new_priv
            st.session_state["rsa_public_pem"] = new_pub
            st.success("Đã tạo cặp khóa RSA-2048 mới!")

    # Các Tabs chính
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. Trạng thái On-chain & Kết quả DeFi",
            "2. Mã hóa, Upload IPFS & Đăng ký On-chain",
            "3. Xác minh Ngưỡng, Mở khóa Token & Truy xuất IPFS",
            "4. Quản trị ERC-20 (ILC) & RBAC",
        ]
    )

    # === TAB 1: TRẠNG THÁI ON-CHAIN & KẾT QUẢ DEFI ===
    with tab1:
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("📡 Thông tin Smart Contracts")
            st.json(
                {
                    "connected": status["connected"],
                    "chain_id": status["chain_id"],
                    "block_number": status["block_number"],
                    "ILCreditToken": status["token_address"],
                    "ILRiskRegistry": status["registry_address"],
                }
            )
        with col_b:
            st.subheader("👤 Trạng thái Tài khoản Hiện tại")
            if status["connected"] and status["has_deployment"] and active_account:
                try:
                    eth_bal = client.get_eth_balance(active_account)
                    ilc_bal = client.get_token_balance(active_account)
                    role = client.get_user_role(active_account)
                    fee = client.get_access_fee()
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Số dư ETH", f"{eth_bal:.4f} ETH")
                    m2.metric("Số dư ILC", f"{ilc_bal:,.2f} ILC")
                    m3.metric("Vai trò RBAC", role)
                    st.info(f"Phí mở khóa báo cáo trên Registry: **{fee:.2f} ILC**")
                except Exception as exc:
                    st.warning(f"Không đọc được trạng thái ví: {exc}")
            else:
                st.info("Hãy kết nối RPC và deploy contract để xem số dư và vai trò RBAC.")

        st.divider()
        st.subheader("📊 Dữ liệu Thực nghiệm DeFi Off-chain (từ Pipeline dự án)")
        rq2_path = TABLES_DIR / "rq2_forecast_comparison.csv"
        if rq2_path.exists():
            df_rq2 = pd.read_csv(rq2_path)
            st.dataframe(df_rq2.head(12), use_container_width=True)
        else:
            st.info("Chưa có bảng `reports/tables/rq2_forecast_comparison.csv`. Chạy `python main.py` để tạo.")

    # === TAB 2: MÃ HÓA AES/RSA, UPLOAD 3 LOẠI IPFS & ĐĂNG KÝ ON-CHAIN ===
    with tab2:
        st.subheader("🔐 Đẩy 3 loại dữ liệu lên IPFS (PDF, PNG, JSON) & Ghi lên Smart Contract")
        presets = get_pool_presets()
        pool_name = st.selectbox("Chọn Pool Uniswap v3", list(presets.keys()))
        preset = presets[pool_name]

        c1, c2, c3, c4 = st.columns(4)
        tick_lower = c1.number_input("tickLower", value=int(preset["tick_lower"]), step=10)
        tick_upper = c2.number_input("tickUpper", value=int(preset["tick_upper"]), step=10)
        horizon_days = c3.selectbox("Horizon (ngày)", [1, 7, 30], index=1)
        predicted_il_bps = c4.number_input(
            "IL dự báo (bps, 100 = 1%)", value=int(preset["default_il_bps"]), min_value=0, step=5
        )

        use_encryption = st.checkbox(
            "Mã hóa dữ liệu nhạy cảm bằng AES-256-GCM + RSA-2048 trước khi lưu IPFS",
            value=True,
        )
        sensitive_note = st.text_area(
            "Ghi chú cấu hình vị thế LP riêng tư (sẽ đưa vào Metadata JSON)",
            value=f"Vi the LP {pool_name}, von du kien $50,000, chien luoc Signal_Net_Utility.",
        )

        if st.button("🚀 Mã hóa, Upload IPFS (PDF + PNG + JSON) & Đăng ký On-chain", type="primary"):
            if not (status["connected"] and status["has_deployment"] and active_account):
                st.error("Chưa kết nối Smart Contract hoặc chưa chọn tài khoản.")
            else:
                try:
                    # 1. Chuẩn bị 3 loại dữ liệu: PDF, PNG, JSON
                    pdf_path = REPORTS_DIR / "summary_report_sample.pdf"
                    if not pdf_path.exists():
                        st.error("Thiếu file `reports/summary_report_sample.pdf`.")
                        st.stop()
                    pdf_bytes = pdf_path.read_bytes()

                    fig_path = preset["figure"]
                    if not fig_path.exists():
                        fig_path = next(FIGURES_DIR.glob("*.png"))
                    png_bytes = fig_path.read_bytes()

                    base_meta = {}
                    if preset["metadata"].exists():
                        base_meta = json.loads(preset["metadata"].read_text(encoding="utf-8"))
                    json_payload = json.dumps(
                        {
                            "pool": pool_name,
                            "tick_lower": int(tick_lower),
                            "tick_upper": int(tick_upper),
                            "horizon_days": int(horizon_days),
                            "predicted_il_bps": int(predicted_il_bps),
                            "analyst": active_account,
                            "private_note": sensitive_note,
                            "dataset_metadata": base_meta,
                        },
                        ensure_ascii=False,
                        indent=2,
                    ).encode("utf-8")

                    # 2. Mã hóa nếu bật
                    if use_encryption:
                        pdf_upload_bytes = encrypt_payload_hybrid(
                            pdf_bytes, pub_pem, pdf_path.name, "application/pdf"
                        )
                        png_upload_bytes = encrypt_payload_hybrid(
                            png_bytes, pub_pem, fig_path.name, "image/png"
                        )
                        json_upload_bytes = encrypt_payload_hybrid(
                            json_payload, pub_pem, "risk_metadata.json", "application/json"
                        )
                    else:
                        pdf_upload_bytes = pdf_bytes
                        png_upload_bytes = png_bytes
                        json_upload_bytes = json_payload

                    # 3. Upload lên IPFS
                    res_pdf = ipfs_client.upload_bytes(pdf_upload_bytes, "report.pdf", "pdf")
                    res_png = ipfs_client.upload_bytes(png_upload_bytes, "chart.png", "png")
                    res_json = ipfs_client.upload_bytes(json_upload_bytes, "metadata.json", "json")

                    # 4. Gửi giao dịch lên ILRiskRegistry
                    pk = private_key_input or None
                    tx_res = client.register_risk_report(
                        sender=active_account,
                        pool_name=pool_name,
                        tick_lower=int(tick_lower),
                        tick_upper=int(tick_upper),
                        horizon_days=int(horizon_days),
                        predicted_il_bps=int(predicted_il_bps),
                        pdf_cid=res_pdf.cid,
                        image_cid=res_png.cid,
                        metadata_cid=res_json.cid,
                        is_encrypted=use_encryption,
                        private_key=pk,
                    )

                    st.success("Đăng ký báo cáo lên Blockchain & IPFS thành công!")
                    st.json(
                        {
                            "tx_hash": tx_res["tx_hash"],
                            "gas_used": tx_res["gas_used"],
                            "block_number": tx_res["block_number"],
                            "ipfs_cids": {
                                "pdf": res_pdf.cid,
                                "png": res_png.cid,
                                "json": res_json.cid,
                            },
                        }
                    )
                except Exception as exc:
                    st.error(f"Giao dịch thất bại (kiểm tra ràng buộc logic / quyền RBAC): {exc}")

    # === TAB 3: XÁC MINH NGƯỠNG, MỞ KHÓA TOKEN & TRUY XUẤT IPFS ===
    with tab3:
        st.subheader("🔍 Danh sách Báo cáo On-chain & Truy xuất IPFS theo RBAC")
        if status["connected"] and status["has_deployment"]:
            reports = client.list_reports()
            if not reports:
                st.info("Chưa có báo cáo nào được đăng ký. Hãy tạo ở Tab 2.")
            else:
                df_rep = pd.DataFrame(reports)[
                    [
                        "id",
                        "pool_name",
                        "horizon_days",
                        "predicted_il_bps",
                        "status",
                        "is_encrypted",
                        "locked",
                        "analyst",
                    ]
                ]
                st.dataframe(df_rep, use_container_width=True)

                report_ids = [r["id"] for r in reports]
                selected_id = st.selectbox("Chọn Report ID để thao tác", report_ids)
                selected_report = client.get_report(selected_id)

                col_v1, col_v2 = st.columns(2)
                with col_v1:
                    st.markdown("**Nghiệp vụ 2: Xác minh ngưỡng rủi ro (`verifyRiskThreshold`)**")
                    max_il_bps = st.number_input("Ngưỡng IL tối đa cho phép (bps)", value=250, step=10)
                    if st.button("✅ Xác minh ngưỡng rủi ro"):
                        try:
                            pk = private_key_input or None
                            res = client.verify_risk_threshold(
                                active_account, selected_id, int(max_il_bps), private_key=pk
                            )
                            st.success(f"Đã xác minh! Tx Hash: {res['tx_hash']}")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Lỗi xác minh: {exc}")

                with col_v2:
                    st.markdown("**Nghiệp vụ 3: Kiểm tra RBAC, Thanh toán ILC & Truy xuất IPFS**")
                    can_access = (
                        client.can_access_report(selected_id, active_account)
                        if active_account
                        else False
                    )
                    st.write(f"Quyền truy xuất hiện tại (`canAccessEncryptedCids`): **{can_access}**")

                    if not can_access and active_account:
                        if st.button("💳 Thanh toán 10 ILC để mở khóa báo cáo"):
                            try:
                                pk = private_key_input or None
                                unlock_res = client.unlock_report_with_token(
                                    active_account, selected_id, private_key=pk
                                )
                                st.success(
                                    f"Đã mở khóa! Tx Hash: {unlock_res['unlock']['tx_hash']}"
                                )
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Lỗi mở khóa: {exc}")

                    if st.button("📥 Truy xuất & Giải mã 3 tài nguyên từ IPFS"):
                        if not can_access:
                            st.error(
                                "Từ chối truy cập (RBAC): Bạn cần vai trò ANALYST/ADMIN hoặc phải mở khóa báo cáo bằng ILC Token!"
                            )
                        else:
                            try:
                                raw_pdf, _ = ipfs_client.retrieve_bytes(selected_report["pdf_cid"])
                                raw_png, _ = ipfs_client.retrieve_bytes(selected_report["image_cid"])
                                raw_json, _ = ipfs_client.retrieve_bytes(selected_report["metadata_cid"])

                                if selected_report["is_encrypted"]:
                                    raw_pdf, _ = decrypt_payload_hybrid(raw_pdf, priv_pem)
                                    raw_png, _ = decrypt_payload_hybrid(raw_png, priv_pem)
                                    raw_json, _ = decrypt_payload_hybrid(raw_json, priv_pem)

                                st.success("Truy xuất & giải mã thành công cả 3 loại dữ liệu từ IPFS!")
                                st.image(raw_png, caption="Biểu đồ PNG truy xuất từ IPFS", width=650)
                                st.json(json.loads(raw_json.decode("utf-8")))
                                st.download_button(
                                    "⬇️ Tải Báo cáo PDF đã giải mã",
                                    data=raw_pdf,
                                    file_name=f"report_{selected_id}.pdf",
                                    mime="application/pdf",
                                )
                            except Exception as exc:
                                st.error(f"Lỗi truy xuất/giải mã IPFS: {exc}")
        else:
            st.info("Vui lòng kết nối RPC Node và deploy contract trước.")

    # === TAB 4: QUẢN TRỊ TOKEN ERC-20 & RBAC ===
    with tab4:
        st.subheader("🪙 Quản trị Token ERC-20 (`ILCreditToken - ILC`) & Phân quyền RBAC")
        if status["connected"] and status["has_deployment"] and active_account:
            c_left, c_right = st.columns(2)
            with c_left:
                st.markdown("**1. Cấp (Mint) Token ILC (yêu cầu MINTER_ROLE)**")
                mint_to = st.text_input("Địa chỉ nhận Mint", value=active_account, key="mint_to")
                mint_amt = st.number_input("Số lượng ILC muốn Mint", value=100.0, min_value=1.0)
                if st.button("✨ Mint ILC"):
                    try:
                        pk = private_key_input or None
                        res = client.mint_tokens(active_account, mint_to, mint_amt, private_key=pk)
                        st.success(f"Đã mint {mint_amt} ILC! Tx: {res['tx_hash']}")
                    except Exception as exc:
                        st.error(f"Lỗi Mint: {exc}")

                st.divider()
                st.markdown("**2. Chuyển (Transfer) Token ILC**")
                default_to = status["accounts"][1] if len(status["accounts"]) > 1 else ""
                tx_to = st.text_input("Địa chỉ nhận Transfer", value=default_to, key="tx_to")
                tx_amt = st.number_input("Số lượng ILC chuyển", value=25.0, min_value=0.1)
                if st.button("💸 Chuyển ILC"):
                    try:
                        pk = private_key_input or None
                        res = client.transfer_tokens(active_account, tx_to, tx_amt, private_key=pk)
                        st.success(f"Đã chuyển {tx_amt} ILC! Tx: {res['tx_hash']}")
                    except Exception as exc:
                        st.error(f"Lỗi chuyển token: {exc}")

            with c_right:
                st.markdown("**3. Cấp quyền RBAC trên ILRiskRegistry (yêu cầu ADMIN)**")
                role_target = st.text_input(
                    "Địa chỉ được cấp quyền",
                    value=status["accounts"][2] if len(status["accounts"]) > 2 else "",
                    key="role_target",
                )
                role_name = st.selectbox("Vai trò RBAC", ["ANALYST", "VIEWER"])
                if st.button("🔑 Cấp vai trò RBAC"):
                    try:
                        pk = private_key_input or None
                        res = client.assign_role(
                            active_account, role_target, role_name, private_key=pk
                        )
                        st.success(f"Đã cấp quyền {role_name}! Tx: {res['tx_hash']}")
                    except Exception as exc:
                        st.error(f"Lỗi cấp quyền: {exc}")

                if status["accounts"]:
                    st.divider()
                    st.markdown("**Bảng số dư & vai trò các ví thử nghiệm**")
                    rows = []
                    for acc in status["accounts"][:5]:
                        rows.append(
                            {
                                "Address": acc,
                                "Role": client.get_user_role(acc),
                                "ILC Balance": round(client.get_token_balance(acc), 2),
                            }
                        )
                    st.dataframe(pd.DataFrame(rows), use_container_width=True)
        else:
            st.info("Vui lòng kết nối RPC Node và deploy contract trước.")


if __name__ == "__main__":
    main()
