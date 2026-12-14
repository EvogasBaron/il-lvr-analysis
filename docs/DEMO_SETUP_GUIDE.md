# Hướng dẫn Cài đặt, Cấu hình Công cụ & Chạy Demo DApp

Tài liệu này hướng dẫn từng bước từ cài đặt công cụ, cấu hình mạng Blockchain (Local Hardhat Node hoặc Ethereum Sepolia Testnet), cấu hình IPFS (Local hoặc Pinata), đến chạy Demo giao diện DApp (`app.py`).

---

## 1. Công cụ cần cài đặt

1. **Python 3.11+** (trong môi trường hiện tại: `D:\PythonEnvs\main311\Scripts\python.exe`)
2. **Node.js (>= 18.x) & npm** (để biên dịch, kiểm thử và triển khai Smart Contract bằng Hardhat)
3. **Git**
4. **Trình duyệt + MetaMask** *(chỉ cần nếu bạn tự ký giao dịch trên Sepolia qua ví trình duyệt; khi chạy demo DApp Web3.py có sẵn private key/local accounts thì không bắt buộc)*

---

## 2. Cài đặt thư viện dự án

### Bước 2.1: Cài thư viện Python
```powershell
D:\PythonEnvs\main311\Scripts\pip.exe install -r requirements.txt
```

### Bước 2.2: Cài thư viện Smart Contract (Hardhat & OpenZeppelin)
```powershell
cd blockchain
npm install
cd ..
```

### Bước 2.3: Tạo tệp cấu hình `.env`
```powershell
Copy-Item .env.example .env
```

---

## 3. Chạy Demo nhanh trên Local Testnet (Khuyên dùng khi thuyết trình / quay video)

Chế độ này chạy mạng Ethereum cục bộ (`Chain ID: 31337`), không tốn ETH thật, không bị nghẽn mạng khi demo.

### Terminal 1 — Khởi động Local Blockchain Node:
```powershell
cd blockchain
npx hardhat node
```
*(Giữ nguyên cửa sổ Terminal 1 này chạy nền. Hardhat sẽ tạo sẵn 20 tài khoản thử nghiệm có 10,000 ETH mỗi ví).*

### Terminal 2 — Triển khai Smart Contracts & Chạy kiểm thử:
```powershell
cd blockchain
npx hardhat test
npm run deploy:local
cd ..
```
Sau khi `npm run deploy:local` chạy xong, địa chỉ và ABI của `ILCreditToken` và `ILRiskRegistry` sẽ được lưu tự động vào `blockchain/deployments/latest.json`, đồng thời cấp sẵn quyền:
- Tài khoản `#0`: `ADMIN` (có 100,000 `ILC`)
- Tài khoản `#1`: `ANALYST` (có 500 `ILC`)
- Tài khoản `#2`: `VIEWER` (có 200 `ILC`)

### Terminal 2 — Khởi chạy DApp Streamlit:
```powershell
D:\PythonEnvs\main311\Scripts\streamlit.exe run app.py
```
Mở trình duyệt tại địa chỉ `http://localhost:8501`.

---

## 4. Cấu hình & Triển khai lên Ethereum Sepolia Testnet + Pinata IPFS Thật

Nếu muốn minh chứng deploy trực tiếp trên mạng thử nghiệm công khai **Sepolia** và **Pinata IPFS**:

1. **Lấy RPC URL miễn phí:** Tạo app trên Alchemy hoặc Infura (chọn mạng *Ethereum Sepolia*) để lấy `SEPOLIA_RPC_URL`.
2. **Nhận Sepolia ETH miễn phí (Faucet):**
   - Tạo một ví test mới trên MetaMask (tuyệt đối không dùng ví chứa tài sản thật).
   - Nhận Sepolia ETH từ Google Cloud Web3 Faucet hoặc Alchemy Sepolia Faucet.
3. **Lấy Pinata JWT (IPFS thật):**
   - Đăng ký tài khoản miễn phí tại `https://app.pinata.cloud` -> mục **API Keys** -> **New Key** -> cấp quyền `pinFileToIPFS` -> sao chép `JWT`.
4. **Điền vào `.env`:**
   ```ini
   SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/YOUR_KEY
   DEPLOYER_PRIVATE_KEY=0xYOUR_TESTNET_PRIVATE_KEY
   PINATA_JWT=eyJhbGciOiJIUzI1NiIs...
   ```
5. **Deploy lên Sepolia:**
   ```powershell
   cd blockchain
   npm run deploy:sepolia
   cd ..
   ```
6. Khi mở `app.py`, ở thanh bên trái chọn **"Ethereum Sepolia Testnet (.env)"** và dán Private Key của ví test để ký giao dịch trực tiếp lên Sepolia.

---

## 5. Quy trình chạy lại dữ liệu DeFi & xuất Báo cáo / Slide

- Chạy toàn bộ pipeline phân tích DeFi (RQ1–RQ3):
  ```powershell
  D:\PythonEnvs\main311\Scripts\python.exe main.py
  ```
- Chạy toàn bộ kiểm thử (Toán học + Anti-Leakage + Tích hợp Crypto/IPFS/Web3):
  ```powershell
  D:\PythonEnvs\main311\Scripts\python.exe -m pytest tests/ -v
  ```
- Xuất lại báo cáo Word (`Do_An_UniswapV3_IL_LVR.docx`) & Slide (`reports/Slide_Bao_Cao_UniswapV3_IL_LVR.pptx`):
  ```powershell
  D:\PythonEnvs\main311\Scripts\python.exe src\generate_thesis_docx.py
  D:\PythonEnvs\main311\Scripts\python.exe src\generate_slides_pptx.py
  ```
