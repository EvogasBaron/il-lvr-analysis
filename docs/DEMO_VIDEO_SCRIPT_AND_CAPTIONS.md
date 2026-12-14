# Kịch bản Quay Video Demo Chương trình (Có Caption)

> **Lưu ý Rubric:** *"Có thể dùng video demo - nhưng trong video phải có caption"*.
> Bạn có thể quay màn hình bằng OBS Studio hoặc Xbox Game Bar (`Win + Alt + R`), sau đó nạp tệp phụ đề [demo_captions.srt](file:///d:/PycharmProjects/il-lvr-analysis/docs/demo_captions.srt) vào CapCut / Premiere / VLC / YouTube để tự động hiện caption khớp từng bước.

---

## Các cảnh quay gợi ý (~3 phút)

| Thời lượng | Cảnh quay trên màn hình | Nội dung thao tác |
|---|---|---|
| `00:00 - 00:25` | Terminal: chạy `npx hardhat test` & `npm run deploy:local` | Chứng minh Smart Contract biên dịch sạch, pass 3/3 test (3 nghiệp vụ, ràng buộc logic, RBAC, ERC-20) và deploy thành công. |
| `00:25 - 00:50` | Trình duyệt mở DApp `app.py` — **Tab 1** | Cho thấy trạng thái kết nối RPC, địa chỉ `ILCreditToken` & `ILRiskRegistry`, số dư ETH / `ILC`, vai trò RBAC (`ADMIN`/`ANALYST`) và bảng số liệu DeFi thật từ Uniswap v3. |
| `00:50 - 01:35` | **Tab 2** — Chọn Pool `WETH/USDC 0.05%`, bật mã hóa AES-256 + RSA-2048 | Bấm **Mã hóa, Upload IPFS (PDF + PNG + JSON) & Đăng ký On-chain**. Chỉ ra 3 CID IPFS (PDF, PNG, JSON) và Tx Hash + Gas Used trên Blockchain. |
| `01:35 - 02:15` | **Tab 3** — Xác minh ngưỡng rủi ro (`verifyRiskThreshold`) & Kiểm tra RBAC | Thực hiện xác minh trạng thái (`WARNING` / `CRITICAL`). Chuyển sang tài khoản `VIEWER` (`Account #2`): chứng minh khi chưa trả `10 ILC` bị RBAC từ chối, sau đó bấm **Thanh toán 10 ILC để mở khóa** -> tải & giải mã thành công PNG + JSON + PDF từ IPFS. |
| `02:15 - 02:45` | **Tab 4** — Quản trị ERC-20 (`mint`, `transfer`) & `pytest tests/ -v` | Thử nghiệm Mint/Transfer `ILC` giữa các ví và mở Terminal cho thấy toàn bộ bộ test Python (`pytest`) pass 100%. |
