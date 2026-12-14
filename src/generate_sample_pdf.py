"""Tạo file PDF tóm tắt báo cáo (reports/summary_report_sample.pdf) làm dữ liệu mẫu cho IPFS demo."""

from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT_DIR / "reports" / "summary_report_sample.pdf"


def generate_pdf() -> Path:
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(OUT_PDF), pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 60, "Uniswap v3 IL & LVR Risk Analysis - Executive Summary")

    c.setFont("Helvetica", 11)
    lines = [
        "Project: Impermanent Loss & LVR Forecasting + Blockchain Risk Registry DApp",
        "Pools Covered: WETH/USDC 0.05%, WETH/USDC 0.30%, wstETH/ETH 0.01%, USDC/USDT 0.01%",
        "Dataset Span: 2021-05-05 to 2025-02-28 (Hourly UTC, Binance Vision + The Graph)",
        "",
        "Key Empirical Findings:",
        "1. RQ1 (Drivers): 24h realized volatility and narrow tick ranges strongly amplify tail IL.",
        "   Downside volatility accounts for 46.18% of nonlinear TreeSHAP contribution.",
        "2. RQ2 (Forecasting): Pure ML GBDT outperforms analytical baseline by up to 16.94% RMSE",
        "   at 1-day horizon (Diebold-Mariano HLN p < 0.01); Split Conformal hits ~88.7% q90 coverage.",
        "3. RQ3 (LP Strategy): Signal_Net_Utility outperforms Periodic Rebalancing (+1.21% vs -5.58%",
        "   per fold on WETH/USDC 0.05%) by filtering unprofitable gas/slippage rebalances.",
        "",
        "Blockchain & Security Integration (Hybrid Architecture):",
        "- Smart Contracts (Solidity 0.8.20): ILRiskRegistry.sol + ILCreditToken.sol (ERC-20)",
        "- Access Control: OpenZeppelin RBAC (ADMIN, ANALYST, VIEWER) + logic constraints",
        "- Cryptography: AES-256-GCM payload encryption + RSA-2048-OAEP key wrapping",
        "- Decentralized Storage: IPFS storing PDF report, PNG charts, and JSON metadata",
    ]

    y = height - 100
    for line in lines:
        c.drawString(50, y, line)
        y -= 20

    c.showPage()
    c.save()
    return OUT_PDF


if __name__ == "__main__":
    p = generate_pdf()
    print(f"Generated sample PDF at: {p} ({p.stat().st_size:,} bytes)")
