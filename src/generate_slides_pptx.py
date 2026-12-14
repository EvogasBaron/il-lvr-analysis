"""Script tạo Slide thuyết trình PowerPoint (.pptx) chuẩn Rubric (chữ > 18pt, tương phản cao, đánh số slide, có caption)."""

from __future__ import annotations

from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parent.parent
FIGURES_DIR = ROOT_DIR / "reports" / "figures"
OUT_PPTX = ROOT_DIR / "reports" / "Slide_Bao_Cao_UniswapV3_IL_LVR.pptx"

NAVY_DARK = RGBColor(15, 23, 42)
NAVY_MID = RGBColor(30, 58, 138)
BG_LIGHT = RGBColor(248, 250, 252)
TEXT_DARK = RGBColor(15, 23, 42)
TEXT_LIGHT = RGBColor(248, 250, 252)
ACCENT_CYAN = RGBColor(56, 189, 248)
MUTED_GRAY = RGBColor(71, 85, 105)
WHITE = RGBColor(255, 255, 255)


def add_run_text(paragraph, text: str, font_pt: int, color: RGBColor, bold: bool = False, italic: bool = False):
    r = paragraph.add_run()
    r.text = text
    r.font.name = "Arial"
    r.font.size = Pt(font_pt)
    r.font.bold = bold
    r.font.italic = italic
    r.font.color.rgb = color
    return r


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header_and_number(slide, title_text: str, slide_num: int, total_slides: int) -> None:
    banner = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
    banner.fill.solid()
    banner.fill.fore_color.rgb = NAVY_DARK
    banner.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.22), Inches(11.6), Inches(0.75))
    tf = tb.text_frame
    tf.word_wrap = True
    add_run_text(tf.paragraphs[0], title_text, 28, TEXT_LIGHT, bold=True)

    nb = slide.shapes.add_textbox(Inches(11.6), Inches(6.9), Inches(1.4), Inches(0.45))
    np_p = nb.text_frame.paragraphs[0]
    np_p.alignment = PP_ALIGN.RIGHT
    add_run_text(np_p, f"{slide_num} / {total_slides}", 19, MUTED_GRAY, bold=True)


def add_bullets(slide, items: list[str], left=0.7, top=1.45, width=11.9, height=5.2, font_pt=21) -> None:
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, text in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(14)
        add_run_text(p, f"• {text}", font_pt, TEXT_DARK)


def add_table_slide(slide, headers: list[str], rows: list[list[str]], caption: str, top=1.55, height=4.4) -> None:
    n_rows = len(rows) + 1
    n_cols = len(headers)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(0.6), Inches(top), Inches(12.1), Inches(height))
    table = shape.table
    for j, h in enumerate(headers):
        cell = table.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY_MID
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        add_run_text(p, h, 19, WHITE, bold=True)

    for i, row in enumerate(rows, start=1):
        bg = WHITE if i % 2 == 1 else RGBColor(226, 232, 240)
        for j, val in enumerate(row):
            cell = table.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            p = cell.text_frame.paragraphs[0]
            add_run_text(p, val, 19, TEXT_DARK)

    cap_box = slide.shapes.add_textbox(Inches(0.6), Inches(top + height + 0.15), Inches(12.1), Inches(0.6))
    cp = cap_box.text_frame.paragraphs[0]
    cp.alignment = PP_ALIGN.CENTER
    add_run_text(cp, caption, 19, NAVY_MID, bold=True, italic=True)


def add_figure_caption(slide, text: str) -> None:
    cap = slide.shapes.add_textbox(Inches(0.7), Inches(6.25), Inches(7.1), Inches(0.6))
    tf = cap.text_frame
    tf.word_wrap = True
    add_run_text(tf.paragraphs[0], text, 19, NAVY_MID, bold=True, italic=True)


def build_slides() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    total = 13

    # Slide 1: Cover (High Contrast Dark Navy)
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY_DARK)
    tb = s1.shapes.add_textbox(Inches(0.9), Inches(1.5), Inches(11.5), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True
    add_run_text(
        tf.paragraphs[0],
        "PHÂN TÍCH & DỰ BÁO IMPERMANENT LOSS (IL/LVR)\nTRÊN UNISWAP V3 VÀ HỆ THỐNG DAPP QUẢN TRỊ RỦI RO",
        34,
        TEXT_LIGHT,
        bold=True,
    )
    p2 = tf.add_paragraph()
    p2.space_before = Pt(24)
    add_run_text(
        p2,
        "Kiến trúc Hybrid: Quant/ML Off-chain + Smart Contract, Web3.py, IPFS (RBAC), AES/RSA & Token ERC-20",
        22,
        ACCENT_CYAN,
    )
    nb1 = s1.shapes.add_textbox(Inches(11.6), Inches(6.9), Inches(1.4), Inches(0.45))
    np1 = nb1.text_frame.paragraphs[0]
    np1.alignment = PP_ALIGN.RIGHT
    add_run_text(np1, f"1 / {total}", 19, ACCENT_CYAN, bold=True)

    # Slide 2: Abbreviations Table
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, BG_LIGHT)
    add_header_and_number(s2, "Bảng Chữ Viết Tắt & Thuật Ngữ", 2, total)
    add_table_slide(
        s2,
        ["Thuật ngữ / Ký hiệu", "Ý nghĩa"],
        [
            ["IL / LVR", "Impermanent Loss / Loss-Versus-Rebalancing trên AMM"],
            ["LP / OOR", "Liquidity Provider / Out-of-Range (giá trượt khỏi vùng thanh khoản)"],
            ["DApp / Web3.py", "Ứng dụng phi tập trung / Thư viện Python tương tác EVM"],
            ["IPFS / CID", "Hệ thống lưu trữ phi tập trung / Content Identifier"],
            ["RBAC / ERC-20", "Kiểm soát truy cập theo vai trò / Chuẩn Token ILCreditToken"],
            ["AES-256 / RSA-2048", "Mã hóa lai bảo vệ dữ liệu nhạy cảm đầu vào và đầu ra"],
        ],
        caption="Bảng 1: Danh mục các thuật ngữ viết tắt sử dụng trong báo cáo",
        height=4.7,
    )

    # Slide 3: Research Objectives & Gap
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, BG_LIGHT)
    add_header_and_number(s3, "Đặt Vấn Đề & 3 Câu Hỏi Nghiên Cứu (RQ1–RQ3)", 3, total)
    add_bullets(
        s3,
        [
            "RQ1 (Giải thích): Biến động giá, độ rộng [Pa, Pb], fee tier và volume ảnh hưởng thế nào đến IL, LVR và lợi nhuận ròng LP?",
            "RQ2 (Dự báo): Mô hình ML (XGBoost Point/Quantile + Split Conformal) dự báo IL ở chân trời 1, 7, 30 ngày tốt hơn giải tích đến mức nào?",
            "RQ3 (Chiến lược): Tái cân bằng theo tín hiệu dự báo có vượt chiến lược tĩnh và định kỳ sau khi trừ Gas & Slippage không?",
            "Ứng dụng Blockchain: Đưa kết quả dự báo & hồ sơ LP lên Smart Contract, mã hóa AES/RSA, lưu IPFS theo RBAC và mở khóa bằng token ILC.",
        ],
    )

    # Slide 4: Hybrid Architecture
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, BG_LIGHT)
    add_header_and_number(s4, "Kiến Trúc Hệ Thống Lai (Off-chain ML + On-chain Web3)", 4, total)
    add_bullets(
        s4,
        [
            "Tầng Off-chain (Python): Thu thập dữ liệu Binance + Uniswap v3 (2021–2025), tính 26 đặc trưng nhân quả, chạy GBDT & Backtest.",
            "Tầng Bảo mật (Crypto): Mã hóa dữ liệu nhạy cảm (PDF, PNG, JSON) bằng AES-256-GCM và bọc khóa phiên bằng RSA-2048-OAEP.",
            "Tầng Lưu trữ (IPFS + RBAC): Đẩy 3 loại tệp lên IPFS (Pinata/Local) lấy CID; gắn quyền truy xuất theo vai trò Admin, Analyst, Viewer.",
            "Tầng On-chain (Solidity 0.8.20): ILRiskRegistry & ILCreditToken (ERC-20) chạy trên Local Hardhat / Sepolia Testnet qua Web3.py.",
        ],
    )

    # Slide 5: RQ1 Results + Figure
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, BG_LIGHT)
    add_header_and_number(s5, "Kết Quả RQ1: Tác Nhân Gây Tổn Thất Tạm Thời (TreeSHAP)", 5, total)
    fig1 = FIGURES_DIR / "rq1_shap_feature_importance.png"
    if fig1.exists():
        s5.shapes.add_picture(str(fig1), Inches(0.7), Inches(1.4), width=Inches(7.1))
    add_figure_caption(s5, "Hình 1: Mức độ đóng góp phi tuyến của đặc trưng theo TreeSHAP")
    add_bullets(
        s5,
        [
            "Downside Volatility chiếm 46.18% sức giải thích IL 24h.",
            "Range hẹp (±1%, ±2%) làm tăng mạnh xác suất Out-of-Range.",
            "Sự kiện SVB Depeg 03/2023 làm Mean IL pool USDC/USDT tăng vọt.",
        ],
        left=8.0,
        top=1.6,
        width=4.8,
        height=4.8,
        font_pt=20,
    )

    # Slide 6: RQ2 Results + Figure
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, BG_LIGHT)
    add_header_and_number(s6, "Kết Quả RQ2: Dự Báo Phân Vị IL Ngoại Mẫu", 6, total)
    fig2 = FIGURES_DIR / "rq2_quantile_forecast_weth_usdc_005.png"
    if fig2.exists():
        s6.shapes.add_picture(str(fig2), Inches(0.7), Inches(1.4), width=Inches(7.1))
    add_figure_caption(s6, "Hình 2: Dải dự báo phân vị Conformal trên pool WETH/USDC 0.05%")
    add_bullets(
        s6,
        [
            "Pure_ML giảm 16.94% RMSE ở chân trời 1 ngày (DM-HLN p = 0.0042).",
            "Split Conformal nâng độ bao phủ q90 từ 87.1% lên 88.7%.",
            "8-Fold Purged Walk-Forward chống hoàn toàn rò rỉ dữ liệu tương lai.",
        ],
        left=8.0,
        top=1.6,
        width=4.8,
        height=4.8,
        font_pt=20,
    )

    # Slide 7: RQ3 Backtest + Figure
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, BG_LIGHT)
    add_header_and_number(s7, "Kết Quả RQ3: Hiệu Năng Chiến Lược Quản Trị LP", 7, total)
    fig3 = FIGURES_DIR / "rq3_equity_curve_weth_usdc_005.png"
    if fig3.exists():
        s7.shapes.add_picture(str(fig3), Inches(0.7), Inches(1.4), width=Inches(7.1))
    add_figure_caption(s7, "Hình 3: Đường cong lợi nhuận ròng so với HODL (WETH/USDC 0.05%)")
    add_bullets(
        s7,
        [
            "Signal_Net_Utility đạt +1.21%/fold trên WETH/USDC 0.05%.",
            "Periodic_Rebalance lỗ -5.58%/fold do phí gas & trượt giá.",
            "Pool ổn định (wstETH/ETH) tối ưu nhất với chiến lược Static LP.",
        ],
        left=8.0,
        top=1.6,
        width=4.8,
        height=4.8,
        font_pt=20,
    )

    # Slide 8: Smart Contract Design
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, BG_LIGHT)
    add_header_and_number(s8, "Thiết Kế Hợp Đồng Thông Minh (ILRiskRegistry.sol)", 8, total)
    add_bullets(
        s8,
        [
            "Nghiệp vụ 1 (registerRiskReport): Lưu pool, tickLower/Upper, horizon, IL dự báo (bps) và 3 IPFS CID (PDF, PNG, JSON).",
            "Nghiệp vụ 2 (verifyRiskThreshold): Đối chiếu IL dự báo với ngưỡng rủi ro để gán nhãn SAFE, WARNING hoặc CRITICAL.",
            "Nghiệp vụ 3 (unlockReportWithToken & getReport): Mở khóa báo cáo bằng ILC Token và truy xuất thông tin on-chain.",
            "Ràng buộc logic: RBAC (ANALYST/ADMIN), tickLower < tickUpper, horizon thuộc {1,7,30}, đủ 3 CID, chặn sửa khi locked = true.",
        ],
    )

    # Slide 9: DApp Web3.py & Cryptography
    s9 = prs.slides.add_slide(blank)
    set_bg(s9, BG_LIGHT)
    add_header_and_number(s9, "DApp Web3.py (Streamlit) & Bảo Mật AES-256 / RSA-2048", 9, total)
    add_bullets(
        s9,
        [
            "Lớp kết nối Web3.py (web3_client.py): Hỗ trợ cả Local Hardhat Node và Ethereum Sepolia Testnet.",
            "Chức năng on-chain trên giao diện: Đọc số dư ETH/ILC & vai trò RBAC, gửi giao dịch ký số, hiển thị Tx Hash & Gas Used.",
            "Mã hóa lai AES-256-GCM + RSA-2048-OAEP (crypto_utils.py): Mã hóa file PDF, PNG, JSON nhạy cảm trước khi tải lên IPFS.",
            "Tự động giải mã khi người dùng vượt qua kiểm tra quyền RBAC và mở khóa hợp lệ trên Smart Contract.",
        ],
    )

    # Slide 10: IPFS & RBAC
    s10 = prs.slides.add_slide(blank)
    set_bg(s10, BG_LIGHT)
    add_header_and_number(s10, "Lưu Trữ Phi Tập Trung IPFS & Phân Quyền RBAC", 10, total)
    add_table_slide(
        s10,
        ["Thành phần", "Cấu hình / Triển khai", "Minh chứng Rubric"],
        [
            ["3 loại dữ liệu IPFS", "PDF Báo cáo, PNG Biểu đồ, JSON Metadata", "Đủ 3 định dạng thực tế của đồ án"],
            ["Thao tác IPFS", "upload_bytes (Pinata / Local CID) + retrieve_bytes", "Tải lên và truy xuất thành công"],
            ["Access Control (RBAC)", "OpenZeppelin AccessControl (ADMIN, ANALYST, VIEWER)", "Hàm canAccessEncryptedCids kiểm tra quyền"],
        ],
        caption="Bảng 2: Tổng hợp tích hợp IPFS và kiểm soát truy cập RBAC",
        height=3.9,
    )

    # Slide 11: ERC-20 Token
    s11 = prs.slides.add_slide(blank)
    set_bg(s11, BG_LIGHT)
    add_header_and_number(s11, "Token ERC-20 (ILCreditToken - ILC) & Kiểm Thử", 11, total)
    add_bullets(
        s11,
        [
            "Triển khai hợp đồng ILCreditToken (ký hiệu ILC, 18 số thập phân) kế thừa OpenZeppelin ERC20 & AccessControl.",
            "Nghiệp vụ 1 (mint): Tài khoản có MINTER_ROLE cấp phát ILC cho Analyst và Viewer.",
            "Nghiệp vụ 2 (transfer): Người dùng chuyển token ILC giữa các địa chỉ ví trên mạng.",
            "Nghiệp vụ 3 (approve + burnFromAccess): Viewer thanh toán 10 ILC để mở khóa quyền giải mã báo cáo IPFS.",
        ],
    )

    # Slide 12: Testing & Verification
    s12 = prs.slides.add_slide(blank)
    set_bg(s12, BG_LIGHT)
    add_header_and_number(s12, "Kết Quả Kiểm Thử Tự Động & Kịch Bản Demo", 12, total)
    add_bullets(
        s12,
        [
            "Kiểm thử Smart Contract (npx hardhat test): Kiểm chứng 3 nghiệp vụ chính, revert khi vi phạm ràng buộc logic, RBAC & ERC-20.",
            "Kiểm thử Python (pytest tests/): Bao gồm 21 unit test toán học/anti-leakage cũ và bộ test tích hợp AES/RSA, IPFS, Web3.py.",
            "Quy trình Demo DApp (app.py): Kết nối RPC -> Mã hóa & Upload 3 tệp IPFS -> Register On-chain -> Verify -> Unlock bằng ILC -> Retrieve.",
        ],
    )

    # Slide 13: References & Closing
    s13 = prs.slides.add_slide(blank)
    set_bg(s13, NAVY_DARK)
    tb13 = s13.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(11.7), Inches(5.6))
    tf13 = tb13.text_frame
    tf13.word_wrap = True
    add_run_text(tf13.paragraphs[0], "Tài Liệu Tham Khảo Chính & Kết Luận", 30, ACCENT_CYAN, bold=True)

    refs = [
        "1. Adams, H. et al. (2021). Uniswap v3 Core. Uniswap Technical Whitepaper.",
        "2. Milionis, J., Moallemi, C., Roughgarden, T., & Zhang, A. (2022). Automated Market Making and Loss-Versus-Rebalancing (LVR).",
        "3. Heimbach, L., Schertenleib, E., & Wattenhofer, R. (2022). Risks and Returns of Uniswap v3 Liquidity Providers (ACM AFT).",
        "4. Romano, Y., Patterson, E., & Candes, E. (2019). Conformalized Quantile Regression (NeurIPS).",
        "5. OpenZeppelin Contracts v5 & Ethereum EIP-20 Token Standard.",
    ]
    for ref in refs:
        p = tf13.add_paragraph()
        p.space_before = Pt(14)
        add_run_text(p, ref, 20, TEXT_LIGHT)

    nb13 = s13.shapes.add_textbox(Inches(11.6), Inches(6.9), Inches(1.4), Inches(0.45))
    np13 = nb13.text_frame.paragraphs[0]
    np13.alignment = PP_ALIGN.RIGHT
    add_run_text(np13, f"{total} / {total}", 19, ACCENT_CYAN, bold=True)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    return OUT_PPTX


if __name__ == "__main__":
    p = build_slides()
    print(f"Generated slides at: {p} ({p.stat().st_size:,} bytes)")
